"""Consolidate a complete verified SC-013 ledger; no replica evaluation.

Production remains subject to Ledger's authorization barrier. Validation
outputs are explicitly marked and cannot be promoted to production.
"""
from itertools import product
from uuid import uuid4
import numpy as np
import pandas as pd
from sc013_compare import (BLOCKS,SCALES,METRICS,COVERAGE_KEYS,METRIC_KEYS,
                           compare_tables,compare_metadata,META)
from sc013_integration import MANIFEST
from sc013_permutation import canonical_hash
from sc013_persistence import require,read_json,write_json,write_new,csv_bytes,sha256,utc

def keys(frame,columns,expected):
    require(frame.columns.is_unique,"Duplicate columns")
    require(set(columns)<=set(frame.columns),"Missing keys")
    require(all(pd.api.types.is_integer_dtype(frame[c]) for c in columns[:2]),
            "Noninteger replica keys")
    actual=list(frame[list(columns)].itertuples(index=False,name=None))
    require(len(actual)==len(set(actual))==len(expected) and set(actual)==expected,
            "Incomplete or duplicate key universe")

def expected_keys(block,first,last):
    return (set(product((block,),range(first,last+1),(*SCALES,"ALL_SCALES"))),
            set(product((block,),range(first,last+1),SCALES,("clean","contaminated"),METRICS)))

def read_table(path):
    return pd.read_csv(path,float_precision="round_trip")

def assemble(ledger,segments,source,coverage_reference,metrics_reference,*,progress):
    """Verify complete ledger under its exclusive writer, then recompare all persisted rows."""
    confirmed,state,tail=ledger.chain(segments)
    require(tuple(lot for lot,_,_ in confirmed)==MANIFEST,"Complete manifest required")
    coverage,metrics,evidence,reports=[],[],[],[]
    all_cov,all_met=set(),set()
    for i,(lot,attempt,marker_hash) in enumerate(confirmed,1):
        c=read_table(attempt/"coverage.csv")
        m=read_table(attempt/"metrics.csv")
        q=read_table(attempt/"paired_counts.csv")
        ck,mk=expected_keys(lot.block_size,lot.first,lot.last)
        keys(c,COVERAGE_KEYS,ck);keys(m,METRIC_KEYS,mk);keys(q,METRIC_KEYS,mk)
        require(set(q.columns)==set(METRIC_KEYS)|{"paired_valid_count"},"Paired schema")
        require("paired_valid_count" not in m.columns,"Unexpected embedded paired counts")
        m=m.merge(q,on=list(METRIC_KEYS),validate="one_to_one")
        require(not (ck & all_cov or mk & all_met),"Overlapping lots")
        all_cov.update(ck);all_met.update(mk)
        for kind,frame,ref in (("coverage",c,coverage_reference),("metrics",m,metrics_reference)):
            sel=ref.loc[(ref.block_size==lot.block_size)&ref.replicate.between(lot.first,lot.last)]
            reports.append(compare_tables(frame,sel,kind=kind,block_size=lot.block_size,
                         first=lot.first,last=lot.last,lot=lot.id,version="consolidation-v1"))
        joined=m.merge(c[list(COVERAGE_KEYS)+["clean_windows","contaminated_windows"]],
                       on=list(COVERAGE_KEYS),validate="many_to_one")
        expected=np.where(joined.group=="clean",joined.clean_windows,joined.contaminated_windows)
        require(np.array_equal(joined.window_count.to_numpy(),expected),"Group coverage mismatch")
        rows=read_json(attempt/"replica_evidence.json")
        record=read_json(attempt/"plan.json")
        hashes={p["replicate"]:p["sha256"] for p in record["plan_hashes"]}
        require(len(rows)==10 and {x["replicate"] for x in rows}==set(range(lot.first,lot.last+1)),
                "Replica evidence universe")
        for row in rows:
            rep=row["replicate"]
            require(row["block_size"]==lot.block_size and row["plan_sha256"]==hashes[rep],
                    "Replica plan identity")
            ref=source.loc[(source.block_size==lot.block_size)&(source.replicate==rep),list(META)]
            require(len(ref)==40 and not ref.isna().any().any() and len(ref.drop_duplicates())==1,
                    "Reference metadata universe")
            reports.append(compare_metadata(row["metadata"],ref.iloc[0].to_dict(),
                          block_size=lot.block_size,replicate=rep,lot=lot.id,version="consolidation-v1"))
        coverage.append(c);metrics.append(m);evidence.extend(rows)
        progress(i)
    cov=pd.concat(coverage,ignore_index=True).sort_values(list(COVERAGE_KEYS)).reset_index(drop=True)
    met=pd.concat(metrics,ignore_index=True).sort_values(list(METRIC_KEYS)).reset_index(drop=True)
    expected_cov=set(product(BLOCKS,range(1,201),(*SCALES,"ALL_SCALES")))
    expected_met=set(product(BLOCKS,range(1,201),SCALES,("clean","contaminated"),METRICS))
    keys(cov,COVERAGE_KEYS,expected_cov);keys(met,METRIC_KEYS,expected_met)
    keys(coverage_reference,COVERAGE_KEYS,expected_cov);keys(metrics_reference,METRIC_KEYS,expected_met)
    require(len(cov)==6000 and len(met)==80000 and len(evidence)==1000 and len(reports)==1200,
            "Global dimensions")
    require(ledger.chain(segments)==(confirmed,state,tail),"Ledger changed during consolidation")
    return cov,met,evidence,reports,state,tail

