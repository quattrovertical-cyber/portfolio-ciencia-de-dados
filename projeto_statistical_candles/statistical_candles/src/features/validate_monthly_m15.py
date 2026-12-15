"""PRED-05.1: bounded validation of M15 monthly adapter, no targets or training."""
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import sys
import time
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"ingestion"))
sys.path.insert(0, str(HERE.parent/"predictive"))
from compute_distribution import calculate_statistics
from compute_amplitude import calculate_amplitude
from compute_trajectory import calculate_trajectory
from compute_dynamics import calculate_dynamics
from build_window_index import build_window_index
from build_supervised_dataset import META, X
from parquet_run import ParquetRun, atomic_table, require, sha256, progress
from benchmark_history_ingestion import peak_rss
from ingest_history import git_blob

ROOT = HERE.parents[1]
SOURCE = ROOT/"artifacts/predictive/pred05_1_ingestion/20261213T232726Z_f3614e4a/dataset.parquet"
SOURCE_SHA = "eb050afeb2b8577399ee97937f01f44e8ebeed581b70b0de1dd8318d46386e25"
LEGACY = ROOT/"artifacts/analysis/multiscale_features.parquet"
LEGACY_BLOB = "95eb4ec3d7d1bdfeb81f7b06839d56a063713b52"
OLD = ROOT/"artifacts/processed/m1.parquet"
OLD_BLOB = "9fd32720f1780fc8654d37c51212a9ee995277f1"
OUT = ROOT/"artifacts/predictive/pred05_1_features_validation"
BATCH = 5000
INTS = {"positive_moves","negative_moves","zero_moves","alternations",
        "max_positive_run","max_negative_run"}
SCHEMA = pa.schema([("window_id",pa.string()),("scale",pa.string()),
                    ("segment_id",pa.int64()),("window_start",pa.timestamp("ns")),
                    ("window_end",pa.timestamp("ns")),("start_index",pa.int64()),
                    ("end_index",pa.int64()),("observations",pa.int64())]+
                   [(k,pa.int64() if k in INTS else pa.float64()) for k in X])


def frame_features(frame, segments, offset, first_end=0):
    """One bounded frame including up to 14 prior bars, globally numbered."""
    require(len(X)==len(set(X))==50 and len(frame)==len(segments),"Contract")
    times = pd.to_datetime(frame.datetime)
    require(times.is_unique and times.is_monotonic_increasing,"Clock")
    ends = np.arange(max(14,first_end),len(frame),dtype=np.int64)
    ends = ends[segments[ends]==segments[ends-14]]
    values = {k:frame[k].to_numpy(dtype=np.float64) for k in ("open","high","low","close")}
    tables = []
    started = time.perf_counter()
    for a in range(0,len(ends),BATCH):
        i = ends[a:a+BATCH]
        j = i-14
        pos = j[:,None]+np.arange(15)
        o,h,l,c = (values[k][pos] for k in ("open","high","low","close"))
        f = {**calculate_statistics(c,"close"),
             **calculate_statistics(np.diff(c,axis=1),"delta"),
             **calculate_amplitude(o,h,l,c),
             **calculate_trajectory(c),**calculate_dynamics(c)}
        require(set(f)==set(X),"Feature contract changed")
        data = dict(window_id=[f"M15_{n:09d}" for n in j+offset],
                    scale=["M15"]*len(i),segment_id=segments[i],
                    window_start=times.iloc[j].to_numpy(),
                    window_end=times.iloc[i].to_numpy(),
                    start_index=j+offset,end_index=i+offset,observations=np.full(len(i),15))
        data.update(f)
        # Preserve undefined moments as null (NaN in pandas), never impute.
        tables.append(pa.Table.from_pandas(pd.DataFrame(data),schema=SCHEMA,
                      preserve_index=False,safe=True).replace_schema_metadata(None))
        progress("Features M15",min(a+BATCH,len(ends)),len(ends),started)
    return pa.concat_tables(tables) if tables else pa.Table.from_batches([],schema=SCHEMA)


def segment_ids(frame):
    return (pd.to_datetime(frame.datetime).diff()!=pd.Timedelta(minutes=1)).cumsum().to_numpy(dtype=np.int64)


def compare(a,b,cols):
    require(len(a)==len(b),"Row counts differ")
    for k in cols:
        x,y=a[k].to_numpy(),b[k].to_numpy()
        ok=np.array_equal(x,y,equal_nan=True) if x.dtype.kind=="f" and y.dtype.kind=="f" else np.array_equal(x,y)
        require(ok,"Mismatch: "+k)


