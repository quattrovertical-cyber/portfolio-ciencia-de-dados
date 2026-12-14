"""PRED-05.1: bounded synthetic benchmark, no market files or targets."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import os
import platform
import shutil
import time
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits
from neural_multihorizon import FanMLP, FAN_TASKS
from probabilistic_baselines import HORIZONS, LEVELS, fit_horizon_references
from build_multihorizon_dataset import DATA, atomic_table, require, progress, sha256

OUT=DATA/"pred05_1_learning_benchmark"
SEED=20261213
SIZES=(30000,60000,90000)
OOS=7000
BATCH=1024


def peak_rss():
    # Process lifetime high-water mark, not a per-candidate isolated measurement.
    if os.name=="nt":
        import ctypes as c
        from ctypes import wintypes as w
        class Counters(c.Structure):
            _fields_=[("cb",w.DWORD),("PageFaultCount",w.DWORD)]+[
                (k,c.c_size_t) for k in ("PeakWorkingSetSize","WorkingSetSize",
                "QuotaPeakPagedPoolUsage","QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage","QuotaNonPagedPoolUsage",
                "PagefileUsage","PeakPagefileUsage")]
        kernel=c.WinDLL("kernel32",use_last_error=True)
        kernel.GetCurrentProcess.restype=w.HANDLE
        psapi=c.WinDLL("psapi",use_last_error=True)
        psapi.GetProcessMemoryInfo.argtypes=[w.HANDLE,c.POINTER(Counters),w.DWORD]
        psapi.GetProcessMemoryInfo.restype=w.BOOL
        m=Counters();m.cb=c.sizeof(m)
        require(psapi.GetProcessMemoryInfo(kernel.GetCurrentProcess(),c.byref(m),m.cb),"RSS measurement")
        return int(m.PeakWorkingSetSize)
    import resource
    return int(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss*(1 if platform.system()=="Darwin" else 1024))


def fixture(n):
    rng=np.random.default_rng(SEED)
    x=rng.normal(size=(n+OOS,50))
    d0=2*x[:,0]-x[:,1]+rng.normal(0,.2,len(x))
    h=np.sqrt(np.asarray(HORIZONS))
    d=d0[:,None]*h
    y=dict(displacement=d,amplitude=np.abs(d)+h,
           upper_excursion=np.maximum(d,0)+h*.1,
           lower_excursion=np.maximum(-d,0)+h*.1,
           efficiency=np.broadcast_to((np.abs(d0)/(1+np.abs(d0)))[:,None],d.shape).copy())
    labels=np.sign(d)
    # Approximate support attrition, not observed target distributions.
    m=rng.random((n,5))<np.array([.99,.98,.97,.95,.82])
    labels=labels[:n].copy()
    labels[~m]=np.nan
    y={k:v[:n].copy() for k,v in y.items()}
    for v in y.values(): v[~m]=np.nan
    return x[:n],labels,y,m,x[n:]


def prediction_batches(model,refs,x):
    for start in range(0,len(x),BATCH):
        xx=x[start:start+BATCH]
        p,q=model.predict(xx)
        cols={"origin":np.arange(start,start+len(xx),dtype=np.int64)}
        for j,h in enumerate(HORIZONS):
            for kind in ("neural","unconditional","conditional"):
                group=refs[j].get(kind)
                pp=p[:,j] if kind=="neural" else group["direction"].predict(xx)
                for k in range(3): cols[f"{kind}_{h}_p{k}"]=pp[:,k]
                for task,levels in LEVELS.items():
                    qq=q[task][:,j] if kind=="neural" else group[task].predict(xx)
                    for k in range(len(levels)): cols[f"{kind}_{h}_{task}_{k}"]=qq[:,k]
        require(len(cols)==331,"Prediction schema")
        yield pa.table(cols)


def measure(n,threads,root,started):
    t=time.perf_counter()
    x,d,y,m,xx=fixture(n)
    generate=time.perf_counter()-t
    with threadpool_limits(limits=threads):
        t=time.perf_counter()
        model=FanMLP().fit(x,d,y,m,on_epoch=lambda i,total,l:
            progress(f"{n} IS / {threads} threads / epocas",i,total,started)
            if i%5==0 or i==total else None)
        neural=time.perf_counter()-t
        t=time.perf_counter()
        refs=[]
        for j,h in enumerate(HORIZONS):
            mask=m[:,j]
            refs.append(fit_horizon_references(x[mask],dict(direction=d[mask,j],
                        **{k:v[mask,j] for k,v in y.items()})))
            progress("Referencias "+str(n),j+1,5,started)
        reference=time.perf_counter()-t
        path=root/f"predictions_{n}_{threads}.parquet"
        require(not path.exists(),"Refuse overwrite")
        tmp=path.with_suffix(".parquet.tmp")
        predict=write=read=0.
        iterator=iter(prediction_batches(model,refs,xx))
        writer=None
        try:
            while True:
                t=time.perf_counter()
                try: table=next(iterator)
                except StopIteration: break
                predict+=time.perf_counter()-t
                t=time.perf_counter()
                if writer is None: writer=pq.ParquetWriter(tmp,table.schema,compression="zstd",compression_level=3)
                writer.write_table(table)
                write+=time.perf_counter()-t
            t=time.perf_counter()
            writer.close();writer=None
            write+=time.perf_counter()-t
        finally:
            if writer is not None: writer.close()
        t=time.perf_counter()
        pf=pq.ParquetFile(tmp)
        require(pf.metadata.num_rows==OOS,"Prediction count")
        # Recompute bounded batches for exact content verification.
        for j,expected in enumerate(prediction_batches(model,refs,xx)):
            require(expected.equals(pf.read_row_group(j),check_metadata=True),"Prediction readback")
        read=time.perf_counter()-t
        del pf
        os.replace(tmp,path)
        require(pq.ParquetFile(path).metadata.num_rows==OOS,"Published count")
        result=dict(n_is=n,n_oos=OOS,threads=threads,generate_s=generate,
            neural_s=neural,references_s=reference,predict_s=predict,write_s=write,
            verify_recompute_s=read,total_s=generate+neural+reference+predict+write+read,
            peak_process_rss_bytes=peak_rss(),prediction_bytes=path.stat().st_size,
            prediction_sha256=sha256(path),loss_first=model.loss_history_[0],
            loss_last=model.loss_history_[-1])
        return result,path,model


def equivalent(a,b):
    fa=pq.ParquetFile(a);fb=pq.ParquetFile(b)
    require(fa.schema_arrow.equals(fb.schema_arrow,check_metadata=True),"Candidate schema")
    maximum=0.
    ok=True
    for i in range(fa.num_row_groups):
        x=fa.read_row_group(i);y=fb.read_row_group(i)
        for k in x.column_names:
            u=x[k].to_numpy();v=y[k].to_numpy()
            if k=="origin":
                ok &= np.array_equal(u,v)
            else:
                maximum=max(maximum,float(np.max(np.abs(u-v))))
                ok &= bool(np.allclose(u,v,rtol=1e-10,atol=1e-10))
    return bool(ok),maximum


def main():
    started=time.perf_counter()
    run=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True,exist_ok=False)
    status="FAIL";error="";records=[]
    free=shutil.disk_usage(run).free
    candidate=min(2,os.cpu_count() or 1)
    try:
        require(free>512*1024**2,"Benchmark free disk")
        atomic_table(pa.Table.from_pylist([dict(n_is=n,n_oos=OOS,threads=t,seed=SEED,
            epochs=100,batch=128,learning_rate=.01) for n in SIZES for t in
            ([1,candidate] if n==SIZES[0] and candidate>1 else [1])]),run/"plan.parquet")
        for n in SIZES:
            base,path,model=measure(n,1,run,started)
            base.update(equivalent=True,max_difference=0.,speedup=1.)
            records.append(base)
            atomic_table(pa.Table.from_pylist(records),run/"measurements.parquet")
            if n==SIZES[0] and candidate>1:
                alt,other,model2=measure(n,candidate,run,started)
                ok,diff=equivalent(path,other)
                ok &= all(np.allclose(a,b,rtol=1e-10,atol=1e-10) for a,b in zip(model.weights_,model2.weights_))
                alt.update(equivalent=bool(ok),max_difference=diff,speedup=base["total_s"]/alt["total_s"])
                records.append(alt)
                atomic_table(pa.Table.from_pylist(records),run/"measurements.parquet")
        # Conservative upper envelope: 410 one-month folds and 410 up-to-quarter folds.
        serial={r["n_is"]:r for r in records if r["threads"]==1}
        seconds=410*(serial[30000]["total_s"]+serial[90000]["total_s"])
        bytes_per_origin=max(r["prediction_bytes"]/OOS for r in records)
        output_bytes=int(bytes_per_origin*2728616*2)
        atomic_table(pa.Table.from_pylist([dict(projected_wall_s=seconds,
            projected_prediction_bytes=output_bytes,
            minimum_prediction_disk_bytes=2*output_bytes+64*1024**2,
            free_disk_bytes=free,peak_process_rss_bytes=peak_rss(),
            budget_24h_candidate=seconds<=86400,budget_4gib_candidate=peak_rss()<=4*1024**3,
            projection="synthetic_upper_size_envelope_not_measured_campaign")]),run/"projection.parquet")
        status="PASS"
    except Exception as exc:
        error=repr(exc)
        raise
    finally:
        root=Path(__file__).resolve().parent
        atomic_table(pa.Table.from_pylist([dict(file=k,sha256=sha256(root/k)) for k in
            ("benchmark_fan_learning.py","neural_multihorizon.py","neural_model.py","probabilistic_baselines.py","baselines.py")]),run/"identity.parquet")
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,scope="synthetic_only",
            market_rows_used=0,configurations=len(records),seed=SEED,
            python=platform.python_version(),numpy=np.__version__,platform=platform.platform(),
            cpu_count=os.cpu_count(),peak_process_rss_bytes=peak_rss(),
            elapsed_seconds=time.perf_counter()-started)]),run/"report.parquet")
        print(run,status,flush=True)


if __name__=="__main__":
    main()
