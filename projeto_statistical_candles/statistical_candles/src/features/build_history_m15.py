"""PRED-05.1: complete rolling M15 features, bounded monthly checkpoints."""
import argparse
import hashlib
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from validate_monthly_m15 import (
    HERE, ROOT, SOURCE, SOURCE_SHA, SCHEMA, META, X,
    frame_features, ParquetRun, atomic_table, require, sha256, progress,
    peak_rss, git_blob
)

BASE = ROOT/"artifacts/predictive/pred05_1_features"
SAMPLE = ROOT/"artifacts/predictive/pred05_1_features_validation/20261213T233821Z_71ca9c9c/sample.parquet"
SAMPLE_BLOB = "90c6809693bde88b92f59c87bd1e2f6d2981ecc9"
IDENTITY_FILE = SAMPLE.parent/"code_identity.parquet"
IDENTITY_BLOB = "c80b8cad6c89fa5f77c1e788af8fd54e27da333d"
MONTHS = [f"{y:04d}-{m:02d}" for y in range(2019,2027) for m in range(1,13)]
N = 2800304
MOMENTS = {"close_skewness","close_excess_kurtosis",
           "delta_skewness","delta_excess_kurtosis"}


def inputs():
    require(sha256(SOURCE)==SOURCE_SHA,"M1 identity")
    require(git_blob(SAMPLE)==SAMPLE_BLOB and git_blob(IDENTITY_FILE)==IDENTITY_BLOB,
            "Accepted validation artifacts changed")
    files=[HERE/"validate_monthly_m15.py",HERE/"build_window_index.py"]
    files += [HERE/f"compute_{k}.py" for k in ("distribution","amplitude","trajectory","dynamics")]
    files += [HERE.parent/"predictive/build_supervised_dataset.py",
              HERE.parent/"ingestion/parquet_run.py"]
    accepted=pd.read_parquet(IDENTITY_FILE).set_index("file")["sha256"].to_dict()
    require(set(accepted)=={f.name for f in files},"Validation code inventory")
    for f in files:
        require(sha256(f)==accepted[f.name],"Validated code changed: "+f.name)
    files += [Path(__file__),HERE.parent/"ingestion/benchmark_history_ingestion.py",
              HERE.parent/"ingestion/ingest_history.py"]
    rows=[dict(file=str(f.relative_to(ROOT)),sha256=sha256(f)) for f in files]
    identity=hashlib.sha256("|".join([SOURCE_SHA,SAMPLE_BLOB,IDENTITY_BLOB,
              sys.version,np.__version__,pd.__version__,pa.__version__]+
              [x["sha256"] for x in rows]).encode()).hexdigest()
    return identity,rows


def months():
    """Read each accepted M1 row group once; carry only the retrospective halo."""
    pf=pq.ParquetFile(SOURCE)
    require(pf.metadata.num_rows==N and pf.metadata.num_row_groups==96,"M1 geometry")
    offset=0
    halo=None
    halo_seg=np.empty(0,dtype=np.int64)
    previous=None
    last_segment=0
    for pos,month in enumerate(MONTHS):
        current=pf.read_row_group(pos).to_pandas()
        times=pd.to_datetime(current.datetime)
        require(0<len(current)<=44640 and times.dt.strftime("%Y-%m").eq(month).all()
                and times.is_unique and times.is_monotonic_increasing,"Month clock: "+month)
        require(previous is None or times.iloc[0]>previous,"Cross-month clock")
        breaks=times.diff().ne(pd.Timedelta(minutes=1)).to_numpy(copy=True)
        if previous is not None:
            breaks[0]=(times.iloc[0]-previous)!=pd.Timedelta(minutes=1)
        seg=last_segment+np.cumsum(breaks,dtype=np.int64)
        n_halo=len(halo_seg)
        frame=current if halo is None else pd.concat([halo,current],ignore_index=True)
        segments=np.concatenate([halo_seg,seg])
        yield month,frame,segments,offset-n_halo,n_halo
        offset+=len(current)
        halo=frame.tail(14).reset_index(drop=True)
        halo_seg=segments[-14:].copy()
        previous=times.iloc[-1]
        last_segment=int(seg[-1])
    require(offset==N and last_segment==3156,"Global source geometry")


