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


# Integrated campaign: same synthetic trajectory, two OOS intervals and two
# IS geometries. Separate fixture copies prevent cross-worker target sealing.
INTEGRATED_UNITS=("rolling_0","anchored_cyclic_0","rolling_1","anchored_cyclic_1")
INTEGRATED_FILES=("features","targets","plan","predictions","receipt","metrics",
                  "support","parameters","loss_history","primary","coherence","resources")
INTEGRATED_OUTPUTS=("predictions","metrics","support","parameters","loss_history",
                    "primary","coherence","resources")


def integrated_worker(args):
    from integrate_wfa_fold import make_fixture, execute_planned_fold
    from read_wfa_fold import FoldReader
    from probabilistic_baselines import HORIZONS
    from threadpoolctl import threadpool_limits
    from contextlib import redirect_stdout
    import numpy as np
    import pandas as pd
    stage,unit=args
    directory=Path(stage)/unit
    directory.mkdir()
    mode,k=unit.rsplit("_",1)
    k=int(k)
    with open(os.devnull,"w",encoding="utf-8") as sink,redirect_stdout(sink),threadpool_limits(limits=1):
        # Same seed and trajectory across every unit; different IS lengths.
        fp,tp,_,t,seg,ids=make_fixture(directory,1)
        split=750+350*k
        end=1100 if k==0 else len(t)
        a=t[0 if mode=="anchored_cyclic" else split-600]
        b=t[split]
        z=t[end] if end<len(t) else t[-1]+np.timedelta64(1,"m")
        fold=dict(is_start=a,is_end=b,oos_start=b,oos_end=z)
        expected=dict(fold)
        for part in ("is","oos"):
            a,b=fold[part+"_start"],fold[part+"_end"]
            origins=[int(i) for i in ids if t[i-14]>=a and
                t[i]+np.timedelta64(1,"m")<b and i not in (100,850)]
            expected[part+"_origins"]=len(origins)
            for h in HORIZONS:
                expected[f"{part}_eligible_{h}"]=sum(i+h<len(t) and seg[i+h]==seg[i]
                    and t[i+h]+np.timedelta64(1,"m")<=b for i in origins)
        atomic_table(pa.Table.from_pylist([{key:(pd.Timestamp(v) if isinstance(v,np.datetime64) else v)
            for key,v in expected.items()}]),directory/"plan.parquet")
        result=execute_planned_fold(FoldReader(fp,tp,fold,synthetic=True),
                                    expected,directory,time.perf_counter(),diagnostics=True)
        require(result["metric_rows"]==7320,"Base metric geometry")
        require(pq.ParquetFile(directory/"primary.parquet").metadata.num_rows==540,"Primary geometry")
        require(pq.ParquetFile(directory/"coherence.parquet").metadata.num_rows==750,"Coherence geometry")
        atomic_table(pa.Table.from_pylist([result]),directory/"resources.parquet")
    return unit


def integrated_inventory(root,unit):
    from orchestrate_wfa_folds import SCHEMA
    return pa.Table.from_pylist([dict(fold=unit,file=name,
        sha256=sha256(root/unit/(name+".parquet")),
        rows=pq.ParquetFile(root/unit/(name+".parquet")).metadata.num_rows,
        bytes=(root/unit/(name+".parquet")).stat().st_size)
        for name in INTEGRATED_FILES],schema=SCHEMA)


def integrated_open(root,digest):
    from orchestrate_wfa_folds import SCHEMA
    from parquet_run import ParquetRun
    run=ParquetRun(root/"checkpoint",INTEGRATED_UNITS,SCHEMA,digest)
    require(not run.complete,"Keep inventory fragments")
    for record in run.records:
        u=record["unit"]
        require(pq.read_table(run.fragment(u)).equals(integrated_inventory(root,u),
            check_metadata=True),"Confirmed integrated artifact changed: "+u)
    return run


