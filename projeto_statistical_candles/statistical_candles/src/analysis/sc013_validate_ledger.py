"""Operational full-manifest fixture; no CP-030 data or production authorization."""
from sc013_benchmark import threadpool_limits
from sc013_benchmark_inputs import ROOT, environment
from sc013_benchmark_resources import Monitor, resources
from sc013_synthetic_tests import reference_fixture
from sc013_integration import MANIFEST, compare_lot
from sc013_production_ledger import Ledger
from sc013_consolidate import consolidate, keys, expected_keys
from sc013_compare import COVERAGE_KEYS, METRIC_KEYS, compare_tables
from sc013_persistence import require, read_json, write_json, sha256
from sc013_permutation import canonical_hash
from sc013_audit_benchmark import Progress
from datetime import datetime, timezone
from pathlib import Path
from time import perf_counter
from uuid import uuid4
import pandas as pd
import traceback

SEGMENTS=((0,17),(19,151))
META={"segment_count":2,"block_count":3,"artificial_joins":0,"short_final_blocks":1}

def rejected(fn,expected):
    try:
        fn()
    except (ValueError,FileExistsError) as exc:
        require(expected in str(exc),f"Wrong rejection: {exc}")
        return
    raise ValueError("Expected rejection did not occur: "+expected)

def fixtures():
    cs,ms,ss=[],[],[]
    for lot in MANIFEST:
        c,m=reference_fixture(lot)
        cs.append(c);ms.append(m)
        for rep in range(lot.first,lot.last+1):
            ss.extend({"block_size":lot.block_size,"replicate":rep,**META} for _ in range(40))
    return pd.concat(ss,ignore_index=True),pd.concat(cs,ignore_index=True),pd.concat(ms,ignore_index=True)