def consolidate(ledger,segments,source,coverage_reference,metrics_reference,*,progress):
    """Publish an exclusive consolidation attempt outside the lot namespace."""
    # Keep all outputs outside the ledger root, which admits only lot directories.
    target=ledger.root.parent/"consolidations"/ledger.root.name/uuid4().hex[:12]
    # Verify gate and lock before any filesystem writes.
    ledger._check()
    target.mkdir(parents=True,exist_ok=False)
    write_json(target/"started.json",{"mode":ledger.mode,"identity_sha256":ledger.identity_hash,
               "started_utc":utc()})
    try:
        cov,met,evidence,reports,state,tail=assemble(
            ledger,segments,source,coverage_reference,metrics_reference,progress=progress)
        status="PASS" if all(r["status"]=="PASS" and not r.get("discrepancies") for r in reports) else "FAIL"
        write_new(target/"coverage.csv",csv_bytes(cov))
        write_new(target/"metrics.csv",csv_bytes(met.drop(columns=["paired_valid_count"])))
        write_new(target/"paired_counts.csv",csv_bytes(met[list(METRIC_KEYS)+["paired_valid_count"]]))
        write_json(target/"replica_evidence.json",evidence)
        write_json(target/"comparison.json",{"status":status,"reports":reports})
        names=("started.json","coverage.csv","metrics.csv","paired_counts.csv",
               "replica_evidence.json","comparison.json")
        record={"schema":1,"mode":ledger.mode,"status":status,"identity_sha256":ledger.identity_hash,
                "last_marker_sha256":tail,"final_state":state,"final_state_sha256":canonical_hash(state),
                "lots":100,"replicas":1000,"coverage_rows":len(cov),"metric_rows":len(met),
                "paired_rows":len(met),"production_confirmations":100 if ledger.mode=="production" else 0,
                "files":{name:sha256(target/name) for name in names},"finished_utc":utc()}
        require(ledger.chain(segments)[2]==tail,"Ledger changed before publication")
        write_json(target/"result.json",record)
        require(read_json(target/"result.json")==record,"Result readback mismatch")
        require(all(sha256(target/name)==h for name,h in record["files"].items()),"Output hash mismatch")
        return target,record
    except BaseException as exc:
        write_json(target/"exception.json",{"status":"FAIL","mode":ledger.mode,
                   "error_type":type(exc).__name__,"error":str(exc),"finished_utc":utc()})
        raise
