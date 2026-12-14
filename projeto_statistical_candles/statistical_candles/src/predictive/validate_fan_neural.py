"""PRED-05.1: synthetic-only verification of the 110-output fan."""
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path
import time
import numpy as np
import pyarrow as pa
import pyarrow.compute as pc
from neural_multihorizon import FanMLP, FAN_TASKS, MONOTONE
from probabilistic_baselines import LEVELS
from build_multihorizon_dataset import DATA, require, atomic_table, progress, sha256

SEED=20261213
OUT=DATA/"pred05_1_neural_validation"


def fixture():
    rng=np.random.default_rng(SEED)
    x=rng.normal(size=(384,50))
    x[:,49]=2.
    d0=2*x[:,0]-x[:,1]
    h=np.sqrt(np.array([5,15,30,60,240]))
    disp=d0[:,None]*h[None,:]
    y=dict(displacement=disp,amplitude=np.abs(disp)+h,
           upper_excursion=np.maximum(disp,0)+h*.1,
           lower_excursion=np.maximum(-disp,0)+h*.1,
           efficiency=np.broadcast_to((np.abs(d0)/(1+np.abs(d0)))[:,None],disp.shape).copy())
    d=np.sign(disp)
    m=rng.random(d.shape)>.25
    m[0]=False
    m[1:5,4]=False
    d[~m]=np.nan
    for v in y.values(): v[~m]=np.nan
    return x,d,y,m


def validate():
    started=time.perf_counter()
    rng=np.random.default_rng(SEED)
    x,d,y,m=fixture()
    rows=[]
    scales={k:np.ones(5) if k=="efficiency" else np.array([1.,2.,3.,4.,5.]) for k in FAN_TASKS}
    z=x[1:9,:].copy()
    mask=m[1:9].copy()
    counts=m.sum(0)
    target={k:v[1:9].copy() for k,v in y.items()}
    labels=d[1:9].copy()
    weights=(rng.normal(0,.1,(50,16)),rng.normal(0,.1,16),
             rng.normal(0,.1,(16,110)),rng.normal(0,.1,110))
    for activation in ("tanh","sigmoid"):
        def calc(w,lab=labels,tar=target):
            return FanMLP.loss_gradients(z,lab,tar,mask,w,scales,counts,len(x),activation)
        loss,g=calc(weights)
        maximum=0.
        # Check every parameter with central differences; random fixture avoids exact ties.
        total=sum(w.size for w in weights)
        done=0
        for a,w in enumerate(weights):
            for idx in np.ndindex(w.shape):
                plus=[v.copy() for v in weights]
                minus=[v.copy() for v in weights]
                plus[a][idx]+=1e-6
                minus[a][idx]-=1e-6
                numeric=(calc(plus)[0]-calc(minus)[0])/2e-6
                analytic=g[a][idx]
                maximum=max(maximum,abs(numeric-analytic))
                require(np.isclose(numeric,analytic,rtol=1e-5,atol=1e-7),
                        "Gradient mismatch "+str((activation,a,idx,numeric,analytic)))
                done+=1
                if done%256==0 or done==total:
                    progress("Gradientes "+activation,done,total,started)
        rows.append(dict(check="gradient_"+activation,value=maximum,status="PASS"))
        other={k:np.where(mask,v,1e100) for k,v in target.items()}
        alt=np.where(mask,labels,999.)
        loss2,g2=calc(weights,alt,other)
        require(loss==loss2 and all(np.array_equal(a,b) for a,b in zip(g,g2)),"Masked target dependence")
        rows.append(dict(check="mask_"+activation,value=0.,status="PASS"))
        # A batch with no eligible long horizon may still train shorter horizons.
        short=mask.copy(); short[:,4]=False
        l,gg=FanMLP.loss_gradients(z,labels,target,short,weights,scales,counts,len(x),activation)
        require(np.isfinite(l) and all(np.isfinite(v).all() for v in gg),"Absent batch horizon")
        rows.append(dict(check="absent_horizon_"+activation,value=l,status="PASS"))
    model=FanMLP()
    n=288
    model.fit(x[:n],d[:n],{k:v[:n] for k,v in y.items()},m[:n],
              on_epoch=lambda i,t,l:progress("Treino sintetico",i,t,started))
    hist=np.asarray(model.loss_history_)
    require(len(hist)==100 and np.isfinite(hist).all() and hist[-1]<hist[0],"Synthetic learning")
    rows.append(dict(check="learning",value=float(hist[-1]/hist[0]),status="PASS"))
    p,q=model.predict(x[n:])
    require(p.shape==(96,5,3) and np.allclose(p.sum(2),1,rtol=0,atol=1e-12),"Probabilities")
    require(sum(w.size for w in model.weights_)==2686,"Parameter count")
    for k,v in q.items():
        require(v.shape==(96,5,len(LEVELS[k])) and (np.diff(v,axis=2)>=0).all(),"Quantile order")
        if k!="displacement": require((v>=0).all(),"Nonnegative domain")
        if k=="efficiency": require((v<=1).all(),"Efficiency bound")
        if k in MONOTONE: require((np.diff(v,axis=1)>=0).all(),"Physical monotonicity")
    rows.append(dict(check="output_invariants",value=2686.,status="PASS"))
    keep=m[:n].any(1)
    require(np.array_equal(model.mean_,x[:n][keep].mean(0)) and model.scale_[49]==1.,"IS scaler")
    for k in FAN_TASKS:
        expected=np.array([1. if k=="efficiency" else max(float(np.median(np.abs(y[k][:n,h][m[:n,h]]))),1.) for h in range(5)])
        require(np.array_equal(expected,model.target_scales_[k]),"IS target scale")
    rows.append(dict(check="is_scaling",value=float(keep.sum()),status="PASS"))
    prm=model.parameters()
    restored=FanMLP()
    restored.mean_=np.array(prm["mean"])
    restored.scale_=np.array(prm["scale"])
    restored.target_scales_={k:np.array(v) for k,v in prm["target_scales"].items()}
    restored.weights_=tuple(np.array(v) for v in prm["weights"])
    pp,qq=restored.predict(x[n:])
    require(np.array_equal(p,pp) and all(np.array_equal(q[k],qq[k]) for k in q),"Portable forward")
    rows.append(dict(check="portable_forward",value=0.,status="PASS"))
    return rows,hist,prm


