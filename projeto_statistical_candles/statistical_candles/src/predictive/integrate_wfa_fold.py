"""PRED-05.1: causal integration, synthetic only. No market execution entry point."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import time
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits
from read_wfa_fold import FoldReader, KEYS, select_features, canonical_keys, eligible_targets
from build_multihorizon_dataset import (DATA, X, META, HORIZONS, geometry,
    frame_targets, atomic_table, require, progress, sha256)
from neural_multihorizon import FanMLP
from probabilistic_baselines import (TASKS, LEVELS, fit_horizon_references,
    direction_metrics, quantile_metrics)
from benchmark_fan_learning import prediction_batches

OUT=DATA/"pred05_1_fold_integration"
KINDS=("neural","unconditional","conditional")
SEED=20261213


def make_fixture(root):
    rng=np.random.default_rng(SEED)
    n=1500
    t=np.datetime64("2020-01-01T00:00","ns")+np.arange(n)*np.timedelta64(1,"m")
    t[1100:]+=np.timedelta64(10,"m")
    c=100+np.cumsum(rng.choice([-1.,0.,1.],n))
    c[400:430]=c[399]
    frame=pd.DataFrame(dict(datetime=t,open=c,high=c+1,low=c-1,close=c))
    _,seg,_,_,_=geometry(frame)
    ids=np.arange(14,n)
    ids=ids[seg[ids]==seg[ids-14]]
    values=rng.normal(size=(len(ids),50))
    values[np.isin(ids,[100,850]),0]=np.nan
    f=pd.DataFrame(values,columns=X)
    meta=pd.DataFrame(dict(window_id=[f"M15_{i-14:09d}" for i in ids],
        scale="M15",segment_id=seg[ids]+1,window_start=t[ids-14],
        window_end=t[ids],start_index=ids-14,end_index=ids,observations=15))
    f=pd.concat([meta,f],axis=1)[META+X]
    targets=frame_targets(frame,f,0,0,n)
    fp=root/"features.parquet";tp=root/"targets.parquet"
    # Force the mixed representation that may arise with pandas 3 / Arrow.
    ft=pa.Table.from_pandas(f,preserve_index=False)
    ft=ft.set_column(ft.schema.get_field_index('window_id'),'window_id',
                     ft['window_id'].cast(pa.large_string(),safe=True))
    atomic_table(ft,fp)
    atomic_table(targets,tp)
    return fp,tp,dict(is_start=t[0],is_end=t[750],oos_start=t[750],oos_end=t[-1]+np.timedelta64(1,"m")),t,seg,ids


def matrix(table):
    return np.column_stack([table[k].to_numpy() for k in X])


def fit_fold(reader,started):
    require(reader.synthetic,"Synthetic integration only")
    base=select_features(reader.features,reader.fold["is_start"],reader.fold["is_end"])
    keys=base["end_index"].to_numpy()
    mask=np.zeros((len(base),5),dtype=bool)
    d=np.full(mask.shape,np.nan)
    ys={k:np.full(mask.shape,np.nan) for k in LEVELS}
    refs=[]
    for j,h in enumerate(HORIZONS):
        x,y=reader.training(h)
        idx=np.searchsorted(keys,x["end_index"].to_numpy())
        require(len(idx)>0 and np.all(idx<len(keys)) and
                np.array_equal(keys[idx],x["end_index"].to_numpy()),"IS keys")
        require(x["end_index"].equals(y["end_index"]),"IS alignment")
        target={k:y[f"{k}_{h}"].to_numpy().astype(float) for k in TASKS}
        mask[idx,j]=True
        d[idx,j]=target["direction"]
        for k in LEVELS: ys[k][idx,j]=target[k]
        refs.append(fit_horizon_references(matrix(x),target))
        progress("Referencias IS",j+1,5,started)
    model=FanMLP().fit(matrix(base),d,ys,mask,on_epoch=lambda i,total,loss:
        progress("Rede IS",i,total,started) if i%10==0 or i==total else None)
    require(np.array_equal(model.counts_,mask.sum(0)),"Neural mask counts")
    return model,refs,base,mask


def emit(model,refs,features):
    blocks=list(prediction_batches(model,refs,matrix(features)))
    q=pa.concat_tables(blocks).drop(["origin"])
    require(len(q)==len(features),"Emission count")
    return pa.Table.from_arrays([features[k] for k in KEYS]+[q[k] for k in q.column_names],
                               names=KEYS+q.column_names)


def metrics_for(pp,yy,h,partition):
    rows=[]
    def add(kind,task,metric,value,level=-1.,other=-1.):
        rows.append(dict(partition=partition,horizon=h,model=kind,task=task,
            metric=metric,level=float(level),other_level=float(other),
            n=len(yy),value=None if value is None else float(value)))
    for kind in KINDS:
        p=np.column_stack([pp[f"{kind}_{h}_p{k}"].to_numpy() for k in range(3)])
        dm=direction_metrics(yy[f"direction_{h}"].to_numpy(),p)
        for k in ("log_loss","brier","accuracy","balanced_accuracy"): add(kind,"direction",k,dm[k])
        for j in range(3):
            add(kind,"direction","support",dm["support"][j],j-1)
            add(kind,"direction","recall",dm["recall"][j],j-1)
            for k in range(3): add(kind,"direction","confusion",dm["confusion"][j][k],j-1,k-1)
            for b in dm["calibration"][str(j-1)]:
                for k in ("n","mean_probability","frequency"):
                    add(kind,"direction","bin_"+k,b[k],j-1,b["bin"])
        qs={}
        for task,levels in LEVELS.items():
            q=np.column_stack([pp[f"{kind}_{h}_{task}_{j}"].to_numpy() for j in range(len(levels))])
            qs[task]=q
            m=quantile_metrics(task,yy[f"{task}_{h}"].to_numpy(),q)
            for k in ("mean_pinball","mae","rmse","bias","crossings"): add(kind,task,k,m[k])
            for j,level in enumerate(levels):
                for k in ("pinball","frequency_lt","frequency_le","ties"):
                    add(kind,task,k,m[k][j],level)
            for interval in m["intervals"]:
                for k in ("coverage","below","above","width"):
                    add(kind,task,k,interval[k],interval["lower"],interval["upper"])
        u=yy[f"upper_excursion_{h}"].to_numpy()
        v=yy[f"lower_excursion_{h}"].to_numpy()
        for j,level in enumerate(LEVELS["upper_excursion"]):
            a=qs["upper_excursion"][:,j];b=qs["lower_excursion"][:,j]
            add(kind,"excursion","simultaneous_coverage",np.mean((u<=a)&(v<=b)),level)
            add(kind,"excursion","envelope_width",np.mean(a+b),level)
        for level in (.50,.90):
            j=LEVELS["upper_excursion"].index(level)
            upper=qs["displacement"][:,LEVELS["displacement"].index(level)]-qs["upper_excursion"][:,j]
            lower=-qs["lower_excursion"][:,j]-qs["displacement"][:,LEVELS["displacement"].index(.50 if level==.50 else .10)]
            for label,e in (("upper",upper),("lower",lower)):
                add(kind,"coherence",label+"_violations",np.sum(e>0),level)
                add(kind,"coherence",label+"_mean_excess",np.maximum(e,0).mean(),level)
    return rows


def reject(fn,label):
    try: fn()
    except ValueError: return
    raise ValueError("Expected rejection: "+label)


def run_integration(root,started):
    fp,tp,fold,t,seg,ids=make_fixture(root)
    reader=FoldReader(fp,tp,fold,synthetic=True)
    # Regress the original mismatch before any fit; reject true key corruption.
    raw=pq.read_table(fp)
    require(raw["window_id"].type==pa.large_string(),"Mixed string fixture")
    require(canonical_keys(raw)["window_id"].type==pa.string(),"Canonical key type")
    a,b=fold["is_start"],fold["is_end"]
    x=select_features(fp,a,b)
    y=eligible_targets(tp,x,5,a,b)
    require(len(y)>0,"Regression cohort")
    bad=x.set_column(x.schema.get_field_index("window_id"),"window_id",
                     pa.array(["incorrect"]*len(x),type=pa.string()))
    reject(lambda:eligible_targets(tp,bad,5,a,b),"genuinely different window IDs")
    model,refs,base,mask=fit_fold(reader,started)
    checks=[];support=[];metrics=[]
    def passed(name):
        checks.append(dict(check=name,status="PASS"))
    passed("mixed_string_key_regression_and_corruption_rejection")
    # Independently reconcile exact keys from integer supports, not model masks.
    for j,h in enumerate(HORIZONS):
        expected=ids[(ids<749)&(ids+h<750)&(ids!=100)]
        require(np.array_equal(base["end_index"].to_numpy()[mask[:,j]],expected),"IS fixture keys")
    passed("IS_support_and_masks")
    oos=reader.prediction_features()
    expected=ids[(ids>=764)&(ids<1499)&(ids!=850)]
    require(np.array_equal(oos["end_index"].to_numpy(),expected),"OOS emission keys")
    pred=emit(model,refs,oos)
    require(len(pred.column_names)==332,"Output schema")
    passed("OOS_full_emission")
    # Remove access to the target fixture during a second emission and freeze.
    hidden=tp.with_suffix(".sealed")
    tp.rename(hidden)
    try:
        second=emit(model,refs,reader.prediction_features())
        require(second.equals(pred,check_metadata=True),"Emission must be target independent")
        receipt=reader.freeze(second,root/"predictions.parquet")
    finally:
        hidden.rename(tp)
    passed("target_independent_emission_and_freeze")
    reject(lambda:reader.evaluate((receipt[0],"invalid"),5),"bad hash")
    reject(lambda:FoldReader(fp,tp,fold).evaluate(receipt,5),"market gate")
    reject(lambda:reader.freeze(pred,receipt[0]),"overwrite")
    passed("receipt_and_market_gate")
    # IS predictions are diagnostics only, not independent calibration.
    is_pred=emit(model,refs,base)
    for j,h in enumerate(HORIZONS):
        xx,yy=reader.training(h)
        pp=is_pred.filter(pa.array(mask[:,j]))
        require(pp["end_index"].equals(yy["end_index"]),"IS metric alignment")
        metrics.extend(metrics_for(pp,yy,h,"IS"))
        pp,yy=reader.evaluate(receipt,h)
        origin=expected[expected+h<len(t)]
        origin=origin[seg[origin+h]==seg[origin]]
        require(np.array_equal(yy["end_index"].to_numpy(),origin),"OOS independent support")
        require(pp["end_index"].equals(yy["end_index"]),"OOS metric alignment")
        metrics.extend(metrics_for(pp,yy,h,"OOS"))
        support.append(dict(horizon=h,is_eligible=int(mask[:,j].sum()),
            oos_emitted=len(oos),oos_evaluated=len(yy),oos_without_target=len(oos)-len(yy)))
        progress("Avaliacao IS/OOS",j+1,5,started)
    passed("IS_OOS_metric_alignment")
    require(sha256(receipt[0])==receipt[1],"Frozen prediction mutated")
    passed("frozen_identity")
    atomic_table(pa.Table.from_pylist(metrics),root/"metrics.parquet")
    atomic_table(pa.Table.from_pylist(support),root/"support.parquet")
    atomic_table(pa.table({"epoch":np.arange(1,101),"loss":model.loss_history_}),root/"loss_history.parquet")
    atomic_table(pa.Table.from_pylist([dict(file=receipt[0].name,sha256=receipt[1],
        rows=len(pred),columns=len(pred.column_names))]),root/"receipt.parquet")
    # Numeric scalar parameter representation; no nested Arrow list fields.
    records=[]
    def flatten(prefix,v):
        if isinstance(v,dict):
            for k,a in sorted(v.items()): flatten(prefix+"/"+str(k),a)
        elif isinstance(v,(list,tuple)):
            for i,a in enumerate(v): flatten(prefix+"/"+str(i),a)
        else:
            records.append(dict(key=prefix,value_type=type(v).__name__,value=str(v)))
    flatten("neural",model.parameters())
    for j,h in enumerate(HORIZONS):
        for kind,group in refs[j].items():
            for task,ref in group.items(): flatten(f"{h}/{kind}/{task}",ref.parameters())
    require(len({r["key"] for r in records})==len(records),"Unique parameter keys")
    atomic_table(pa.Table.from_pylist(records),root/"parameters.parquet")
    passed("artifact_readback")
    atomic_table(pa.Table.from_pylist(checks),root/"checks.parquet")
    return len(checks),len(metrics),len(pred)


def main():
    started=time.perf_counter()
    root=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    status="FAIL";error="";checks=metrics=origins=0
    try:
        with threadpool_limits(limits=1):
            checks,metrics,origins=run_integration(root,started)
        status="PASS"
    except Exception as exc:
        error=repr(exc)
        raise
    finally:
        src=Path(__file__).resolve().parent
        atomic_table(pa.Table.from_pylist([dict(file=f,sha256=sha256(src/f)) for f in
            ("integrate_wfa_fold.py","read_wfa_fold.py","build_multihorizon_dataset.py",
             "neural_multihorizon.py","neural_model.py","probabilistic_baselines.py",
             "baselines.py","benchmark_fan_learning.py")]),root/"identity.parquet")
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,
            scope="synthetic_only",market_rows_used=0,checks=checks,metric_rows=metrics,
            emitted_origins=origins,seed=SEED,elapsed_seconds=time.perf_counter()-started)]),
            root/"report.parquet")
        print(root,status,flush=True)


if __name__=="__main__":
    main()
