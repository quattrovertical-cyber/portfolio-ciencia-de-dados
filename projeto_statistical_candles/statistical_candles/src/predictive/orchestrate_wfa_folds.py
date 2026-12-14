"""PRED-05.1: synthetic recoverable fold orchestration, never market data."""
import os
for key in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","BLIS_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[key]="1"
from concurrent.futures import ProcessPoolExecutor
from multiprocessing import get_context
from contextlib import redirect_stdout
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import hashlib
import shutil
import time
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from threadpoolctl import threadpool_limits
from integrate_wfa_fold import run_integration
from build_multihorizon_dataset import DATA, atomic_table, require, progress, sha256
from parquet_run import ParquetRun

OUT=DATA/"pred05_1_orchestration"
UNITS=tuple(f"fold_{i:02d}" for i in range(6))
WORKERS=6
FILES=("features","targets","checks","predictions","receipt","metrics","support","parameters","loss_history")
CONSOLIDATE=("predictions","metrics","support","parameters","loss_history")
SCHEMA=pa.schema([("fold",pa.string()),("file",pa.string()),("sha256",pa.string()),
                  ("rows",pa.int64()),("bytes",pa.int64())])


def identity():
    src=Path(__file__).resolve().parent
    paths=[src/f for f in ("orchestrate_wfa_folds.py","integrate_wfa_fold.py","read_wfa_fold.py",
        "build_multihorizon_dataset.py","neural_multihorizon.py","neural_model.py",
        "probabilistic_baselines.py","baselines.py","benchmark_fan_learning.py",
        "build_supervised_dataset.py","audit_wfa_support.py")]
    paths.append(src.parent/"ingestion/parquet_run.py")
    rows=[dict(file=str(p.relative_to(src.parent)),sha256=sha256(p)) for p in paths]
    rows.extend([dict(file="numpy",sha256=np.__version__),dict(file="pyarrow",sha256=pa.__version__)])
    table=pa.Table.from_pylist(rows)
    digest=hashlib.sha256(repr(rows).encode()).hexdigest()
    return table,digest


def inventory(root,unit):
    directory=root/unit
    rows=[]
    for name in FILES:
        path=directory/(name+".parquet")
        require(path.is_file(),"Missing fold output: "+str(path))
        rows.append(dict(fold=unit,file=name,sha256=sha256(path),
                         rows=pq.ParquetFile(path).metadata.num_rows,bytes=path.stat().st_size))
    return pa.Table.from_pylist(rows,schema=SCHEMA)


def worker(args):
    root,unit=args
    root=Path(root)
    directory=root/unit
    require(not directory.exists(),"Worker must not overwrite an existing directory")
    directory.mkdir()
    with open(os.devnull,"w",encoding="utf-8") as sink,redirect_stdout(sink),threadpool_limits(limits=1):
        checks,metrics,origins=run_integration(directory,time.perf_counter())
    require((checks,metrics,origins)==(8,7320,720),"Integrated fixture result")
    return unit


def open_run(root,digest):
    run=ParquetRun(root/"checkpoint",UNITS,SCHEMA,digest)
    require(not run.complete,"Checkpoint inventory must retain its fragments")
    for entry in run.records:
        unit=entry["unit"]
        recorded=pq.read_table(run.fragment(unit))
        require(recorded.equals(inventory(root,unit),check_metadata=True),
                "Confirmed artifact corruption: "+unit)
    return run


def execute(root,digest,workers,limit=None):
    root.mkdir(exist_ok=True)
    run=open_run(root,digest)
    pending=list(UNITS[len(run.records):])
    if limit is not None: pending=pending[:limit]
    # Orphan directories have no committed manifest record. Preserve evidence by rename.
    for unit in pending:
        path=root/unit
        if path.exists():
            path.rename(root/(unit+"_orphan_"+uuid4().hex[:8]))
    started=time.perf_counter()
    if pending:
        with ProcessPoolExecutor(max_workers=workers,mp_context=get_context("spawn")) as pool:
            futures={u:pool.submit(worker,(str(root),u)) for u in pending}
            # Await canonical order; only coordinator confirms completed units.
            for u in pending:
                require(futures[u].result()==u,"Wrong worker identity")
                table=inventory(root,u)
                run.write_unit(u,table)
                progress("Folds confirmados "+root.name,len(run.records),len(UNITS),started)
    return open_run(root,digest)