def integrated_report(root,digest):
    from parquet_run import ParquetRun
    from wfa_diagnostics import aggregate, paired
    from probabilistic_baselines import HORIZONS
    from read_wfa_fold import FoldReader
    import numpy as np
    final=root/"consolidated";final.mkdir(exist_ok=True)
    manifest=[]
    for name in INTEGRATED_OUTPUTS:
        first=pq.read_table(root/INTEGRATED_UNITS[0]/(name+".parquet"))
        schema=first.append_column("fold_id",pa.array([INTEGRATED_UNITS[0]]*len(first))).schema
        run=ParquetRun(final/name,INTEGRATED_UNITS,schema,digest+"|"+name)
        while run.next_unit is not None:
            u=run.next_unit
            table=pq.read_table(root/u/(name+".parquet"))
            run.write_unit(u,table.append_column("fold_id",pa.array([u]*len(table))))
        path=run.consolidate(cleanup=True)
        manifest.append(dict(file=name,sha256=sha256(path),rows=pq.ParquetFile(path).metadata.num_rows))
    rows=[];pairs=[];seen=set()
    for mode in ("rolling","anchored_cyclic"):
        cohort=[]
        for k in (0,1):
            u=f"{mode}_{k}"
            cohort.extend(pq.read_table(root/u/"primary.parquet").to_pylist())
            pp=pq.read_table(root/u/"predictions.parquet",columns=["end_index"])
            for i in pp["end_index"].to_pylist():
                require((mode,i) not in seen,"Duplicate OOS origin within modality")
                seen.add((mode,i))
        rows.extend(dict(mode=mode,**r) for r in aggregate(cohort))
    for k in (0,1):
        data=[]
        for mode in ("rolling","anchored_cyclic"):
            d=root/f"{mode}_{k}"
            plan=pq.read_table(d/"plan.parquet").to_pylist()[0]
            rec=pq.read_table(d/"receipt.parquet").to_pylist()[0]
            data.append((FoldReader(d/"features.parquet",d/"targets.parquet",plan,synthetic=True),
                         (d/"predictions.parquet",rec["sha256"])))
        for h in HORIZONS:
            p,y=data[0][0].evaluate(data[0][1],h)
            q,z=data[1][0].evaluate(data[1][1],h)
            rr=paired(p,y,q,z,h)
            require(all(r["n"]==len(y)==len(z) for r in rr),"Common OOS support")
            pairs.extend(dict(k=k,**r) for r in rr)
    require(len(rows)==1080 and len(pairs)==180,"Campaign report geometry")
    require(any(abs(r["delta_sum"])>0 for r in pairs),"Distinct model predictions expected")
    # Aggregate paired sums without weighting individual fold means equally.
    totals={}
    for r in pairs:
        key=(r["horizon"],r["task"],r["model"])
        v=totals.setdefault(key,[0,0,0,0.,0.,0.])
        for i,f in enumerate(("n_left","n_right","n","left_sum","right_sum","delta_sum")):
            v[i]+=r[f]
    pair_agg=[dict(horizon=h,task=t,model=m,n_left=v[0],n_right=v[1],n=v[2],
        left_sum=v[3],right_sum=v[4],delta_sum=v[5],mean_delta=v[5]/v[2] if v[2] else None)
        for (h,t,m),v in sorted(totals.items())]
    for name,records in (("aggregate",rows),("paired",pairs),("paired_aggregate",pair_agg)):
        path=final/(name+".parquet")
        table=pa.Table.from_pylist(records)
        if path.exists(): require(pq.read_table(path).equals(table),"Final report changed")
        else: atomic_table(table,path)
        manifest.append(dict(file=name,sha256=sha256(path),rows=len(table)))
    path=final/"manifest.parquet"
    table=pa.Table.from_pylist(manifest)
    if path.exists(): require(pq.read_table(path).equals(table),"Manifest changed")
    else: atomic_table(table,path)


