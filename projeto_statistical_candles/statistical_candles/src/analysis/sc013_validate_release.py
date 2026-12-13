"""Directed release checks; no real production authorization or confirmations."""
import sc013_final_driver as driver
import sc013_production_ledger as ledger_module
from sc013_validate_ledger import fixtures, SEGMENTS, rejected
from sc013_benchmark_inputs import ROOT
from sc013_persistence import read_json, write_json, sha256, require, utc
from sc013_permutation import canonical_hash
from sc013_audit_benchmark import Progress
from unittest.mock import patch
from tempfile import TemporaryDirectory
from pathlib import Path
from uuid import uuid4
from types import SimpleNamespace
from time import perf_counter
import multiprocessing as mp
import traceback

def checks(report):
    require(driver.APPROVED_AUTHORIZATION_SHA256 is None and
            ledger_module.APPROVED_AUTHORIZATION_SHA256 is None,"Real release must remain closed")
    with TemporaryDirectory() as tmp:
        root=Path(tmp)
        provenance={"mode":"production","run_id":"isolated","workers":4,"batch":2048}
        record={"schema":1,"status":"APPROVED","scope":"SC-013",
                "manifest_sha256":ledger_module.manifest_identity(),
                "provenance_sha256":canonical_hash(provenance),"workers":4,"batch":2048}
        approval=root/"approval.json"
        write_json(approval,record)
        rejected(lambda:ledger_module.Ledger(root,"isolated",provenance,mode="production",
                                            approval=approval),"Production blocked")
        require(not (root/"production").exists(),"Gate wrote output")
        with patch.object(ledger_module,"APPROVED_AUTHORIZATION_SHA256",sha256(approval)):
            ledger=ledger_module.Ledger(root,"isolated",provenance,mode="production",approval=approval)
            require(ledger.identity["authorization_sha256"]==sha256(approval),"Authorization mismatch")
            rejected(lambda:ledger_module.Ledger(root,"other",provenance,mode="production",
                                                approval=approval),"Authorized run identity")
            rejected(lambda:ledger_module.authorization(approval,{**provenance,"batch":4096}),
                     "Authorization content mismatch")
            bad=root/"bad.json"
            write_json(bad,{**record,"status":"DENIED"})
            rejected(lambda:ledger_module.authorization(bad,provenance),"Authorization identity mismatch")
            rejected(lambda:ledger_module.authorization(None,provenance),"Authorization document required")
        require(not (root/"production").exists(),"Credential test created production")
        report["authorization_checks"]=True
        # Reuse the complete accepted artificial ledger in a temporary copy.
        # Its original identity and validation markers are never rewritten.
        import shutil
        fixture=driver.BASE/"lt/20261213T180258Z_65a842d6/ledger_validation/full"
        base=root/"fixture"
        shutil.copytree(fixture,base/"ledger_validation/full")
        identity=read_json(fixture/"identity.json")
        existing=ledger_module.Ledger(base,"full",identity["provenance"])
        source,cov,met=fixtures()
        inputs=SimpleNamespace(source=source,coverage=cov,metrics=met.drop(columns=["paired_valid_count"]),
                               provenance={"fixture_only":True})
        prepared=SimpleNamespace(segments=SEGMENTS)
        # Exercise coordinator's complete-prefix dispatch with the real
        # consolidator and real validation ledger. Only routing is mocked:
        # no production ledger, no new replicas, no production markers.
        with patch.object(driver,"load",return_value=inputs), \
             patch.object(driver,"prepare_batch",return_value=prepared), \
             patch.object(driver,"Ledger",return_value=existing), \
             patch.object(driver,"ProcessPoolExecutor",side_effect=AssertionError("Unexpected recomputation")):
            result={}
            driver.execute(base,"full",100,result,mode="production")
        target=base/result["consolidation"]
        saved=read_json(target/"result.json")
        require(saved["status"]=="PASS" and saved["mode"]=="validation"
                and saved["production_confirmations"]==0,"Consolidation routing")
        require(saved["coverage_rows"]==6000 and saved["metric_rows"]==saved["paired_rows"]==80000,
                "Consolidation dimensions")
        require(saved["final_state_sha256"]=="25ddf2b22181082f9ec15aaaeee45b796b02c719c566e869b36274b0faf5f6c5",
                "Fixture state mismatch")
        report["consolidation_dispatch_pass"]=True
        report["consolidation_result"]=saved
        report["fixture_recomputed_replicas"]=0
        report["dispatch_scope"]="production branch with substituted existing validation ledger; no real production"
        require(not (base/"production").exists(),"Production directory unexpectedly created")
    require(ledger_module.APPROVED_AUTHORIZATION_SHA256 is None,"Test pin not restored")
    report["real_gate_closed"]=True

def main():
    dest=driver.BASE/"rv"/uuid4().hex[:12]
    dest.mkdir(parents=True,exist_ok=False)
    report={"status":"FAIL","production_confirmations":0,"started_utc":utc(),
            "code_sha256":{n:sha256(Path(__file__).with_name(n)) for n in
             ("sc013_validate_release.py","sc013_final_driver.py","sc013_production_ledger.py",
              "sc013_release_anchor.py","sc013_consolidate.py")}}
    t=perf_counter()
    try:
        with driver.threadpool_limits(limits=1):
            checks(report)
        report["status"]="PASS"
    except BaseException as exc:
        report.update(error=repr(exc),traceback=traceback.format_exc())
    report.update(finished_utc=utc(),wall_seconds=perf_counter()-t)
    write_json(dest/"report.json",report)
    print("Report:",dest/"report.json")
    print("Status:",report["status"])
    return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":
    mp.freeze_support()
    raise SystemExit(main())
