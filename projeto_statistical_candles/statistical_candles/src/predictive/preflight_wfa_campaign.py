"""PRED-05.1: metadata-only campaign preflight; no model fit or target value projection."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import os
import shutil
import time
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
from build_multihorizon_dataset import (DATA, SOURCE, FEATURES, CALENDAR, AUDIT,
    FULL_INPUTS, SCHEMA, HORIZONS, atomic_table, require, sha256, progress)
from read_wfa_fold import TARGETS, TARGET_HASH
from build_wfa_calendar import plan, verify
from audit_wfa_support import SCHEMA as AUDIT_SCHEMA

OUT=DATA/"pred05_1_campaign_preflight"
SERIAL=DATA/"pred05_1_learning_benchmark/20261214T202653Z_98d307ef"
PARALLEL=DATA/"pred05_1_parallel_benchmark/20261214T212259Z_a5f6ee5a"
WORKERS=6
GIB=1024**3
MARGIN=64*1024**2


def read_plan():
    folds=pq.read_table(CALENDAR).to_pylist()
    require(folds==plan() and len(folds)==820,"Calendar identity")
    verify(folds)
    audit=pq.read_table(AUDIT)
    require(audit.schema.equals(AUDIT_SCHEMA,check_metadata=True) and len(audit)==8200,"Audit geometry")
    lookup={(a["mode"],a["k"],a["partition"],a["h"]):a for a in audit.to_pylist()}
    require(len(lookup)==8200,"Unique audit keys")
    rows=[]
    for pos,f in enumerate(folds):
        row=dict(fold_id=f'{f["mode"]}_{f["k"]:04d}',order=pos,**f)
        for part in ("is","oos"):
            cohort=[lookup.pop((f["mode"],f["k"],part,h)) for h in HORIZONS]
            require(all(a["start"]==f[part+"_start"] and a["end"]==f[part+"_end"]
                        and a["partial"]==f["partial"] for a in cohort),"Audit boundaries")
            counts=[a["eligible"] for a in cohort]
            pred=[a["prediction_candidates"] for a in cohort]
            require(len(set(pred))==1 and all(0<=n<=pred[0] for n in counts)
                    and all(a>=b for a,b in zip(counts,counts[1:])),"Nested support")
            require(min(counts)>0,"Empty eligible cohort: "+row["fold_id"])
            row[part+"_origins"]=pred[0]
            for h,n in zip(HORIZONS,counts): row[f"{part}_eligible_{h}"]=n
        # Nested horizon support means union equals shortest-horizon cohort.
        row["train_rows"]=row["is_eligible_5"]
        rows.append(row)
    require(not lookup and len({r["fold_id"] for r in rows})==820,"Plan coverage")
    return rows


def benchmark():
    measurements=pq.read_table(SERIAL/"measurements.parquet").to_pylist()
    serial=sorted((r for r in measurements if r["threads"]==1),key=lambda r:r["n_is"])
    require([r["n_is"] for r in serial]==[30000,60000,90000],"Serial benchmark sizes")
    parallel=pq.read_table(PARALLEL/"measurements.parquet").to_pylist()
    require([r["workers"] for r in parallel]==[1,2,4,6] and all(r["equivalent"] for r in parallel),"Parallel acceptance")
    require(all(r["total_s"]>0 and r["prediction_bytes"]>0 for r in serial),"Benchmark values")
    return serial,parallel[-1]


def estimate(rows,serial,parallel):
    # Piecewise-linear interpolation and endpoint-slope extrapolation.
    # Training fixture sizes are candidate rows, not eligible union sizes;
    # using audited retrospective IS origins preserves the conservative sizing.
    xs=np.array([r["n_is"] for r in serial],dtype=float)
    ys=np.array([r["total_s"] for r in serial],dtype=float)
    require(np.all(np.diff(ys)>0),"Nonmonotone benchmark")
    bytes_per_origin=max(r["prediction_bytes"]/r["n_oos"] for r in serial)
    for row in rows:
        n=row["is_origins"]
        value=float(np.interp(n,xs,ys))
        if n<xs[0]: value=float(ys[0]) # conservative floor, no downward extrapolation
        if n>xs[-1]: value=float(ys[-1]+(n-xs[-1])*(ys[-1]-ys[-2])/(xs[-1]-xs[-2]))
        row["serial_proxy_s"]=value
        row["outside_benchmark_range"]=bool(n<xs[0] or n>xs[-1])
        row["prediction_bytes_proxy"]=int(np.ceil(row["oos_origins"]*bytes_per_origin))
    total=sum(r["serial_proxy_s"] for r in rows)
    pred=sum(r["prediction_bytes_proxy"] for r in rows)
    # Uncompressed value payload, plus allowance for string keys; not a disk upper bound.
    raw=sum(r["oos_origins"] for r in rows)*(330*8+64)
    return dict(serial_wall_proxy_s=total,parallel_wall_proxy_s=total/parallel["speedup"],
        measured_speedup=parallel["speedup"],prediction_bytes_proxy=pred,
        prediction_raw_payload_bytes=raw,minimum_prediction_disk_proxy_bytes=2*pred+MARGIN,
        aggregate_rss_upper_bytes=int(parallel["aggregate_rss_upper_bytes"]),
        outside_benchmark_range=sum(r["outside_benchmark_range"] for r in rows),
        cpu_budget_seconds=86400,cpu_aggregate_measured=False,
        projection="size_interpolation_serial_wall_proxy_not_cpu_or_campaign_measurement")


def main():
    start=time.perf_counter()
    root=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    report=dict(status="FAIL",error="",scope="metadata_only_no_target_values_no_fit",
                folds=0,market_fits=0,campaign_authorized=False)
    try:
        inputs={p:FULL_INPUTS[p] for p in (SOURCE,FEATURES,CALENDAR,AUDIT)}
        inputs[TARGETS]=TARGET_HASH
        records=[]
        for j,(path,want) in enumerate(inputs.items(),1):
            actual=sha256(path)
            require(actual==want,"Input identity: "+str(path))
            records.append(dict(file=str(path.relative_to(DATA)),sha256=actual,bytes=path.stat().st_size))
            progress("Identidades",j,len(inputs),start)
        pf=pq.ParquetFile(TARGETS)
        require(pf.schema_arrow.equals(SCHEMA,check_metadata=True) and pf.metadata.num_rows==2758655,"Target footer")
        # Only footer and file digest; no target data columns decoded.
        rows=read_plan()
        serial,parallel=benchmark()
        for path in (SERIAL/"measurements.parquet",PARALLEL/"measurements.parquet"):
            records.append(dict(file=str(path.relative_to(DATA)),sha256=sha256(path),bytes=path.stat().st_size))
        projection=estimate(rows,serial,parallel)
        free=shutil.disk_usage(root).free
        projection.update(free_disk_bytes=free,
            prediction_disk_proxy_pass=free>=projection["minimum_prediction_disk_proxy_bytes"],
            total_disk_budget_verified=False,workers=WORKERS,blas_threads=1,
            oos_origins=sum(r["oos_origins"] for r in rows),
            train_rows=sum(r["train_rows"] for r in rows))
        atomic_table(pa.Table.from_pylist(records),root/"identity.parquet")
        atomic_table(pa.Table.from_pylist(rows),root/"fold_plan.parquet")
        atomic_table(pa.Table.from_pylist([projection]),root/"projection.parquet")
        progress("Plano e projecao",len(rows),820,start)
        report.update(status="PASS",folds=len(rows))
    except Exception as exc:
        report["error"]=repr(exc)
        raise
    finally:
        report["elapsed_seconds"]=time.perf_counter()-start
        atomic_table(pa.Table.from_pylist([report]),root/"report.parquet")
        print(root,report,flush=True)


if __name__=="__main__":
    main()
