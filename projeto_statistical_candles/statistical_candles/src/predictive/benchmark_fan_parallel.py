"""PRED-05.1: compare independent synthetic folds, one BLAS thread per process."""
import os
# Set before NumPy/Arrow import in every spawned process.
for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","BLIS_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"
from concurrent.futures import ProcessPoolExecutor, as_completed
from multiprocessing import get_context
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
from contextlib import redirect_stdout
import hashlib
import platform
import shutil
import time
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from benchmark_fan_learning import measure, equivalent, peak_rss, SEED, OOS
from build_multihorizon_dataset import DATA, atomic_table, require, progress, sha256

OUT=DATA/"pred05_1_parallel_benchmark"
# Same six jobs and order for every candidate; each includes the full 100 epochs.
JOBS=(30000,60000,90000,30000,60000,90000)
WORKERS=(1,2,4,6)


def fingerprint(model):
    digest=hashlib.sha256()
    for a in (*model.weights_,model.mean_,model.scale_,model.counts_,
              *model.target_scales_.values(),np.asarray(model.loss_history_)):
        a=np.ascontiguousarray(a)
        digest.update(str(a.dtype).encode())
        digest.update(str(a.shape).encode())
        digest.update(a.tobytes())
    return digest.hexdigest()


def worker(job):
    i,n,directory=job
    root=Path(directory)/f"fold_{i:02d}"
    root.mkdir(exist_ok=False)
    started=time.perf_counter()
    # Worker output is local; only coordinator prints progress.
    with open(root/"worker.log","w",encoding="utf-8") as log, redirect_stdout(log):
        row,path,model=measure(n,1,root,started)
    (root/"worker.log").unlink()
    row.update(fold=i,pid=os.getpid(),parameter_fingerprint=fingerprint(model),
               worker_wall_s=time.perf_counter()-started)
    return row,str(path)


def aggregate_rss_upper(rows):
    # Sum lifetime high-water marks of distinct child PIDs + coordinator.
    # Upper bound on simultaneous working sets, not sampled concurrent RSS.
    peaks={}
    for row in rows:
        pid=row["pid"]
        peaks[pid]=max(peaks.get(pid,0),row["peak_process_rss_bytes"])
    return peak_rss()+sum(peaks.values())


def main():
    started=time.perf_counter()
    run=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True,exist_ok=False)
    status="FAIL";error="";summary=[]
    try:
        require((os.cpu_count() or 1)>=6,"Six workers require at least six logical CPUs")
        require(shutil.disk_usage(run).free>=2*1024**3,"Insufficient benchmark disk")
        atomic_table(pa.Table.from_pylist([dict(workers=w,fold=i,n_is=n,n_oos=OOS,
            seed=SEED,epochs=100,batch=128,blas_threads=1)
            for w in WORKERS for i,n in enumerate(JOBS)]),run/"plan.parquet")
        baseline=None
        for w in WORKERS:
            root=run/f"workers_{w}"
            root.mkdir()
            results={}
            t=time.perf_counter()
            # Spawn even for one worker: same process model and startup overhead.
            with ProcessPoolExecutor(max_workers=w,mp_context=get_context("spawn")) as pool:
                futures=[pool.submit(worker,(i,n,str(root))) for i,n in enumerate(JOBS)]
                for f in as_completed(futures):
                    row,path=f.result()
                    require(row["fold"] not in results,"Duplicate fold")
                    results[row["fold"]]=(row,path)
                    progress(f"{w} workers / folds calculados",len(results),len(JOBS),started)
            wall=time.perf_counter()-t
            rows=[]
            t=time.perf_counter()
            for i in range(len(JOBS)):
                row,path=results[i]
                ok=True;diff=0.
                if baseline is not None:
                    ref,ref_path=baseline[i]
                    ok,diff=equivalent(Path(ref_path),Path(path))
                    ok=ok and row["parameter_fingerprint"]==ref["parameter_fingerprint"]
                row.update(workers=w,equivalent=bool(ok),max_difference=float(diff))
                rows.append(row)
                progress(f"{w} workers / equivalencia",i+1,len(JOBS),started)
            verify=time.perf_counter()-t
            # Only coordinator publishes fold summaries in canonical order.
            atomic_table(pa.Table.from_pylist(rows),root/"folds.parquet")
            total=wall+verify
            if baseline is None:
                baseline=results
                serial=total
            speedup=serial/total
            summary.append(dict(workers=w,folds=len(rows),wall_s=wall,
                comparison_s=verify,total_s=total,speedup=speedup,efficiency=speedup/w,
                projected_wall_s=137051.82344099449/speedup,
                aggregate_rss_upper_bytes=aggregate_rss_upper(rows),
                equivalent=all(r["equivalent"] for r in rows),
                max_difference=max(r["max_difference"] for r in rows)))
            atomic_table(pa.Table.from_pylist(summary),run/"measurements.parquet")
        status="PASS"
    except Exception as exc:
        error=repr(exc)
        raise
    finally:
        root=Path(__file__).resolve().parent
        atomic_table(pa.Table.from_pylist([dict(file=k,sha256=sha256(root/k)) for k in
            ("benchmark_fan_parallel.py","benchmark_fan_learning.py","neural_multihorizon.py",
             "neural_model.py","probabilistic_baselines.py","baselines.py")]),run/"identity.parquet")
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,
            scope="synthetic_only",market_rows_used=0,configurations=len(summary),
            seed=SEED,python=platform.python_version(),platform=platform.platform(),
            cpu_count=os.cpu_count(),elapsed_seconds=time.perf_counter()-started)]),run/"report.parquet")
        print(run,status,flush=True)


if __name__=="__main__":
    main()