def integrated_phase(root,create=False,limit=None):
    if create: root.mkdir(parents=True,exist_ok=False)
    else: require(root.is_dir(),"Unknown integrated run")
    with coordinator_lock(root):
        started=time.perf_counter()
        attempt=root/("attempt_"+uuid4().hex);attempt.mkdir()
        status="FAIL";error="";before=after=0
        try:
            inspect_plan()
            ids,_=run_identity()
            diag=Path(__file__).resolve().parent/"wfa_diagnostics.py"
            ids=pa.concat_tables([ids,pa.Table.from_pylist([dict(file=diag.name,sha256=sha256(diag))])])
            digest=hashlib.sha256((repr(ids.to_pylist())+"|integrated_v1").encode()).hexdigest()
            plan=pa.Table.from_pylist([dict(fold=u,order=i,identity=digest,workers=WORKERS,blas_threads=1)
                for i,u in enumerate(INTEGRATED_UNITS)])
            for name,table in (("identity",ids),("plan",plan)):
                path=root/(name+".parquet")
                if create: atomic_table(table,path)
                else: require(pq.read_table(path).equals(table),"Run identity changed")
            data=root/"folds";data.mkdir(exist_ok=True)
            run=integrated_open(data,digest)
            before=after=len(run.records)
            pending=list(INTEGRATED_UNITS[before:])
            if limit is not None: pending=pending[:limit]
            stage=attempt/"staging";stage.mkdir()
            if pending:
                with ProcessPoolExecutor(max_workers=WORKERS,mp_context=get_context("spawn")) as pool:
                    futures={u:pool.submit(integrated_worker,(str(stage),u)) for u in pending}
                    for u in pending:
                        require(futures[u].result()==u,"Worker identity")
                        record=integrated_inventory(stage,u)
                        target=data/u
                        if target.exists(): target.rename(attempt/(u+"_orphan_"+uuid4().hex[:8]))
                        (stage/u).rename(target)
                        require(record.equals(integrated_inventory(data,u)),"Promotion identity")
                        run.write_unit(u,record);after=len(run.records)
                        progress("Folds integrados confirmados",after,len(INTEGRATED_UNITS),started)
            require(len(integrated_open(data,digest).records)==after,"Checkpoint count")
            if after==len(INTEGRATED_UNITS):
                integrated_report(data,digest)
                status="PASS"
            else: status="PARTIAL"
        except Exception as exc:
            error=repr(exc);raise
        finally:
            atomic_table(pa.Table.from_pylist([dict(status=status,error=error,
                confirmed_before=before,confirmed_after=after,newly_confirmed=after-before,
                market_fits=0,elapsed_seconds=time.perf_counter()-started)]),attempt/"report.parquet")
            print(root,status,after,flush=True)


def integrated_test():
    started=time.perf_counter()
    rid=datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8]
    root=DATA/"pred05_1_integrated_campaign"/rid
    cmd=[sys.executable,str(Path(__file__).resolve())]
    subprocess.run(cmd+["--integrated-start",rid],check=True)
    before={u:integrated_inventory(root/"folds",u) for u in INTEGRATED_UNITS[:2]}
    subprocess.run(cmd+["--integrated-resume",rid],check=True)
    require(all(before[u].equals(integrated_inventory(root/"folds",u)) for u in before),"Prefix changed")
    after={u:integrated_inventory(root/"folds",u) for u in INTEGRATED_UNITS}
    manifest=root/"folds/consolidated/manifest.parquet"
    digest=sha256(manifest)
    subprocess.run(cmd+["--integrated-resume",rid],check=True)
    require(all(after[u].equals(integrated_inventory(root/"folds",u)) for u in after)
        and sha256(manifest)==digest,"Reentry changed output")
    reports=[pq.read_table(p).to_pylist()[0] for p in root.glob("attempt_*/report.parquet")]
    require(sorted(r["newly_confirmed"] for r in reports)==[0,2,2],"Recovery counts")
    atomic_table(pa.Table.from_pylist([dict(status="PASS",market_fits=0,synthetic_folds=4,
        primary_rows=2160,coherence_rows=3000,paired_rows=180,aggregate_rows=1080,
        paired_aggregate_rows=90,external_invocations=3,confirmed_first=2,confirmed_resume=2,
        confirmed_idempotent=0,elapsed_seconds=time.perf_counter()-started)]),root/"report.parquet")
    print(root,"PASS",flush=True)


