"""PRED-05.1: audit real WFA support and finite-X masks, without target values."""
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import argparse
import hashlib
import sys
import time

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from build_wfa_calendar import plan, verify
from build_supervised_dataset import X, META

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT/"src/ingestion"))
from parquet_run import ParquetRun, atomic_table, require, sha256, progress

DATA = ROOT/"artifacts/predictive"
M1 = DATA/"pred05_1_ingestion/20261213T232726Z_f3614e4a/dataset.parquet"
FEATURES = DATA/"pred05_1_features/20261213T234806Z_d237edf8/dataset.parquet"
CALENDAR = DATA/"pred05_1_calendar/20261214T114059Z_9a35cbf4/folds.parquet"
EXPECTED = {
    M1: "eb050afeb2b8577399ee97937f01f44e8ebeed581b70b0de1dd8318d46386e25",
    FEATURES: "ce5784fbfa10e9c3a281fc5daf1d3a75a4f915402bf2fd9a8b5151339a6d60f2",
    CALENDAR: "977439243ecebb00196c0ab3935e59c4c42642bbfc4e8e9581bb293a6b9e0f88",
}
N, NF = 2800304, 2758655
H = (5,15,30,60,240)
MINUTE = 60_000_000_000
MONTHS = [f"{y:04d}-{m:02d}" for y in range(2019,2027) for m in range(1,13)]
SCHEMA = pa.schema([
    ("mode",pa.string()),("k",pa.int64()),("partition",pa.string()),
    ("h",pa.int64()),("partial",pa.bool_()),("start",pa.timestamp("ns")),
    ("end",pa.timestamp("ns")),("bars",pa.int64()),("candidates",pa.int64()),
    ("no_m15",pa.int64()),("x_nonfinite",pa.int64()),
    ("entry_cross",pa.int64()),("prediction_at_end",pa.int64()),
    ("future_missing",pa.int64()),("future_gap",pa.int64()),
    ("future_cross",pa.int64()),("excluded_union",pa.int64()),
    ("prediction_candidates",pa.int64()),("support_before_x",pa.int64()),
    ("eligible",pa.int64()),("x_only_excluded",pa.int64()),
    ("exposure_prior",pa.int64()),("exposure_development",pa.int64()),
    ("exposure_legacy_remaining",pa.int64()),("exposure_cross",pa.int64()),
    ("reason_patterns",pa.list_(pa.field("element",pa.int64()),64))
])

# Explicit child field name and fixed-size list, identical to fold persistence.
# Never infer the summary schema from Python lists: Parquet may normalize
# an inferred child name ("item") to "element" on readback.
SUMMARY_SCHEMA = pa.schema([
    ("mode",pa.string()),("partition",pa.string()),("h",pa.int64()),
    ("folds",pa.int64()),("empty_folds",pa.int64())
]+list(SCHEMA)[7:])


def summary_table(rows):
    return pa.Table.from_pylist(rows,schema=SUMMARY_SCHEMA)


def validate_summary_roundtrip(directory):
    # Exercise the exact production writer and schema before reading market data.
    from tempfile import TemporaryDirectory
    rec=dict(mode="rolling",partition="is",h=5,folds=1,empty_folds=0)
    rec.update({name:1 for name in SCHEMA.names[7:] if name!="reason_patterns"})
    rec["reason_patterns"]=[1]+[0]*63
    expected=summary_table([rec])
    with TemporaryDirectory(dir=directory) as temp:
        path=Path(temp)/"summary.parquet"
        atomic_table(expected,path)
        require(expected.equals(pq.read_table(path),check_metadata=True),
                "Summary persistence fixture")
    print("Fixture de persistencia do resumo: PASS",flush=True)



def nanos(t):
    return int(np.datetime64(t,"ns").astype(np.int64))


def timestamp_array(table,name):
    return table[name].combine_chunks().to_numpy(zero_copy_only=False).astype("datetime64[ns]").astype(np.int64)