def main():
    started=time.perf_counter()
    run=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True,exist_ok=False)
    status="FAIL";error="";checks=0
    try:
        rows,hist,prm=validate()
        atomic_table(pa.table({"epoch":np.arange(1,len(hist)+1),"loss":hist}),run/"loss_history.parquet")
        # Flatten weights and normalization into typed numeric records.
        parameters=[]
        for name,v in zip(("w1","b1","w2","b2"),prm["weights"]):
            a=np.asarray(v)
            parameters.append(dict(name=name,shape=list(a.shape),values=a.ravel().tolist()))
        for name in ("mean","scale"):
            a=np.asarray(prm[name])
            parameters.append(dict(name=name,shape=list(a.shape),values=a.ravel().tolist()))
        for k,v in prm["target_scales"].items():
            a=np.asarray(v)
            parameters.append(dict(name="target_scale_"+k,shape=list(a.shape),values=a.tolist()))
        # Scalar columns avoid Arrow list child-name changes during Parquet readback.
        # Preserve rank, dimensions, C-order offset and float64 values explicitly.
        parameter_rows=[]
        for record in parameters:
            shape=record["shape"]
            require(len(shape) in (1,2),"Unsupported parameter rank")
            for offset,value in enumerate(record["values"]):
                parameter_rows.append(dict(name=record["name"],rank=len(shape),
                    dim0=shape[0],dim1=shape[1] if len(shape)==2 else None,
                    offset=offset,value=value))
        schema=pa.schema([("name",pa.string()),("rank",pa.int64()),
            ("dim0",pa.int64()),("dim1",pa.int64()),("offset",pa.int64()),
            ("value",pa.float64())])
        table=pa.Table.from_pylist(parameter_rows,schema=schema)
        require(len(table)==2811,"Parameter scalar count")
        atomic_table(table,run/"parameters.parquet")
        import pyarrow.parquet as pq
        disk=pq.read_table(run/"parameters.parquet")
        restored={}
        for record in parameters:
            name=record["name"]
            selected=disk.filter(pc.equal(disk["name"],name))
            require(selected["offset"].to_pylist()==list(range(len(record["values"]))),
                    "Parameter offset mismatch")
            shape=record["shape"]
            require(selected["rank"].to_pylist()==[len(shape)]*len(selected)
                    and selected["dim0"].to_pylist()==[shape[0]]*len(selected)
                    and selected["dim1"].to_pylist()==[shape[1] if len(shape)==2 else None]*len(selected),
                    "Parameter shape mismatch")
            value=selected["value"].to_numpy().reshape(shape)
            expected=np.asarray(record["values"],dtype=np.float64).reshape(shape)
            require(np.array_equal(value.view(np.uint64),expected.view(np.uint64)),
                    "Parameter bitwise roundtrip")
            restored[name]=value
        rows.append(dict(check="parameter_parquet_roundtrip",value=float(len(disk)),status="PASS"))
        atomic_table(pa.Table.from_pylist(rows),run/"checks.parquet")
        checks=len(rows)
        status="PASS"
    except Exception as exc:
        error=repr(exc)
        raise
    finally:
        root=Path(__file__).resolve().parent
        ids=[dict(file=k,sha256=sha256(root/k)) for k in
             ("validate_fan_neural.py","neural_multihorizon.py","neural_model.py",
              "probabilistic_baselines.py","baselines.py")]
        atomic_table(pa.Table.from_pylist(ids),run/"identity.parquet")
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,checks=checks,
            seed=SEED,scope="synthetic_only",market_rows_used=0,
            elapsed_seconds=time.perf_counter()-started)]),run/"report.parquet")
        print(run,status,flush=True)


if __name__=="__main__":
    main()