def execute(dest,report):
    report["environment"]=environment()
    report["resources"]=resources()
    provenance={"mode":"validation","workers":4,"batch":2048,"scope":"artificial operational fixture"}
    rejected(lambda:Ledger(dest,"blocked",{**provenance,"mode":"production"},mode="production"),
             "Production blocked")
    require(not (dest/"production").exists(),"Rejected production wrote directory")
    report["gate_rejected"]=True
    source,cov,met=fixtures()
    ref=met.drop(columns=["paired_valid_count"])
    def evaluate(plan,rep):
        return (rep,plan)
    def compare(lot,items,record):
        c,m=reference_fixture(lot)
        rows=[{"block_size":lot.block_size,"replicate":rep,"plan_sha256":plan.digest(),
               "metadata":dict(META),"coverage":c.loc[c.replicate==rep].to_dict("records"),
               "metrics":m.loc[m.replicate==rep].to_dict("records"),
               "fixture_only":True} for rep,plan in items]
        return compare_lot(lot,rows,record,source,cov,ref,version="ledger-fixture-v1")
    ledger=Ledger(dest,"full",provenance)
    with ledger.writer():
        rejected(lambda:consolidate(ledger,SEGMENTS,source,cov,ref,progress=lambda _:None),
                 "Complete manifest required")
        try:
            with Ledger(dest,"full",provenance).writer():
                raise AssertionError("Concurrent writer accepted")
        except FileExistsError:
            pass
        def interrupted(*args):
            raise ValueError("Controlled fixture interruption")
        rejected(lambda:ledger.run_next(SEGMENTS,evaluate,interrupted),"Controlled fixture interruption")
        require(len(ledger.chain(SEGMENTS)[0])==0,"Failed attempt confirmed")
        failed=list((ledger.root/"L01").glob("*/exception.json"))
        require(len(failed)==1,"Failure evidence missing")
        require(ledger.run_next(SEGMENTS,evaluate,compare)["status"]=="PASS","L01 failed")
        prefix=ledger.chain(SEGMENTS)
        require(read_json(failed[0].parent/"plan.json")==read_json(prefix[0][0][1]/"plan.json"),
                "Retry plan differs")
        prefix_hash=prefix[2]
    report["failure_retry_pass"]=True
    ledger=Ledger(dest,"full",provenance)
    timings=[]
    pg=Progress("Fixture: lotes confirmados",100)
    with ledger.writer():
        require(ledger.chain(SEGMENTS)[2]==prefix_hash,"Reopen changed prefix")
        pg.update(1)
        for i in range(2,101):
            t=perf_counter()
            require(ledger.run_next(SEGMENTS,evaluate,compare)["status"]=="PASS","Fixture lot failed")
            timings.append({"confirmed_lots":i,"transaction_seconds":perf_counter()-t})
            pg.update(i)
            if i in (25,50,75,100):
                t=perf_counter()
                require(len(ledger.chain(SEGMENTS)[0])==i,"Chain length")
                timings[-1]["full_chain_seconds"]=perf_counter()-t
        report["transaction_timings"]=timings
        final=ledger.chain(SEGMENTS)
        rejected(lambda:ledger.run_next(SEGMENTS,evaluate,compare),"Manifest complete")
        pg2=Progress("Consolidacao: lotes auditados",100)
        t=perf_counter()
        path,result=consolidate(ledger,SEGMENTS,source,cov,ref,progress=pg2.update)
        report["consolidation_seconds"]=perf_counter()-t
        require(result["status"]=="PASS" and result["mode"]=="validation"
                and result["production_confirmations"]==0,"Consolidation status")
        require(result["lots"]==100 and result["replicas"]==1000 and result["coverage_rows"]==6000
                and result["metric_rows"]==result["paired_rows"]==80000,"Consolidation dimensions")
        require(result["final_state_sha256"]==canonical_hash(final[1]),"Final RNG")
        require(all(sha256(path/n)==h for n,h in result["files"].items()),"Consolidation hashes")
        report["consolidation"]=str(path.relative_to(dest))
        report["final_state_sha256"]=result["final_state_sha256"]
        report["confirmed_test_lots"]=100
    # Negative checks use separate artifacts; never mutate the passing ledger.
    lot=MANIFEST[0]
    c,m=reference_fixture(lot)
    ck,mk=expected_keys(lot.block_size,lot.first,lot.last)
    rejected(lambda:keys(c.iloc[:-1],COVERAGE_KEYS,ck),"Incomplete or duplicate")
    rejected(lambda:keys(pd.concat([m.iloc[:-1],m.iloc[:1]]),METRIC_KEYS,mk),"Incomplete or duplicate")
    bad=m.copy()
    bad.loc[bad.index[0],"paired_valid_count"]=999
    check=compare_tables(bad,m.drop(columns=["paired_valid_count"]),kind="metrics",
                         block_size=lot.block_size,first=lot.first,last=lot.last,
                         lot=lot.id,version="negative-fixture")
    require(check["status"]=="FAIL","Invalid paired count accepted")
    write_json(dest/"negative_paired.json",check)
    broken=Ledger(dest,"corrupt",provenance)
    with broken.writer():
        require(broken.run_next(SEGMENTS,evaluate,compare)["status"]=="PASS","Corruption fixture")
        attempt=broken.chain(SEGMENTS)[0][0][1]
        with (attempt/"coverage.csv").open("ab") as f:f.write(b"\n")
        rejected(lambda:broken.chain(SEGMENTS),"Artifact mismatch")
    report.update(status="PASS",resume_pass=True,duplicate_blocked=True,
                  negative_keys_pass=True,negative_counts_pass=True,corruption_blocked=True,
                  incomplete_consolidation_blocked=True,exclusive_writer_pass=True,
                  confirmed_test_replicas=1000)

def main():
    start=datetime.now(timezone.utc)
    dest=ROOT/"data/analysis/independent_reproduction/lt"/(start.strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    dest.mkdir(parents=True,exist_ok=False)
    report={"status":"FAIL","scope":"artificial operational fixture, not scientific reproduction",
            "production_confirmations":0,"started_utc":start.isoformat(),
            "code_sha256":{n:sha256(Path(__file__).with_name(n)) for n in
                ("sc013_validate_ledger.py","sc013_production_ledger.py","sc013_consolidate.py")}}
    monitor=Monitor()
    try:
        with threadpool_limits(limits=1),monitor:
            execute(dest,report)
        require(monitor.error is None and monitor.samples>0 and monitor.missed==0,"Resource monitoring failed")
    except BaseException as exc:
        report.update(status="FAIL",error=repr(exc),traceback=traceback.format_exc())
    report["memory"]=monitor.report()
    report["finished_utc"]=datetime.now(timezone.utc).isoformat()
    write_json(dest/"report.json",report)
    print("Report:",dest/"report.json",flush=True)
    print("Status:",report["status"],flush=True)
    print("SHA256:",sha256(dest/"report.json"),flush=True)
    return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":
    raise SystemExit(main())