def load_geometry(started):
    """Keep only 1-D chronology, segment and eligibility vectors in memory."""
    pf=pq.ParquetFile(M1)
    require(pf.metadata.num_rows==N and pf.metadata.num_row_groups==96,"M1 geometry")
    times=np.empty(N,dtype=np.int64)
    pos=0
    for g,month in enumerate(MONTHS):
        t=timestamp_array(pf.read_row_group(g,columns=["datetime"]),"datetime")
        require(len(t)>0 and np.all(t.astype("datetime64[ns]").astype("datetime64[M]")==np.datetime64(month,"M")),"M1 month "+month)
        times[pos:pos+len(t)]=t
        pos+=len(t)
        progress("Relogio M1 "+month,g+1,96,started)
    require(pos==N and times[0]==nanos(datetime(2019,1,2,1))
            and times[-1]==nanos(datetime(2026,12,11,23,57)),"M1 bounds")
    delta=np.diff(times)
    require(np.all(delta>0),"M1 order")
    segments=np.empty(N,dtype=np.int32)
    segments[0]=1
    segments[1:]=1+np.cumsum(delta!=MINUTE,dtype=np.int32)
    require(segments[-1]==3156,"M1 segments")
    del delta
    expected=np.arange(14,N,dtype=np.int64)
    expected=expected[segments[expected]==segments[expected-14]]
    require(len(expected)==NF,"M15 universe")
    finite=np.empty(NF,dtype=bool)
    fp=pq.ParquetFile(FEATURES)
    require(fp.metadata.num_rows==NF and fp.metadata.num_row_groups==96
            and fp.schema_arrow.names==META+X,"Feature geometry")
    pos=0
    for g,month in enumerate(MONTHS):
        t=fp.read_row_group(g)
        i=t["end_index"].combine_chunks().to_numpy()
        s=t["start_index"].combine_chunks().to_numpy()
        require(np.array_equal(i,expected[pos:pos+len(i)]) and np.array_equal(s,i-14)
                and np.array_equal(t["segment_id"].combine_chunks().to_numpy(),segments[i])
                and np.array_equal(timestamp_array(t,"window_start"),times[s])
                and np.array_equal(timestamp_array(t,"window_end"),times[i])
                and np.all(t["observations"].combine_chunks().to_numpy()==15)
                and all(v=="M15" for v in t["scale"].to_pylist()),"M15 metadata "+month)
        require(np.all(times[i].astype("datetime64[ns]").astype("datetime64[M]")==np.datetime64(month,"M")),"M15 month")
        require(t["window_id"].to_pylist()==[f"M15_{j:09d}" for j in s],"M15 IDs")
        ok=np.ones(len(i),dtype=bool)
        for col in X:
            ok &= np.isfinite(t[col].combine_chunks().to_numpy(zero_copy_only=False))
        finite[pos:pos+len(i)]=ok
        pos+=len(i)
        progress("Elegibilidade X "+month,g+1,96,started)
    require(pos==NF and np.count_nonzero(~finite)==190,"Finite-X identity")
    return times,segments,expected,finite


