"""Recover the completed support audit without recalculating any fold."""
from datetime import datetime, timezone
from uuid import uuid4
from pathlib import Path
import hashlib
import sys
import time

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

import audit_wfa_support as audit
from parquet_run import ParquetRun, atomic_table, require, sha256, progress

RID = "20261214T114751Z_875ff17c"
OLD = "attempt-4568cf62ca1a49ce8918641172dd69a6"
ROOT = audit.ROOT


def git_blob(path):
    h = hashlib.sha1()
    h.update(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as f:
        for chunk in iter(lambda: f.read(1024*1024), b""):
            h.update(chunk)
    return h.hexdigest()


def main():
    root = audit.DATA/"pred05_1_support"/RID
    old = root/OLD
    attempt = root/("recovery-"+uuid4().hex)
    attempt.mkdir()
    started = time.perf_counter()
    report = dict(run_id=RID,status="FAIL",scope="summary_recovery_no_fold_recalculation",detail="")
    try:
        for path,blob in (
            (root/"dataset.parquet","06975fd5ac7341e1f8eab5c6a98d925183e9bd68"),
            (root/"manifest.parquet","33bdd9c8857e1c6c9d0bc72bbedf5e03accdf6ec"),
            (root/"plan.parquet","c75b03569fb9b7da98b098c63d4758872a744f43"),
            (old/"identity.parquet","5134667215893af94cffe07cd2a61fb741a7a573"),
            (old/"environment.parquet","d30428c22454d3340e520de8988d8f2c10122ef2"),
            (old/"report.parquet","20659de7b840ab06ab37a4cd5303180777f9e8dc"),
            (old/"summary.parquet.tmp","19004795d65e46709a9ba0a75700e3b67e251dd1")):
            require(git_blob(path)==blob,"Original evidence changed: "+str(path))
        identities=pq.read_table(old/"identity.parquet").to_pylist()
        files=[Path(audit.__file__),Path(audit.__file__).with_name("build_wfa_calendar.py"),
               Path(audit.__file__).with_name("build_supervised_dataset.py"),ROOT/"src/ingestion/parquet_run.py"]
        expected=[dict(file=str(p.relative_to(ROOT)),sha256=sha256(p)) for p in files]
        for p,d in audit.EXPECTED.items():
            require(sha256(p)==d,"Input changed: "+str(p))
            expected.append(dict(file=str(p.relative_to(ROOT)),sha256=d))
        require(identities==expected,"Original code or inputs changed")
        identity=hashlib.sha256(repr((identities,sys.version,np.__version__,pd.__version__,pa.__version__)).encode()).hexdigest()
        env=pq.read_table(old/"environment.parquet").to_pylist()
        require(len(env)==1 and env[0]["identity"]==identity,"Original environment changed")
        run=ParquetRun(root,[f"week-{k:04d}" for k in range(410)],audit.SCHEMA,identity)
        require(run.complete and len(run.records)==411,"Final manifest not complete")
        final=run.consolidate(cleanup=False)
        data=pq.read_table(final).to_pylist()
        require(len(data)==8200,"Consolidated cardinality")
        calendar=pq.read_table(audit.CALENDAR).to_pylist()
        require(calendar==audit.plan(),"Calendar content")
        audit.verify(calendar)
        for k,record in enumerate(run.records[:-1]):
            path=run.fragment(record["unit"])
            run.verify_file(path,record)
            fragment=pq.read_table(path)
            require(fragment.to_pylist()==data[20*k:20*(k+1)],"Fragment/final mismatch")
            progress("Verificacao checkpoint",k+1,410,started)
        keys=set()
        for r in data:
            key=(r["mode"],r["k"],r["partition"],r["h"])
            require(key not in keys,"Duplicate key")
            keys.add(key)
            f=calendar[2*r["k"]+int(r["mode"]=="anchored_cyclic")]
            require(r["mode"]==f["mode"] and r["h"] in audit.H and r["partition"] in ("is","oos")
                    and r["start"]==f[r["partition"]+"_start"] and r["end"]==f[r["partition"]+"_end"]
                    and r["partial"]==f["partial"],"Calendar mismatch")
            pat=r["reason_patterns"]
            require(len(pat)==64 and min(pat)>=0 and sum(pat)==r["candidates"]
                    and pat[0]==r["eligible"] and r["eligible"]+r["excluded_union"]==r["candidates"]
                    and r["bars"]==r["candidates"]+r["no_m15"]
                    and r["eligible"]+r["x_only_excluded"]==r["support_before_x"]
                    and r["eligible"]<=r["prediction_candidates"],"Counts mismatch")
            for bit,col in enumerate(("x_nonfinite","entry_cross","prediction_at_end","future_missing","future_gap","future_cross")):
                require(sum(v for j,v in enumerate(pat) if j&(1<<bit))==r[col],"Reason count mismatch")
            require(sum(r[c] for c in ("exposure_prior","exposure_development","exposure_legacy_remaining","exposure_cross"))==r["eligible"],"Exposure mismatch")
        for k in range(410):
            for j in range(5):
                a,b=data[20*k+5+j],data[20*k+15+j]
                require(all(a[c]==b[c] for c in a if c!="mode"),"OOS mismatch")
        totals=[]
        for mode in ("rolling","anchored_cyclic"):
            for partition in ("is","oos"):
                for h in audit.H:
                    sel=[r for r in data if r["mode"]==mode and r["partition"]==partition and r["h"]==h]
                    require(len(sel)==410,"Fold coverage")
                    rec=dict(mode=mode,partition=partition,h=h,folds=len(sel),
                             empty_folds=sum(r["eligible"]==0 for r in sel))
                    for col in audit.SCHEMA.names[7:]:
                        rec[col]=([sum(r[col][j] for r in sel) for j in range(64)]
                                  if col=="reason_patterns" else sum(r[col] for r in sel))
                    totals.append(rec)
        inferred=pa.Table.from_pylist(totals)
        temporary=pq.read_table(old/"summary.parquet.tmp")
        require(temporary.to_pylist()==totals,"Failed temporary summary values differ")
        diagnostic=dict(values_equal=True,schema_equal=inferred.schema.equals(temporary.schema,check_metadata=True),
                        inferred_schema=str(inferred.schema),restored_schema=str(temporary.schema))
        atomic_table(pa.Table.from_pylist([diagnostic]),attempt/"diagnostic.parquet")
        # Keep exact summary values; explicitly use the already validated list type.
        schema=pa.schema([("mode",pa.string()),("partition",pa.string()),("h",pa.int64()),
                          ("folds",pa.int64()),("empty_folds",pa.int64())]+list(audit.SCHEMA)[7:])
        summary=pa.Table.from_pylist(totals,schema=schema)
        atomic_table(summary,attempt/"summary.parquet")
        require(pq.read_table(attempt/"summary.parquet").to_pylist()==totals,"Summary values")
        report.update(rows=len(data),folds=820,sha256=sha256(final),summary_sha256=sha256(attempt/"summary.parquet"),
                      empty_is=sum(r["eligible"]==0 for r in data if r["partition"]=="is"),
                      empty_oos=sum(r["eligible"]==0 for r in data if r["partition"]=="oos"),
                      checkpoints_verified=410,folds_recomputed=0)
        require(report["empty_is"]==0 and report["empty_oos"]==0,"Empty fold/horizon: review before acceptance")
        for p,d in audit.EXPECTED.items():
            require(sha256(p)==d,"Input changed during recovery")
        for rec in identities[:len(files)]:
            require(sha256(ROOT/rec["file"])==rec["sha256"],"Code changed during recovery")
        run.consolidate(cleanup=True)
        report["status"]="PASS"
    except BaseException as exc:
        report["detail"]=repr(exc)
        raise
    finally:
        report["seconds"]=time.perf_counter()-started
        atomic_table(pa.Table.from_pylist([report]),attempt/"report.parquet")
        print(report,flush=True)
        print("Relatorio:",attempt/"report.parquet",flush=True)


if __name__=="__main__":
    main()