def consolidate(root,digest):
    checkpoint=open_run(root,digest)
    require(checkpoint.next_unit is None,"Incomplete fold coverage")
    final=root/"consolidated";final.mkdir(exist_ok=True)
    outputs=[]
    for name in CONSOLIDATE:
        first=pq.read_table(root/UNITS[0]/(name+".parquet"))
        schema=first.append_column("fold_id",pa.array([UNITS[0]]*len(first),type=pa.string())).schema
        run=ParquetRun(final/name,UNITS,schema,digest+"|"+name)
        while run.next_unit is not None:
            u=run.next_unit
            table=pq.read_table(root/u/(name+".parquet"))
            table=table.append_column("fold_id",pa.array([u]*len(table),type=pa.string()))
            run.write_unit(u,table)
        path=run.consolidate(cleanup=True)
        outputs.append(dict(file=name,sha256=sha256(path),rows=pq.ParquetFile(path).metadata.num_rows))
    atomic_table(pa.Table.from_pylist(outputs),final/"manifest.parquet")


def compare(a,b):
    # Compare logical content, not compression or container metadata.
    for unit in UNITS:
        for name in FILES:
            if name=="receipt":
                # Receipt has a physical hash; validate against its own inventory, not the other file.
                for root in (a,b):
                    receipt=pq.read_table(root/unit/"receipt.parquet").to_pylist()[0]
                    require(receipt["sha256"]==sha256(root/unit/"predictions.parquet"),"Receipt mismatch")
                continue
            x=pq.read_table(a/unit/(name+".parquet"))
            y=pq.read_table(b/unit/(name+".parquet"))
            require(x.equals(y,check_metadata=True),"Serial/resume mismatch "+unit+"/"+name)
    for name in CONSOLIDATE:
        a_file=a/"consolidated"/name/"dataset.parquet"
        b_file=b/"consolidated"/name/"dataset.parquet"
        x=pq.ParquetFile(a_file);y=pq.ParquetFile(b_file)
        require(x.metadata.num_rows==y.metadata.num_rows and x.schema_arrow.equals(y.schema_arrow),
                "Consolidated metadata mismatch")
        import itertools
        for left,right in itertools.zip_longest(x.iter_batches(batch_size=4096),y.iter_batches(batch_size=4096)):
            require(left is not None and right is not None and left.equals(right),
                    "Consolidated content mismatch")


def main():
    started=time.perf_counter()
    root=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    status="FAIL";error="";checks=[]
    def passed(name):
        checks.append(dict(check=name,status="PASS"))
        atomic_table(pa.Table.from_pylist(checks),root/"checks.parquet")
    try:
        require(shutil.disk_usage(root).free>=1024**3,"Fixture disk budget")
        ids,digest=identity()
        atomic_table(ids,root/"identity.parquet")
        atomic_table(pa.Table.from_pylist([dict(fold=u,workers=WORKERS,blas_threads=1,
            seed=20261213,identity=digest) for u in UNITS]),root/"plan.parquet")
        serial=root/"serial";resumed=root/"resumed"
        execute(serial,digest,1)
        passed("serial_full")
        partial=execute(resumed,digest,WORKERS,limit=2)
        require(partial.next_unit==UNITS[2],"Interrupted prefix")
        before={u:inventory(resumed,u) for u in UNITS[:2]}
        # Simulated crash orphan: unconfirmed directory must not become authoritative.
        orphan=resumed/UNITS[2];orphan.mkdir()
        atomic_table(pa.table({"incomplete":[True]}),orphan/"partial.parquet")
        passed("controlled_interruption")
        execute(resumed,digest,WORKERS)
        require(all(before[u].equals(inventory(resumed,u)) for u in before),"Confirmed fold changed")
        require(len(list(resumed.glob(UNITS[2]+"_orphan_*")))==1,"Orphan not preserved")
        passed("resume_without_retraining_confirmed")
        # Negative test: changed configuration must be rejected.
        try: open_run(resumed,digest+"invalid")
        except ValueError: pass
        else: raise ValueError("Changed identity accepted")
        passed("identity_rejection")
        # Corruption check with reversible byte mutation; restore even if test fails.
        path=resumed/UNITS[0]/"receipt.parquet"
        original=path.read_bytes()
        try:
            with path.open("ab") as f: f.write(b"corruption")
            try: open_run(resumed,digest)
            except ValueError: pass
            else: raise ValueError("Corruption accepted")
        finally: path.write_bytes(original)
        open_run(resumed,digest)
        passed("corruption_rejection")
        consolidate(serial,digest);consolidate(resumed,digest)
        compare(serial,resumed)
        passed("serial_parallel_resume_and_consolidation_equivalence")
        status="PASS"
    except Exception as exc:
        error=repr(exc)
        raise
    finally:
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,checks=len(checks),
            scope="synthetic_only",market_rows_used=0,planned_folds=len(UNITS),workers=WORKERS,
            elapsed_seconds=time.perf_counter()-started)]),root/"report.parquet")
        print(root,status,flush=True)


if __name__=="__main__":
    main()