def counts(times,segments,ends,finite,a,b,h):
    """Candidates by origin opening time in [a,b), including boundary losses.
    Prediction candidates require retrospective support only. Scoring needs future support.
    """
    n=len(times)
    # Opening-time candidates. Last bar closing at b is separately excluded.
    lo,hi=np.searchsorted(times,[a,b])
    l,r=np.searchsorted(ends,[lo,hi])
    i=ends[l:r]
    ex=finite[l:r]
    entry=times[i-14]<a
    at_end=times[i]+MINUTE>=b
    miss=i+h>=n
    target=np.minimum(i+h,n-1)
    gap=(~miss)&(segments[target]!=segments[i])
    cross=(~miss)&(times[target]+MINUTE>b)
    support=~(entry|at_end|miss|gap|cross)
    eligible=ex&support
    pred=ex&~(entry|at_end)
    before=2700304
    after=2710304
    prior=(target<before)&eligible
    dev=(i-14>=before)&(target<after)&eligible
    legacy=(i-14>=after)&eligible
    xc=eligible&~(prior|dev|legacy)
    patterns=(~ex).astype(np.uint8) | (entry.astype(np.uint8)<<1) | (at_end.astype(np.uint8)<<2) | (miss.astype(np.uint8)<<3) | (gap.astype(np.uint8)<<4) | (cross.astype(np.uint8)<<5)
    pattern_counts=np.bincount(patterns,minlength=64).tolist()
    result=dict(bars=int(hi-lo),candidates=len(i),no_m15=int(hi-lo-len(i)),
                x_nonfinite=int(np.count_nonzero(~ex)),entry_cross=int(entry.sum()),
                prediction_at_end=int(at_end.sum()),future_missing=int(miss.sum()),
                future_gap=int(gap.sum()),future_cross=int(cross.sum()),
                excluded_union=int((~eligible).sum()),prediction_candidates=int(pred.sum()),
                support_before_x=int(support.sum()),eligible=int(eligible.sum()),
                x_only_excluded=int((support&~ex).sum()),exposure_prior=int(prior.sum()),
                exposure_development=int(dev.sum()),exposure_legacy_remaining=int(legacy.sum()),
                exposure_cross=int(xc.sum()),reason_patterns=pattern_counts)
    require(sum(pattern_counts)==len(i) and pattern_counts[0]==result["eligible"]
            and result["eligible"]+result["excluded_union"]==len(i)
            and result["eligible"]+result["x_only_excluded"]==result["support_before_x"]
            and result["eligible"]<=result["prediction_candidates"]
            and sum(result[k] for k in ("exposure_prior","exposure_development",
                                        "exposure_legacy_remaining","exposure_cross"))==result["eligible"],
            "Mask reconciliation")
    require(np.all(times[i[eligible]-14]>=a)
            and np.all(times[i[eligible]+h]+MINUTE<=b)
            and np.all(segments[i[eligible]+h]==segments[i[eligible]]),"Causal support")
    return result


