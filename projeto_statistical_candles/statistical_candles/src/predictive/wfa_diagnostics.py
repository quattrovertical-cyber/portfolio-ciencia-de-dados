"""Complementary marginal diagnostics; no training or market access in CLI."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import time
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from build_multihorizon_dataset import DATA, atomic_table, require, progress, sha256
from probabilistic_baselines import HORIZONS, LEVELS, TASKS, direction_metrics, quantile_metrics
from read_wfa_fold import KEYS, FoldReader
KINDS=("neural","unconditional","conditional")
OUT=DATA/"pred05_1_diagnostics"
FIXTURE=DATA/"pred05_1_planned_fold/20261215T000834Z_f85cc19b"


def values(table,kind,h,task):
    names=[f"{kind}_{h}_p{i}" for i in range(3)] if task=="direction" else [
        f"{kind}_{h}_{task}_{i}" for i in range(len(LEVELS[task]))]
    return np.column_stack([table[k].to_numpy() for k in names])


def losses(task,y,q):
    if not len(y): return np.empty(0)
    if task=="direction":
        direction_metrics(y,q)
        safe=np.maximum(q,1e-15)
        safe/=safe.sum(1,keepdims=True)
        return -np.log(safe[np.arange(len(y)),y.astype(int)+1])
    quantile_metrics(task,y,q)
    u=y[:,None]-q
    levels=np.asarray(LEVELS[task])
    return np.maximum(levels*u,(levels-1)*u).mean(1)


def skill(a,b):
    return float(1-a/b) if b>0 else None


def sign_excess(p,q,level):
    # Necessary weak quantile conditions F(q-) <= level <= F(q).
    # q<0 implies P(D<0)>=level; q>0 implies P(D<=0)<=level.
    # At q=0 both inequalities are necessary, allowing atoms.
    neg,nonpos=p[:,0],p[:,0]+p[:,1]
    return np.where(q<0,np.maximum(level-neg,0),
        np.where(q>0,np.maximum(nonpos-level,0),
            np.maximum(np.maximum(neg-level,level-nonpos),0)))


def aligned(pp,yy):
    require(all(pp[k].equals(yy[k]) for k in KEYS),"Unequal prediction/target keys")
    ids=pp["end_index"].to_numpy()
    require(np.all(np.diff(ids)>0),"Duplicate or unordered keys")


def primary(pp,yy,h,partition):
    aligned(pp,yy)
    zero=yy[f"zero_path_{h}"].to_numpy()
    rows=[]
    for stratum,mask in (("all",np.ones(len(yy),bool)),("zero_path",zero),("moving",~zero)):
        for task in TASKS:
            y=yy[f"{task}_{h}"].to_numpy()[mask]
            ls={k:losses(task,y,values(pp,k,h,task)[mask]) for k in KINDS}
            for k in KINDS:
                n=len(y); total=float(ls[k].sum())
                rows.append(dict(partition=partition,horizon=h,stratum=stratum,task=task,
                    model=k,n=n,loss_sum=total,mean_loss=total/n if n else None,
                    skill_unconditional=skill(total,float(ls["unconditional"].sum())) if n else None,
                    skill_conditional=skill(total,float(ls["conditional"].sum())) if n else None))
    return rows


def coherence(pp,partition):
    rows=[]
    def add(kind,h,other,task,level,excess):
        n=len(excess)
        rows.append(dict(partition=partition,model=kind,horizon=h,other_horizon=other,
            task=task,level=float(level),n=n,violations=int((excess>0).sum()),
            excess_sum=float(excess.sum()),frequency=float((excess>0).mean()) if n else None,
            mean_excess=float(excess.mean()) if n else None))
    for k in KINDS:
        for h in HORIZONS:
            p=values(pp,k,h,"direction")
            q=values(pp,k,h,"displacement")
            for j,level in enumerate(LEVELS["displacement"]):
                add(k,h,h,"sign_quantile",level,sign_excess(p,q[:,j],level))
        for i,h in enumerate(HORIZONS[:-1]):
            for g in HORIZONS[i+1:]:
                for task in ("amplitude","upper_excursion","lower_excursion"):
                    e=np.maximum(values(pp,k,h,task)-values(pp,k,g,task),0)
                    for j,level in enumerate(LEVELS[task]):
                        add(k,h,g,task,level,e[:,j])
    return rows


def aggregate(rows):
    groups={}
    for r in rows:
        key=tuple(r[k] for k in ("partition","horizon","stratum","task","model"))
        acc=groups.setdefault(key,[0,0.])
        acc[0]+=r["n"];acc[1]+=r["loss_sum"]
    out=[]
    for key,(n,total) in sorted(groups.items()):
        un=groups[key[:-1]+("unconditional",)]
        co=groups[key[:-1]+("conditional",)]
        require(n==un[0]==co[0],"Unequal reference support")
        out.append(dict(zip(("partition","horizon","stratum","task","model"),key),
            n=n,loss_sum=total,mean_loss=total/n if n else None,
            skill_unconditional=skill(total,un[1]) if n else None,
            skill_conditional=skill(total,co[1]) if n else None))
    return out


def paired(left,ly,right,ry,h):
    aligned(left,ly);aligned(right,ry)
    a,b=left["end_index"].to_numpy(),right["end_index"].to_numpy()
    common,i,j=np.intersect1d(a,b,assume_unique=True,return_indices=True)
    l=left.take(pa.array(i));r=right.take(pa.array(j))
    y=ly.take(pa.array(i));z=ry.take(pa.array(j))
    require(all(l[k].equals(r[k]) for k in KEYS) and y.equals(z),"Paired key or target mismatch")
    rows=[]
    for task in TASKS:
        target=y[f"{task}_{h}"].to_numpy()
        for k in KINDS:
            x=losses(task,target,values(l,k,h,task))
            v=losses(task,target,values(r,k,h,task))
            rows.append(dict(horizon=h,task=task,model=k,n_left=len(a),n_right=len(b),
                n=len(common),left_sum=float(x.sum()),right_sum=float(v.sum()),
                delta_sum=float((v-x).sum()),mean_delta=float((v-x).mean()) if len(common) else None))
    return rows


def directed():
    require(skill(2,4)==.5 and skill(6,4)==-.5 and skill(1,0) is None,"Skill")
    p=np.array([[.2,.5,.3]]*3)
    q=np.array([-1.,0.,1.])
    require(np.allclose(sign_excess(p,q,.5),[.3,0,.2]),"Sign bounds")
    require(np.allclose(sign_excess(p,np.zeros(3),.1),.1),"Zero atom lower")
    require(np.allclose(sign_excess(p,np.zeros(3),.9),.2),"Zero atom upper")
    require(np.allclose(losses("amplitude",np.array([2.]),np.array([[1.,2.,3.]])),[.2/3]),"Pinball")
    rows=[]
    for n,a,b in [(1,1.,2.),(3,9.,6.)]:
        for k,v in zip(KINDS,(a,b,b)):
            rows.append(dict(partition="OOS",horizon=5,stratum="all",task="direction",model=k,n=n,loss_sum=v))
    z=next(r for r in aggregate(rows) if r["model"]=="neural")
    require(z["n"]==4 and z["mean_loss"]==2.5 and z["skill_unconditional"]==-.25,"Weighted skill")


def main():
    started=time.perf_counter()
    root=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    status="FAIL";error="";checks=[];allrows=[];coh=[];pairs=[];identity=[]
    def passed(name): checks.append(dict(check=name,status="PASS"))
    try:
        directed();passed("directed_math")
        cohorts={}
        for variant in (0,1):
            path=FIXTURE/f"fixture_{variant}"
            for f in ("features","targets","plan","predictions","receipt"):
                file=path/(f+".parquet")
                identity.append(dict(file=str(file.relative_to(DATA)),sha256=sha256(file)))
            fold=pq.read_table(path/"plan.parquet").to_pylist()[0]
            reader=FoldReader(path/"features.parquet",path/"targets.parquet",fold,synthetic=True)
            rec=pq.read_table(path/"receipt.parquet").to_pylist()[0]
            receipt=(path/"predictions.parquet",rec["sha256"])
            require(sha256(receipt[0])==receipt[1],"Receipt")
            pred=pq.read_table(receipt[0])
            for row in coherence(pred,"OOS_emitted"): coh.append(dict(variant=variant,**row))
            for h in HORIZONS:
                pp,yy=reader.evaluate(receipt,h)
                require(len(yy)==fold[f"oos_eligible_{h}"],"Support")
                rows=primary(pp,yy,h,"OOS")
                for task in TASKS:
                    for k in KINDS:
                        g=[r for r in rows if r["task"]==task and r["model"]==k]
                        require(g[0]["n"]==g[1]["n"]+g[2]["n"] and
                            np.isclose(g[0]["loss_sum"],g[1]["loss_sum"]+g[2]["loss_sum"],
                                rtol=1e-12,atol=1e-12),"Stratum partition")
                allrows.extend(dict(variant=variant,**row) for row in rows)
                # Deliberately paired unequal subsets of the SAME fixture and targets.
                # Distinct trajectories may not be paired as if they were modalities.
                a=np.arange(0,len(pp)-1); b=np.arange(1,len(pp))
                rr=paired(pp.take(pa.array(a)),yy.take(pa.array(a)),
                    pp.take(pa.array(b)),yy.take(pa.array(b)),h)
                require(all(r["n"]==len(pp)-2 and r["delta_sum"]==0 for r in rr),"Paired intersection")
                pairs.extend(dict(variant=variant,**row) for row in rr)
            progress("Diagnosticos fixtures",variant+1,2,started)
        passed("stratum_partition")
        passed("paired_intersection")
        require(any(r["stratum"]=="zero_path" and r["n"]>0 for r in allrows),"Nonempty zero stratum")
        require(any(r["stratum"]=="zero_path" and r["n"]==0 and r["mean_loss"] is None for r in allrows),"Empty stratum")
        passed("zero_path_and_empty")
        require(all(r["violations"]==0 for r in coh if r["model"]=="neural" and r["task"]!="sign_quantile"),"Neural monotonicity")
        passed("neural_interhorizon")
        # Aggregate only within each synthetic variant, not across distinct trajectories.
        agg=[dict(variant=v,**r) for v in (0,1) for r in aggregate([x for x in allrows if x["variant"]==v])]
        for name,rows in (("primary",allrows),("coherence",coh),("paired",pairs),("aggregate",agg),("identity",identity)):
            atomic_table(pa.Table.from_pylist(rows),root/(name+".parquet"))
        passed("artifact_readback")
        status="PASS"
    except Exception as exc:
        error=repr(exc);raise
    finally:
        if checks: atomic_table(pa.Table.from_pylist(checks),root/"checks.parquet")
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,checks=len(checks),
            market_fits=0,primary_rows=len(allrows),coherence_rows=len(coh),paired_rows=len(pairs),
            elapsed_seconds=time.perf_counter()-started)]),root/"report.parquet")
        print(root,status,flush=True)


if __name__=="__main__":
    main()