def fixture(root):
    times=pd.date_range("2019-01-31 23:40",periods=40,freq="min").append(
          pd.date_range("2019-02-01 01:00",periods=20,freq="min"))
    c=100+np.sin(np.arange(len(times)))
    frame=pd.DataFrame(dict(datetime=times,open=c,high=c+1,low=c-1,close=c))
    seg=segment_ids(frame)
    all_rows=frame_features(frame,seg,0)
    cut=20
    a=frame_features(frame.iloc[:cut],seg[:cut],0)
    b=frame_features(frame.iloc[cut-14:].reset_index(drop=True),seg[cut-14:],cut-14,14)
    compare(pa.concat_tables([a,b]).to_pandas(),all_rows.to_pandas(),META+X)
    compare(all_rows.to_pandas(),build_window_index(frame,"M15",15),META)
    run=ParquetRun(root/"fixture",["a","b"],SCHEMA,"feature-fixture-v1")
    run.write_unit("a",a)
    run=ParquetRun(root/"fixture",["a","b"],SCHEMA,"feature-fixture-v1")
    run.write_unit("b",b)
    final=run.consolidate(cleanup=False)
    compare(pq.read_table(final).to_pandas(),all_rows.to_pandas(),META+X)
    run.consolidate(cleanup=True)
    constant=frame.iloc[:15].copy()
    for k in ("open","high","low","close"): constant[k]=100.
    f=frame_features(constant,segment_ids(constant),0).to_pandas()
    require(f[["close_skewness","close_excess_kurtosis","delta_skewness","delta_excess_kurtosis"]].isna().all().all(),"Undefined moments changed")


def main():
    root=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    started=time.perf_counter()
    report=[]
    def record(stage,status,start,rows=0,detail=""):
        try: rss=peak_rss()
        except Exception: rss=None
        report.append(dict(stage=stage,status=status,seconds=time.perf_counter()-start,
                           rows=rows,peak_rss_bytes=rss,detail=detail))
    try:
        require(sha256(SOURCE)==SOURCE_SHA and git_blob(LEGACY)==LEGACY_BLOB
                and git_blob(OLD)==OLD_BLOB,"Input identity mismatch")
        files=[Path(__file__),HERE/"build_window_index.py"]+[HERE/f"compute_{k}.py" for k in ("distribution","amplitude","trajectory","dynamics")]
        files += [HERE.parent/"predictive/build_supervised_dataset.py",HERE.parent/"ingestion/parquet_run.py"]
        atomic_table(pa.Table.from_pylist([dict(file=str(f.name),sha256=sha256(f)) for f in files]),root/"code_identity.parquet")
        tick=time.perf_counter()
        fixture(root)
        record("fixture","PASS",tick)
        tick=time.perf_counter()
        old=pd.read_parquet(OLD).iloc[:10000].reset_index(drop=True)
        computed=frame_features(old,segment_ids(old),0).to_pandas()
        historical=pd.read_parquet(LEGACY,filters=[("scale","=","M15"),("end_index","<",10000)])
        historical=historical.sort_values("end_index").reset_index(drop=True)
        compare(computed,historical,META+X)
        record("legacy_development_exact","PASS",tick,len(computed))
        tick=time.perf_counter()
        pf=pq.ParquetFile(SOURCE)
        require(pf.metadata.num_rows==2800304 and pf.metadata.num_row_groups==96,"Source geometry")
        month=pf.read_row_group(0).to_pandas()
        require(pd.to_datetime(month.datetime).dt.strftime("%Y-%m").eq("2019-01").all(),"Month geometry")
        features=frame_features(month,segment_ids(month),0)
        record("month_calculation","PASS",tick,len(features))
        tick=time.perf_counter()
        f=features.to_pandas()
        audit=[dict(feature=k,nonfinite=int((~np.isfinite(f[k].to_numpy(dtype=float))).sum())) for k in X]
        atomic_table(pa.Table.from_pylist(audit),root/"nonfinite.parquet")
        atomic_table(features,root/"sample.parquet",codec="zstd",level=3,batch=65536)
        record("month_persistence","PASS",tick,len(features),f"bytes={(root/'sample.parquet').stat().st_size}")
        record("round","PASS",started,len(features),"Adapter only; no targets. Nonfinite counts require review before full scale.")
    except BaseException as exc:
        record("round","FAIL",started,detail=repr(exc))
        raise
    finally:
        atomic_table(pa.Table.from_pylist(report),root/"report.parquet")
        print("Relatorio:",root/"report.parquet",flush=True)


if __name__=="__main__":
    main()