def resource_fixture(root,n,started):
    """Full causal fold on artificial bars at a representative IS size."""
    import numpy as np
    import pandas as pd
    from integrate_wfa_fold import execute_planned_fold,SEED
    from build_multihorizon_dataset import X,META,frame_targets
    from read_wfa_fold import FoldReader
    from probabilistic_baselines import HORIZONS
    from benchmark_fan_learning import peak_rss
    from threadpoolctl import threadpool_limits
    cpu=time.process_time()
    wall=time.perf_counter()
    rng=np.random.default_rng(SEED)
    total=n+7000+16
    t=np.datetime64("2020-01-01","ns")+np.arange(total)*np.timedelta64(1,"m")
    c=10000+np.cumsum(rng.choice([-1.,0.,1.],total))
    c[n+300:n+340]=c[n+299]
    frame=pd.DataFrame(dict(datetime=t,open=c,high=c+1,low=c-1,close=c))
    ids=np.arange(14,total,dtype=np.int64)
    f=pd.DataFrame(rng.normal(size=(len(ids),50)),columns=X)
    meta=pd.DataFrame(dict(window_id=[f"M15_{i-14:09d}" for i in ids],
        scale="M15",segment_id=np.ones(len(ids),dtype=np.int64),window_start=t[ids-14],
        window_end=t[ids],start_index=ids-14,end_index=ids,observations=15))
    f=pd.concat([meta,f],axis=1)[META+X]
    fp=root/"features.parquet";tp=root/"targets.parquet"
    atomic_table(pa.Table.from_pandas(f,preserve_index=False),fp)
    atomic_table(frame_targets(frame,f,0,0,total),tp)
    split=n+15
    fold=dict(is_start=t[0],is_end=t[split],oos_start=t[split],
              oos_end=t[-1]+np.timedelta64(1,"m"))
    expected=dict(fold)
    boundaries=(n//2,n+3500)
    exposure={}
    for part,lo,hi in (("IS",0,split),("OOS",split,total)):
        candidate=ids[(ids-14>=lo)&(ids+1<hi)]
        expected[part.lower()+"_origins"]=len(candidate)
        for h in HORIZONS:
            eligible=candidate[candidate+h<hi]
            expected[f"{part.lower()}_eligible_{h}"]=len(eligible)
            counts=dict(prior=0,development=0,legacy_remaining=0,cross=0)
            for i in eligible:
                a,b=boundaries
                name=("prior" if i+h<a else "development" if i-14>=a and i+h<b
                      else "legacy_remaining" if i-14>=b else "cross")
                counts[name]+=1
            exposure[(part,h)]=counts
    with threadpool_limits(limits=1):
        result=execute_planned_fold(FoldReader(fp,tp,fold,synthetic=True),expected,root,started,
            diagnostics=True,exposure_plan=exposure,exposure_boundaries=boundaries)
    require(pq.ParquetFile(root/"exposure.parquet").metadata.num_rows==2160,"Exposure metric geometry")
    require(result["metric_rows"]==7320,"Metric geometry")
    records=[]
    for path in sorted(root.glob("*.parquet")):
        records.append(dict(file=path.stem,bytes=path.stat().st_size,
            rows=pq.ParquetFile(path).metadata.num_rows,sha256=sha256(path)))
    atomic_table(pa.Table.from_pylist(records),root/"inventory.parquet")
    return dict(n_is=expected["is_origins"],n_oos=expected["oos_origins"],
        cpu_s=time.process_time()-cpu,wall_s=time.perf_counter()-wall,
        peak_rss_bytes=peak_rss(),output_bytes=sum(x["bytes"] for x in records
            if x["file"] not in ("features","targets")),
        prediction_bytes=next(x["bytes"] for x in records if x["file"]=="predictions"))


def readiness_main():
    from preflight_wfa_campaign import EXPOSURES
    import numpy as np
    started=time.perf_counter()
    root=DATA/"pred05_1_readiness"/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    status="FAIL";error="";records=[]
    binding=DATA/"pred05_1_production_binding/20261215T002951Z_c48f4693"
    try:
        rows=inspect_plan()
        require(git_blob(binding/"fold_plan.parquet")==PLAN_BLOB,"Bound plan identity")
        require(git_blob(binding/"support_plan.parquet")=="02f46b7ad8e9b56821e480032635ead6a7dde513","Support identity")
        support=pq.read_table(binding/"support_plan.parquet").to_pylist()
        lookup={(r["fold_id"],r["partition"],r["h"]):r for r in support}
        require(len(lookup)==len(support)==8200,"Support geometry")
        from probabilistic_baselines import HORIZONS
        for f in rows:
            for part in ("is","oos"):
                for h in HORIZONS:
                    r=lookup.pop((f["fold_id"],part,h))
                    require(r["eligible"]==f[f"{part}_eligible_{h}"] and
                        r["prediction_candidates"]==f[part+"_origins"] and
                        sum(r["exposure_"+s] for s in EXPOSURES)==r["eligible"],"Bound support")
        require(not lookup,"Unconsumed support")
        sizes=sorted(set(int(x["is_origins"]) for x in rows))
        # Two full-epoch fixtures bracket the accepted actual IS sizes.
        candidates=(sizes[0],sizes[-1])
        require(candidates[0]>240 and candidates[1]>candidates[0],"Fixture sizes")
        require(shutil.disk_usage(root).free>=2*1024**3,"Resource fixture disk")
        for n in candidates:
            d=root/f"size_{n}";d.mkdir()
            records.append(resource_fixture(d,n,started))
            atomic_table(pa.Table.from_pylist(records),root/"measurements.parquet")
            progress("Amostras de recursos",len(records),2,started)
        a,b=records
        # Endpoint rate envelope; not a measured full campaign or upper bound.
        # Includes synthetic generation, fit, evaluation, and per-fold persistence;
        # excludes full coordinator/consolidation CPU and real dataset scan cost.
        rate=max(x["cpu_s"]/x["n_is"] for x in records)
        cpu_proxy=sum(f["is_origins"]*rate for f in rows)
        per_origin=max(x["prediction_bytes"]/x["n_oos"] for x in records)
        pred=sum(f["oos_origins"]*per_origin for f in rows)
        fixed=max(x["output_bytes"]-x["prediction_bytes"] for x in records)
        # Fold copies plus consolidated output, checkpoint allowance and margin.
        disk=int(2*(pred+820*fixed)+820*1024**2+64*1024**2)
        rss=max(x["peak_rss_bytes"] for x in records)
        free=shutil.disk_usage(root).free
        atomic_table(pa.Table.from_pylist([dict(cpu_proxy_s=cpu_proxy,cpu_limit_s=86400,
            cpu_proxy_pass=cpu_proxy<=86400,peak_rss_bytes=rss,rss_limit_bytes=4*1024**3,
            rss_observed_pass=rss<=4*1024**3,disk_proxy_bytes=disk,free_disk_bytes=free,
            disk_proxy_pass=free>=disk,market_fits=0,campaign_authorized=False,
            scope="synthetic_proxy_not_actual_campaign",
            coordinator_cpu_included=False,real_scan_cpu_included=False,
            consolidation_cpu_included=False)]),root/"projection.parquet")
        status="PASS"
    except Exception as exc:
        error=repr(exc);raise
    finally:
        ids,_=run_identity()
        src=Path(__file__).resolve().parent
        extra=pa.Table.from_pylist([dict(file=f,sha256=sha256(src/f)) for f in
            ("wfa_diagnostics.py","preflight_wfa_campaign.py")]+[
            dict(file="bound_support",sha256=sha256(binding/"support_plan.parquet"))])
        atomic_table(pa.concat_tables([ids,extra]),root/"identity.parquet")
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,fixtures=len(records),
            market_fits=0,campaign_authorized=False,elapsed_seconds=time.perf_counter()-started)]),root/"report.parquet")
        print(root,status,flush=True)