def audit(table,frame,segments,offset,first_end,month):
    """Verify exact universe and metadata; diagnose undefined moments from support."""
    require(table.schema.equals(SCHEMA,check_metadata=True),"Feature schema")
    f=table.to_pandas()
    ends=np.arange(max(14,first_end),len(frame),dtype=np.int64)
    ends=ends[segments[ends]==segments[ends-14]]
    starts=ends-14
    times=pd.to_datetime(frame.datetime)
    require(np.array_equal(f.end_index.to_numpy(),ends+offset)
            and np.array_equal(f.start_index.to_numpy(),starts+offset)
            and np.array_equal(f.segment_id.to_numpy(),segments[ends])
            and np.array_equal(f.window_start.to_numpy(),times.iloc[starts].to_numpy())
            and np.array_equal(f.window_end.to_numpy(),times.iloc[ends].to_numpy())
            and f.observations.eq(15).all() and f.scale.eq("M15").all()
            and f.window_id.tolist()==[f"M15_{n:09d}" for n in starts+offset],
            "Window coverage or metadata: "+month)
    matrix=f[X].to_numpy(dtype=np.float64)
    bad=~np.isfinite(matrix)
    affected=bad.any(axis=1)
    expected=np.zeros_like(bad)
    close_values=frame.close.to_numpy(dtype=np.float64)
    # Check all supports, including a hypothetical finite value where null is required.
    for a in range(0,len(starts),5000):
        close=close_values[starts[a:a+5000,None]+np.arange(15)]
        for prefix,v in (("close",close),("delta",np.diff(close,axis=1))):
            centered=v-np.mean(v,axis=1)[:,None]
            zero=np.mean(centered**2,axis=1)==0
            for suffix in ("skewness","excess_kurtosis"):
                expected[a:a+len(close),X.index(prefix+"_"+suffix)]=zero
    expected_cells=bad & expected & np.isnan(matrix)
    unexpected=bad & ~expected_cells
    missing_expected=expected & ~bad
    records=[dict(month=month,feature=k,windows=len(f),nonfinite=int(bad[:,j].sum()),
                  expected_null=int(expected_cells[:,j].sum()),
                  unexpected=int(unexpected[:,j].sum()),
                  missing_expected=int(missing_expected[:,j].sum()))
             for j,k in enumerate(X)]
    summary=dict(month=month,windows=len(f),affected_windows=int(affected.sum()),
                 nonfinite=int(bad.sum()),expected_null=int(expected_cells.sum()),
                 unexpected=int(unexpected.sum()),missing_expected=int(missing_expected.sum()))
    return records,summary


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--resume")
    args=parser.parse_args()
    run_id=args.resume or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8]
    require(run_id and all(c.isalnum() or c in "-_" for c in run_id),"Invalid run ID")
    root=BASE/run_id
    if args.resume: require(root.is_dir(),"Unknown run")
    else: root.mkdir(parents=True,exist_ok=False)
    attempt=root/("attempt-"+uuid4().hex)
    attempt.mkdir()
    print("Rodada:",run_id,flush=True)
    started=time.perf_counter()
    report=dict(run_id=run_id,status="FAIL",rows=0,sha256=None,detail="")
    try:
        identity,code=inputs()
        atomic_table(pa.Table.from_pylist(code),attempt/"code_identity.parquet")
        atomic_table(pa.table(dict(identity=[identity],source_sha256=[SOURCE_SHA],
                                  python=[sys.version],numpy=[np.__version__],
                                  pandas=[pd.__version__],pyarrow=[pa.__version__])),
                     attempt/"environment.parquet")
        run=ParquetRun(root,MONTHS,SCHEMA,identity,batch=65536,codec="zstd",level=3)
        confirmed={r["unit"]:r for r in run.records if r["unit"]!="__final__"}
        all_audit=[]
        summaries=[]
        timings=[]
        final_reader=pq.ParquetFile(run.final) if run.complete else None
        if final_reader is not None:
            require(final_reader.metadata.num_row_groups==96,"Final row groups")
        for pos,(month,frame,segments,offset,first_end) in enumerate(months()):
            tick=time.perf_counter()
            mode="computed"
            if final_reader is not None:
                table=final_reader.read_row_group(pos)
                mode="verified_final"
            elif month in confirmed:
                table=pq.read_table(run.fragment(month))
                mode="verified_checkpoint"
            elif pos==0:
                table=pq.read_table(SAMPLE)
                mode="reused_sample"
            else:
                table=frame_features(frame,segments,offset,first_end)
            calc=time.perf_counter()-tick
            tick=time.perf_counter()
            records,summary=audit(table,frame,segments,offset,first_end,month)
            all_audit.extend(records)
            summaries.append(summary)
            # Preserve diagnostic evidence even if the current month fails.
            atomic_table(pa.Table.from_pylist(all_audit),attempt/"nonfinite.parquet")
            atomic_table(pa.Table.from_pylist(summaries),attempt/"monthly_audit.parquet")
            require(summary["unexpected"]==0 and summary["missing_expected"]==0,
                    "Unexpected nonfinite feature or missing expected null: "+month)
            if month in confirmed:
                require(len(table)==confirmed[month]["rows"],"Confirmed month count")
            validation=time.perf_counter()-tick
            tick=time.perf_counter()
            if final_reader is None and month not in confirmed:
                run.write_unit(month,table)
            timings.append(dict(month=month,mode=mode,rows=len(table),calculation_or_read_seconds=calc,
                                validation_seconds=validation,persistence_seconds=time.perf_counter()-tick,
                                peak_rss_bytes=peak_rss()))
            atomic_table(pa.Table.from_pylist(timings),attempt/"monthly_timings.parquet")
            progress("M15 confirmado "+month,pos+1,96,started)
        total=sum(x["windows"] for x in summaries)
        require(len(summaries)==96 and total>0,"Incomplete monthly audit")
        final=run.consolidate(cleanup=False)
        require(pq.ParquetFile(final).metadata.num_rows==total,"Final row count")
        require(sha256(SOURCE)==SOURCE_SHA,"M1 changed during execution")
        require(inputs()[0]==identity,"Code/environment changed during execution")
        report.update(rows=total,sha256=sha256(final),bytes=final.stat().st_size,
                      affected_windows=sum(x["affected_windows"] for x in summaries),
                      nonfinite=sum(x["nonfinite"] for x in summaries),
                      expected_null=sum(x["expected_null"] for x in summaries),
                      unexpected=0)
        run.consolidate(cleanup=True)
        report["status"]="PASS"
    except BaseException as exc:
        report["detail"]=repr(exc)
        raise
    finally:
        report["seconds"]=time.perf_counter()-started
        try: report["peak_rss_bytes"]=peak_rss()
        except Exception as exc:
            report["peak_rss_bytes"]=None
            report["detail"]+=f"; RSS unavailable: {exc!r}"
        atomic_table(pa.Table.from_pylist([report]),attempt/"report.parquet")
        print("Relatorio:",attempt/"report.parquet",flush=True)


if __name__=="__main__":
    main()
