"""Campaign coordinator candidate. External resume, synthetic execution only.
Real plan inspection is metadata-only. Market fitting stays hard-disabled.
"""
import os
for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS","BLIS_NUM_THREADS","NUMEXPR_NUM_THREADS"):
    os.environ[name]="1"
import argparse
from concurrent.futures import ProcessPoolExecutor
from contextlib import contextmanager
from datetime import datetime, timezone
import hashlib
from multiprocessing import get_context
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import time
from uuid import uuid4
import pyarrow as pa
import pyarrow.parquet as pq
from build_multihorizon_dataset import DATA, atomic_table, require, progress, sha256
from orchestrate_wfa_folds import (UNITS, WORKERS, identity, inventory, worker,
    open_run, consolidate, compare)

OUT=DATA/"pred05_1_campaign_executor"
PREFLIGHT=DATA/"pred05_1_campaign_preflight/20261214T235612Z_a9588956"
REFERENCE=DATA/"pred05_1_orchestration/20261214T234915Z_88e020df/serial"
PLAN_BLOB="ce6187c914f4dbaf1166ae23601588b3a63212e6"
PROJECTION_BLOB="20ce160f7a1474741977a26968c218c967ffdef0"
REFERENCE_MANIFEST="4ba0a738b7b203eb9496a7846e1192a500c0b555"


def git_blob(path):
    data=path.read_bytes()
    return hashlib.sha1(("blob "+str(len(data))+"\0").encode()+data).hexdigest()


def inspect_plan():
    for name,digest in (("fold_plan",PLAN_BLOB),("projection",PROJECTION_BLOB)):
        require(git_blob(PREFLIGHT/(name+".parquet"))==digest,"Preflight artifact identity")
    rows=pq.read_table(PREFLIGHT/"fold_plan.parquet").to_pylist()
    require(len(rows)==820 and [r["order"] for r in rows]==list(range(820)),"Plan order")
    require(len({r["fold_id"] for r in rows})==820,"Duplicate fold")
    require(all(r["is_end"]==r["oos_start"] and r["is_start"]<r["is_end"]<r["oos_end"]
                for r in rows),"Temporal boundaries")
    require(sum(r["mode"]=="rolling" for r in rows)==410 and
            sum(r["mode"]=="anchored_cyclic" for r in rows)==410,"Mode coverage")
    return rows


def run_identity():
    table,_=identity()
    extra=pa.Table.from_pylist([
        dict(file="campaign_executor.py",sha256=sha256(Path(__file__))),
        dict(file="python",sha256=platform.python_version()),
        dict(file="preflight_plan",sha256=sha256(PREFLIGHT/"fold_plan.parquet")),
        dict(file="preflight_projection",sha256=sha256(PREFLIGHT/"projection.parquet"))])
    table=pa.concat_tables([table,extra])
    return table,hashlib.sha256(repr(table.to_pylist()).encode()).hexdigest()


@contextmanager
def coordinator_lock(root):
    # OS releases lock on process exit; never unlink the lock pathname.
    with (root/"coordinator.lock").open("a+b") as f:
        f.seek(0,2)
        if f.tell()==0: f.write(b"0");f.flush()
        f.seek(0)
        if os.name=="nt":
            import msvcrt
            msvcrt.locking(f.fileno(),msvcrt.LK_NBLCK,1)
            try: yield
            finally:
                f.seek(0);msvcrt.locking(f.fileno(),msvcrt.LK_UNLCK,1)
        else:
            import fcntl
            fcntl.flock(f.fileno(),fcntl.LOCK_EX|fcntl.LOCK_NB)
            try: yield
            finally: fcntl.flock(f.fileno(),fcntl.LOCK_UN)


def run_path(rid):
    require(rid and all(c.isalnum() or c in "-_" for c in rid),"Invalid run ID")
    return OUT/rid