def main():
    parser=argparse.ArgumentParser()
    group=parser.add_mutually_exclusive_group()
    group.add_argument("--start")
    group.add_argument("--resume")
    group.add_argument("--market",action="store_true")
    group.add_argument("--integrated",action="store_true")
    group.add_argument("--readiness",action="store_true")
    group.add_argument("--integrated-start")
    group.add_argument("--integrated-resume")
    parser.add_argument("--limit",type=int)
    args=parser.parse_args()
    require(not args.market,"Market campaign explicitly disabled pending authorization")
    require(args.limit is None or ((args.start or args.resume) and 1<=args.limit<=len(UNITS)),
            "Invalid phase limit")
    if args.readiness: readiness_main()
    elif args.integrated: integrated_test()
    elif args.integrated_start or args.integrated_resume:
        rid=args.integrated_start or args.integrated_resume
        require(rid and all(c.isalnum() or c in "-_" for c in rid),"Invalid run ID")
        integrated_phase(DATA/"pred05_1_integrated_campaign"/rid,
            create=bool(args.integrated_start),limit=2 if args.integrated_start else None)
    elif args.start: phase(run_path(args.start),args.limit,create=True)
    elif args.resume: phase(run_path(args.resume),args.limit)
    else: self_test()


if __name__=="__main__":
    main()
