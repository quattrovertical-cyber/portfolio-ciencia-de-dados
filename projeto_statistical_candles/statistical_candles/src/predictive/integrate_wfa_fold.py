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
from read_wfa_fold import FoldReader, KEYS, select_features, canonical_keys, eligible_targets, MARKET_AUTHORIZED
from build_multihorizon_dataset import (DATA, X, META, HORIZONS, geometry,
    frame_targets, atomic_table, require, progress, sha256)
from neural_multihorizon import FanMLP
from probabilistic_baselines import (TASKS, LEVELS, fit_horizon_references,
    direction_metrics, quantile_metrics)
from benchmark_fan_learning import prediction_batches

OUT=DATA/"pred05_1_fold_integration"
KINDS=("neural","unconditional","conditional")
SEED=20261213


def make_fixture(root,variant=0):
    rng=np.random.default_rng(SEED+variant)
    n=1500
    t=np.datetime64("2020-01-01T00:00","ns")+np.arange(n)*np.timedelta64(1,"m")
    t[1100:]+=np.timedelta64(10,"m")
    c=100+np.cumsum(rng.choice([-1.,0.,1.],n))
    c[400:430]=c[399]
    if variant: c[900:950]=c[899]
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


def fit_fold(reader,started,expected=None):
    require(reader.synthetic or MARKET_AUTHORIZED,"Market gate closed")
    base=select_features(reader.features,reader.fold["is_start"],reader.fold["is_end"])
    keys=base["end_index"].to_numpy()
    if expected is not None: require(len(base)==expected['is_origins'],'IS plan origins')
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
        if expected is not None: require(len(y)==expected[f'is_eligible_{h}'],'IS plan support')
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


def execute_planned_fold(reader, expected, root, started, diagnostics=False, exposure_plan=None, exposure_boundaries=(2700304,2710304)):
    """Shared causal kernel candidate; real execution remains prohibited."""
    require(reader.synthetic or MARKET_AUTHORIZED, "Market gate closed")
    require(all(reader.fold[k]==expected[k] for k in
        ("is_start","is_end","oos_start","oos_end")), "Plan boundaries")
    cpu=time.process_time()
    model,refs,base,mask=fit_fold(reader,started,expected)
    oos=reader.prediction_features()
    require(len(oos)==expected["oos_origins"],"OOS plan origins")
    # Seal the synthetic target file during emission and freeze.
    # This path is never enabled for market files.
    # Real shared inputs must never be renamed by workers. The emission
    # interface receives only model, references and retrospective features.
    hidden=reader._targets.with_suffix(".sealed") if reader.synthetic else None
    if hidden is not None:
        require(not hidden.exists(),"Unexpected sealed fixture")
        reader._targets.rename(hidden)
    try:
        pred=emit(model,refs,oos)
        require(len(pred.column_names)==332,"Prediction schema")
        receipt=reader.freeze(pred,root/"predictions.parquet")
    finally:
        if hidden is not None: hidden.rename(reader._targets)
    metrics=[];support=[];primary_rows=[];coherence_rows=[];exposure_rows=[]
    def exposure(pp,yy,h,part):
        if exposure_plan is None: return
        from preflight_wfa_campaign import exposure_masks
        from wfa_diagnostics import primary
        masks=exposure_masks(yy['end_index'].to_numpy(),h,*exposure_boundaries)
        expected_counts=exposure_plan[(part,h)]
        for name,m in masks.items():
            require(int(m.sum())==expected_counts[name], 'Exposure count '+part+'/'+str(h)+'/'+name)
            for row in primary(pp.filter(pa.array(m)),yy.filter(pa.array(m)),h,part):
                exposure_rows.append(dict(exposure=name,**row))
    if diagnostics:
        from wfa_diagnostics import primary, coherence
        coherence_rows.extend(coherence(pred,'OOS_emitted'))
    is_pred=emit(model,refs,base)
    if diagnostics: coherence_rows.extend(coherence(is_pred,'IS_origins'))
    for j,h in enumerate(HORIZONS):
        _,y=reader.training(h)
        pp=is_pred.filter(pa.array(mask[:,j]))
        require(all(pp[k].equals(y[k]) for k in KEYS),"IS join")
        metrics.extend(metrics_for(pp,y,h,"IS"))
        if diagnostics: primary_rows.extend(primary(pp,y,h,"IS"))
        exposure(pp,y,h,"IS")
        pp,y=reader.evaluate(receipt,h)
        require(len(y)==expected[f"oos_eligible_{h}"],"OOS plan support")
        require(all(pp[k].equals(y[k]) for k in KEYS),"OOS join")
        metrics.extend(metrics_for(pp,y,h,"OOS"))
        if diagnostics: primary_rows.extend(primary(pp,y,h,"OOS"))
        exposure(pp,y,h,"OOS")
        support.append(dict(horizon=h,is_eligible=int(mask[:,j].sum()),
            oos_emitted=len(oos),oos_evaluated=len(y)))
        progress("Avaliacao por horizonte",j+1,5,started)
    require(sha256(receipt[0])==receipt[1],"Frozen identity")
    atomic_table(pa.Table.from_pylist(metrics),root/"metrics.parquet")
    atomic_table(pa.Table.from_pylist(support),root/"support.parquet")
    atomic_table(pa.table({"epoch":np.arange(1,101),"loss":model.loss_history_}),root/"loss_history.parquet")
    atomic_table(pa.Table.from_pylist([dict(file=receipt[0].name,sha256=receipt[1],rows=len(pred),
        columns=len(pred.column_names))]),root/"receipt.parquet")
    records=[]
    def flatten(prefix,v):
        if isinstance(v,dict):
            for k,a in sorted(v.items()): flatten(prefix+"/"+str(k),a)
        elif isinstance(v,(list,tuple)):
            for i,a in enumerate(v): flatten(prefix+"/"+str(i),a)
        else: records.append(dict(key=prefix,value_type=type(v).__name__,value=str(v)))
    flatten("neural",model.parameters())
    for j,h in enumerate(HORIZONS):
        for kind,group in refs[j].items():
            for task,ref in group.items(): flatten(f"{h}/{kind}/{task}",ref.parameters())
    require(len({r["key"] for r in records})==len(records),"Unique parameters")
    atomic_table(pa.Table.from_pylist(records),root/"parameters.parquet")
    if diagnostics:
        atomic_table(pa.Table.from_pylist(primary_rows),root/"primary.parquet")
        atomic_table(pa.Table.from_pylist(coherence_rows),root/"coherence.parquet")
    if exposure_plan is not None:
        atomic_table(pa.Table.from_pylist(exposure_rows),root/"exposure.parquet")
    return dict(cpu_seconds=time.process_time()-cpu,origins=len(pred),metric_rows=len(metrics))