def fixture():
    # Exact boundary, one gap, undefined X and end-of-series; no prices.
    t=np.arange(100,dtype=np.int64)*MINUTE
    t[50:]+=10*MINUTE
    seg=np.repeat([1,2],50)
    e=np.r_[np.arange(14,50),np.arange(64,100)]
    x=np.ones(len(e),dtype=bool)
    x[0]=False
    for a,b in ((0,50*MINUTE),(60*MINUTE,110*MINUTE),(20*MINUTE,90*MINUTE)):
        for h in (5,15,30,60,240):
            got=counts(t,seg,e,x,a,b,h)
            scalar=0
            for j,i in enumerate(e):
                scalar+=int(a<=t[i]<b and x[j] and t[i-14]>=a and t[i]+MINUTE<b
                            and i+h<len(t) and seg[i+h]==seg[i] and t[i+h]+MINUTE<=b)
            require(got["eligible"]==scalar,"Scalar fixture")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--resume")
    args=parser.parse_args()
    rid=args.resume or datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8]
    require(rid and all(c.isalnum() or c in "-_" for c in rid),"Run ID")
    root=DATA/"pred05_1_support"/rid
    if args.resume: require(root.is_dir(),"Unknown run")
    else: root.mkdir(parents=True,exist_ok=False)
    attempt=root/("attempt-"+uuid4().hex)
    attempt.mkdir()
    started=time.perf_counter()
    report=dict(run_id=rid,status="FAIL",scope="support_only_no_target_values",detail="")
    print("Rodada:",rid,flush=True)
    try:
        fixture()
        validate_summary_roundtrip(attempt)
        for p,digest in EXPECTED.items():
            require(sha256(p)==digest,"Input identity: "+str(p))
        rows=pq.read_table(CALENDAR).to_pylist()
        require(rows==plan(),"Calendar content")
        verify(rows)
        files=[Path(__file__),Path(__file__).with_name("build_wfa_calendar.py"),
               Path(__file__).with_name("build_supervised_dataset.py"),ROOT/"src/ingestion/parquet_run.py"]
        identities=[dict(file=str(p.relative_to(ROOT)),sha256=sha256(p)) for p in files]
        identities += [dict(file=str(p.relative_to(ROOT)),sha256=d) for p,d in EXPECTED.items()]
        identity=hashlib.sha256(repr((identities,sys.version,np.__version__,pd.__version__,pa.__version__)).encode()).hexdigest()
        atomic_table(pa.Table.from_pylist(identities),attempt/"identity.parquet")
        atomic_table(pa.table(dict(identity=[identity],python=[sys.version],numpy=[np.__version__],pandas=[pd.__version__],pyarrow=[pa.__version__])),attempt/"environment.parquet")
        times,segments,ends,finite=load_geometry(started)
        units=[f"week-{k:04d}" for k in range(410)]
        run=ParquetRun(root,units,SCHEMA,identity)
        if not run.complete:
            for k,unit in enumerate(units):
                if unit!=run.next_unit:
                    continue
                out=[]
                for f in rows[2*k:2*k+2]:
                    for partition in ("is","oos"):
                        a,b=f[partition+"_start"],f[partition+"_end"]
                        for h in H:
                            rec=counts(times,segments,ends,finite,nanos(a),nanos(b),h)
                            out.append(dict(mode=f["mode"],k=k,partition=partition,h=h,partial=f["partial"],
                                            start=a,end=b,**rec))
                require(all(out[5+j][key]==out[15+j][key] for j in range(5)
                            for key in out[5+j] if key!="mode"),"Common OOS masks")
                run.write_unit(unit,pa.Table.from_pylist(out,schema=SCHEMA))
                progress("Fold semanal "+str(k),k+1,410,started)
        final=run.consolidate(cleanup=False)
        data=pq.read_table(final).to_pylist()
        require(len(data)==8200,"Audit cardinality")
        keys={(r["mode"],r["k"],r["partition"],r["h"]) for r in data}
        require(len(keys)==len(data),"Audit key uniqueness")
        totals=[]
        for mode in ("rolling","anchored_cyclic"):
            for partition in ("is","oos"):
                for h in H:
                    sel=[r for r in data if r["mode"]==mode and r["partition"]==partition and r["h"]==h]
                    require(len(sel)==410,"Fold coverage")
                    rec=dict(mode=mode,partition=partition,h=h,folds=len(sel),
                             empty_folds=sum(r["eligible"]==0 for r in sel))
                    for col in SCHEMA.names[7:]:
                        rec[col]=([sum(r[col][j] for r in sel) for j in range(64)]
                                  if col=="reason_patterns" else sum(r[col] for r in sel))
                    totals.append(rec)
        for h in H:
            a,b=[r for r in totals if r["partition"]=="oos" and r["h"]==h]
            require(all(a[k]==b[k] for k in a if k!="mode"),"OOS aggregate equality")
        atomic_table(summary_table(totals),attempt/"summary.parquet")
        for p,digest in EXPECTED.items():
            require(sha256(p)==digest,"Input changed")
        for rec in identities[:len(files)]:
            require(sha256(ROOT/rec["file"])==rec["sha256"],"Code changed")
        report.update(rows=len(data),folds=820,sha256=sha256(final),m15_candidates=NF,
                      x_nonfinite=190,empty_is=sum(r["eligible"]==0 for r in data if r["partition"]=="is"),
                      empty_oos=sum(r["eligible"]==0 for r in data if r["partition"]=="oos"))
        require(report["empty_is"]==0 and report["empty_oos"]==0,"Empty fold/horizon: review before acceptance")
        run.consolidate(cleanup=True)
        report["status"]="PASS"
    except BaseException as exc:
        report["detail"]=repr(exc)
        raise
    finally:
        report["seconds"]=time.perf_counter()-started
        atomic_table(pa.Table.from_pylist([report]),attempt/"report.parquet")
        print("Relatorio:",attempt/"report.parquet",flush=True)


if __name__=="__main__":
    main()
