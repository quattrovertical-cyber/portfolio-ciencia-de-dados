"""Integrated candidate driver acceptance test. No production execution."""
from sc013_benchmark import same_as_baseline
from sc013_benchmark_inputs import ROOT, require
from sc013_integration import MANIFEST
from sc013_persistence import read_json, write_json, sha256
from sc013_parallel_resume import restored_result, check_reports
from sc013_audit_benchmark import Progress
from sc013_permutation import canonical_hash
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import subprocess
import sys
import traceback

BASE=ROOT/"data/analysis/independent_reproduction"
REFERENCE=BASE/"pr/20261213T171317Z_36b9b3f6"
DRIVER=Path(__file__).with_name("sc013_driver.py")

def snapshot(root):
    return {p.relative_to(root).as_posix():sha256(p) for p in root.rglob("*")
            if p.is_file() and not p.name.startswith("session_")}

def invoke(mode,run_id,limit,log):
    command=[sys.executable,str(DRIVER),"--mode",mode,"--run-id",run_id,"--limit",str(limit)]
    with log.open("x",encoding="utf-8") as stream:
        proc=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                              text=True,encoding="utf-8",errors="replace")
        for line in proc.stdout:
            print(line,end="",flush=True)
            stream.write(line)
        code=proc.wait()
    return code

def session(root,old):
    new=set(root.glob("session_*.json"))-old
    require(len(new)==1,"Expected one new session report")
    return read_json(new.pop())

def marker(root,lot):
    path=root/lot.id/"confirmed.json"
    row=read_json(path)
    require(row["mode"]=="synthetic" and row["lot"]==lot.id,"Marker identity")
    attempt=root/lot.id/row["attempt"]
    for name,h in row["files"].items():
        require(sha256(attempt/name)==h,"Artifact hash mismatch")
    return row,attempt

def test(dest,run_id,report):
    ledger=BASE/"dv"/("g0_"+run_id)
    require(not ledger.exists(),"Validation ID collision")
    ref=read_json(REFERENCE/"report.json")
    require(ref["status"]=="PASS" and ref["production_confirmations"]==0,"Reference not accepted")
    pg=Progress("Validacao integrada: etapas",5)
    code=invoke("production",run_id,1,dest/"01_gate.log")
    require(code!=0 and "Production blocked: G0 not accepted" in (dest/"01_gate.log").read_text(encoding="utf-8"),"Gate not enforced")
    require(not ledger.exists(),"Rejected invocation created validation ledger")
    report["gate_rejected"]=True
    pg.update(1)
    code=invoke("validation",run_id,1,dest/"02_l01.log")
    require(code==0,"L01 session failed")
    one=session(ledger,set())
    require(one["status"]=="PASS" and one["initial_confirmed_test_lots"]==0
            and one["confirmed_test_lots"]==1 and one["production_confirmations"]==0,"L01 session")
    require(not (ledger/"L02/confirmed.json").exists(),"Unexpected L02")
    frozen=snapshot(ledger)
    pg.update(2)
    old=set(ledger.glob("session_*.json"))
    code=invoke("validation",run_id,2,dest/"03_resume.log")
    require(code==0,"Resume session failed")
    two=session(ledger,old)
    require(two["status"]=="PASS" and two["initial_confirmed_test_lots"]==1
            and two["confirmed_test_lots"]==2 and two["production_confirmations"]==0,"Resume session")
    after=snapshot(ledger)
    require(all(after.get(k)==v for k,v in frozen.items()),"Confirmed prefix changed")
    pg.update(3)
    old=set(ledger.glob("session_*.json"))
    code=invoke("validation",run_id,2,dest/"04_idempotence.log")
    require(code==0,"Idempotence session failed")
    three=session(ledger,old)
    require(three["status"]=="PASS" and three["initial_confirmed_test_lots"]==2
            and three["confirmed_test_lots"]==2 and three["production_confirmations"]==0,"Idempotence session")
    require(snapshot(ledger)==after,"Idempotence modified ledger")
    require(two["final_state"]==three["final_state"] and two["last_marker_sha256"]==three["last_marker_sha256"],"Idempotence chain changed")
    pg.update(4)
    plans=read_json(REFERENCE/"serial_plans.json")
    predecessor=None
    pre=None
    for i,lot in enumerate(MANIFEST[:2]):
        m,a=marker(ledger,lot)
        rm=read_json(REFERENCE/"g0_resume"/lot.id/"confirmed.json")
        ra=REFERENCE/"g0_resume"/lot.id/rm["attempt"]
        # Git checkouts can normalize line endings of historic evidence; exact
        # reference artifact checks are performed in its original acceptance,
        # and here plan/evidence identity and numeric equivalence are checked.
        record=read_json(a/"plan.json")
        require(record==plans[i]==read_json(ra/"plan.json"),"Plan differs from accepted reference")
        require(m["predecessor_sha256"]==predecessor,"Predecessor")
        if pre is not None: require(record["pre_state"]==pre,"RNG chain")
        require(m["post_state_sha256"]==record["post_state_sha256"],"Post-state")
        check_reports(read_json(a/"comparison.json")["reports"])
        check_reports(same_as_baseline([restored_result(a,lot)],[restored_result(ra,lot)],[(lot,None,record)]))
        require(len(list((ledger/lot.id).iterdir()))==2,"Duplicate attempts")
        predecessor=sha256(ledger/lot.id/"confirmed.json")
        pre=record["post_state"]
    require(canonical_hash(pre)==ref["final_state_sha256"],"Final RNG differs from reference")
    require(two["last_marker_sha256"]==predecessor,"Final marker")
    require(not (ledger/"writer.lock").exists(),"Lock not released")
    pg.update(5)
    report.update(status="PASS",resume_pass=True,idempotence_pass=True,
                  accepted_reference_equivalence_pass=True,confirmed_test_lots=2,
                  confirmed_test_replicas=20,final_state_sha256=canonical_hash(pre),
                  ledger=str(ledger.relative_to(ROOT)),observed_sha256=after)

def main():
    started=datetime.now(timezone.utc)
    run_id=started.strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8]
    dest=BASE/"dt"/run_id
    dest.mkdir(parents=True)
    report={"scope":"G0 integrated driver validation","status":"FAIL",
            "production_confirmations":0,"started_utc":started.isoformat(),
            "driver_sha256":sha256(DRIVER),"tester_sha256":sha256(Path(__file__))}
    try: test(dest,run_id,report)
    except BaseException as exc: report.update(error=repr(exc),traceback=traceback.format_exc())
    report["finished_utc"]=datetime.now(timezone.utc).isoformat()
    write_json(dest/"report.json",report)
    print("Report:",dest/"report.json")
    print("Status:",report["status"])
    print("SHA256:",sha256(dest/"report.json"))
    return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":
    raise SystemExit(main())