def planned_fixture(root,variant):
    fp,tp,fold,t,seg,ids=make_fixture(root,variant)
    if variant: fold.update(is_end=t[800],oos_start=t[800])
    expected=dict(fold)
    for part in ("is","oos"):
        a,b=fold[part+"_start"],fold[part+"_end"]
        origins=[int(i) for i in ids if t[i-14]>=a and
            t[i]+np.timedelta64(1,"m")<b and i not in (100,850)]
        expected[part+"_origins"]=len(origins)
        for h in HORIZONS:
            expected[f"{part}_eligible_{h}"]=sum(i+h<len(t) and seg[i+h]==seg[i]
                and t[i+h]+np.timedelta64(1,"m")<=b for i in origins)
    return FoldReader(fp,tp,fold,synthetic=True),expected


def planned_main():
    started=time.perf_counter()
    root=DATA/"pred05_1_planned_fold"/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    status="FAIL";error="";records=[]
    try:
        from campaign_executor import inspect_plan
        real=inspect_plan()
        require(len(real)==820,"Real plan identity")
        with threadpool_limits(limits=1):
            for variant in (0,1):
                directory=root/f"fixture_{variant}"
                directory.mkdir()
                reader,expected=planned_fixture(directory,variant)
                # Fail on an intentionally wrong audited count before training.
                bad=dict(expected,is_origins=expected["is_origins"]+1)
                reject(lambda:execute_planned_fold(reader,bad,directory,started),"plan mismatch")
                reject(lambda:execute_planned_fold(FoldReader(reader.features,reader._targets,reader.fold),
                    expected,directory,started),"market gate")
                atomic_table(pa.Table.from_pylist([{k:(pd.Timestamp(v) if isinstance(v,np.datetime64) else v)
                    for k,v in expected.items()}]),directory/"plan.parquet")
                result=execute_planned_fold(reader,expected,directory,started)
                support=pq.read_table(directory/"support.parquet").to_pylist()
                require(len(support)==5 and all(
                    row["horizon"]==h and row["is_eligible"]==expected[f"is_eligible_{h}"]
                    and row["oos_evaluated"]==expected[f"oos_eligible_{h}"]
                    and row["oos_emitted"]==expected["oos_origins"]
                    for h,row in zip(HORIZONS,support)),"Persisted plan reconciliation")
                require(result["metric_rows"]==7320,"Metric geometry")
                records.append(dict(variant=variant,reconciled_counts=10,
                    negative_checks=2,**result))
                progress("Fixtures distintas",variant+1,2,started)
        require(records[0]["origins"]!=records[1]["origins"],"Distinct fold geometry")
        atomic_table(pa.Table.from_pylist(records),root/"measurements.parquet")
        status="PASS"
    except Exception as exc:
        error=repr(exc)
        raise
    finally:
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,market_fits=0,
            fixtures=len(records),reconciled_counts=sum(r["reconciled_counts"] for r in records),
            negative_checks=sum(r["negative_checks"] for r in records),
            elapsed_seconds=time.perf_counter()-started)]),root/"report.parquet")
        src=Path(__file__).resolve().parent
        atomic_table(pa.Table.from_pylist([dict(file=f,sha256=sha256(src/f)) for f in
            ("integrate_wfa_fold.py","read_wfa_fold.py","campaign_executor.py",
             "neural_multihorizon.py","probabilistic_baselines.py","benchmark_fan_learning.py")]),root/"identity.parquet")
        print(root,status,flush=True)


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
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--planned",action="store_true")
    args=parser.parse_args()
    if args.planned: planned_main()
    else: main()