def phase(root,limit=None,create=False):
    if create:
        root.mkdir(parents=True,exist_ok=False)
    else:
        require(root.is_dir(),"Unknown run")
    with coordinator_lock(root):
        started=time.perf_counter()
        attempt=root/("attempt_"+uuid4().hex)
        attempt.mkdir()
        status="FAIL";error="";confirmed_before=confirmed_after=0
        try:
            real_plan=inspect_plan()
            ids,digest=run_identity()
            plan=pa.Table.from_pylist([dict(fold=u,order=i,workers=WORKERS,blas_threads=1,
                identity=digest,scope="synthetic_only") for i,u in enumerate(UNITS)])
            if create:
                atomic_table(ids,root/"identity.parquet")
                atomic_table(plan,root/"plan.parquet")
            else:
                require(ids.equals(pq.read_table(root/"identity.parquet"),check_metadata=True),
                        "Dependency identity changed")
                require(plan.equals(pq.read_table(root/"plan.parquet"),check_metadata=True),
                        "Execution plan changed")
            data=root/"folds";data.mkdir(exist_ok=True)
            run=open_run(data,digest)
            confirmed_before=confirmed_after=len(run.records)
            pending=list(UNITS[confirmed_before:])
            if limit is not None: pending=pending[:limit]
            # Workers write only into unique attempt directories. A worker surviving a
            # coordinator crash cannot publish into the canonical fold namespace.
            stage=attempt/"staging";stage.mkdir()
            if pending:
                with ProcessPoolExecutor(max_workers=WORKERS,mp_context=get_context("spawn")) as pool:
                    futures={u:pool.submit(worker,(str(stage),u)) for u in pending}
                    for u in pending:
                        require(futures[u].result()==u,"Worker identity")
                        record=inventory(stage,u)
                        target=data/u
                        if target.exists():
                            target.rename(attempt/(u+"_orphan_"+uuid4().hex[:8]))
                        (stage/u).rename(target)
                        require(record.equals(inventory(data,u),check_metadata=True),"Promotion identity")
                        run.write_unit(u,record)
                        confirmed_after=len(run.records)
                        progress("Folds confirmados",confirmed_after,len(UNITS),started)
            run=open_run(data,digest)
            require(len(run.records)==confirmed_after,"Manifest count")
            if confirmed_after==len(UNITS):
                consolidate(data,digest)
                status="PASS"
            else:
                status="PARTIAL"
        except Exception as exc:
            error=repr(exc)
            raise
        finally:
            atomic_table(pa.Table.from_pylist([dict(status=status,error=error,
                confirmed_before=confirmed_before,confirmed_after=confirmed_after,
                newly_confirmed=confirmed_after-confirmed_before,market_fits=0,
                scope="synthetic_only",elapsed_seconds=time.perf_counter()-started)]),
                attempt/"report.parquet")
            print(root.name,status,confirmed_after,flush=True)
    return status


def self_test():
    # Separate interpreter invocations exercise persistent recovery, not merely
    # reconstruction of an object in the same Python process.
    started=time.perf_counter()
    rid=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8]
    root=run_path(rid)
    command=[sys.executable,str(Path(__file__).resolve())]
    subprocess.run(command+["--start",rid,"--limit","2"],check=True)
    before={u:inventory(root/"folds",u) for u in UNITS[:2]}
    orphan=root/"folds"/UNITS[2]
    orphan.mkdir()
    atomic_table(pa.table({"incomplete":[True]}),orphan/"partial.parquet")
    subprocess.run(command+["--resume",rid],check=True)
    require(all(before[u].equals(inventory(root/"folds",u)) for u in before),"Confirmed fold changed")
    require(len(list(root.glob("attempt_*/"+UNITS[2]+"_orphan_*")))==1,"Orphan preservation")
    _,digest=run_identity()
    require(open_run(root/"folds",digest).next_unit is None,"Incomplete recovery")
    require(git_blob(REFERENCE/"checkpoint/manifest.parquet")==REFERENCE_MANIFEST,"Reference identity")
    compare(REFERENCE,root/"folds")
    # Idempotent re-entry: no pending fold and no new training.
    after={u:inventory(root/"folds",u) for u in UNITS}
    subprocess.run(command+["--resume",rid],check=True)
    require(all(after[u].equals(inventory(root/"folds",u)) for u in after),"Idempotence")
    reports=[pq.read_table(p).to_pylist()[0] for p in root.glob("attempt_*/report.parquet")]
    require(sorted(r["newly_confirmed"] for r in reports)==[0,2,4],"Recovery counts")
    atomic_table(pa.Table.from_pylist([dict(status="PASS",market_fits=0,
        planned_market_folds=len(inspect_plan()),synthetic_folds=len(UNITS),
        external_invocations=3,confirmed_first=2,confirmed_resume=4,
        confirmed_idempotent=0,reference_equivalent=True,workers=WORKERS,
        elapsed_seconds=time.perf_counter()-started)]),root/"report.parquet")
    print(root,"PASS",flush=True)


def main():
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--start")
    group.add_argument("--resume")
    group.add_argument("--market",action="store_true")
    parser.add_argument("--limit",type=int)
    args=parser.parse_args()
    require(not args.market,"Market campaign explicitly disabled pending authorization")
    require(args.limit is None or ((args.start or args.resume) and 1<=args.limit<=len(UNITS)),
            "Invalid phase limit")
    if args.start: phase(run_path(args.start),args.limit,create=True)
    elif args.resume: phase(run_path(args.resume),args.limit)
    else: self_test()


if __name__=="__main__":
    main()
