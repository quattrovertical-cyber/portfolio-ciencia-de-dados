"""SC-013 coordinator with a versioned release barrier and full-manifest dispatch."""
from sc013_benchmark import init_worker, task, threadpool_limits, pa, resources, feasible, same_as_baseline
from sc013_benchmark_resources import Monitor
from sc013_benchmark_inputs import ROOT, load, prepare_batch, require
from sc013_production_ledger import Ledger, authorization, manifest_identity
from sc013_release_anchor import APPROVED_AUTHORIZATION_SHA256
from sc013_consolidate import consolidate
from sc013_integration import MANIFEST, plan_lot, compare_lot
from sc013_permutation import initial_rng, state_snapshot, canonical_hash
from sc013_persistence import read_json, write_json, sha256, utc
from sc013_parallel_resume import restored_result, check_reports
from sc013_audit_benchmark import Progress
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from time import perf_counter
from uuid import uuid4
import argparse
import multiprocessing as mp
import traceback
import json
import re

BASE=ROOT/"data/analysis/independent_reproduction"
REFERENCE=BASE/"pr/20261213T171317Z_36b9b3f6"
WORKERS=4
BATCH=2048

def execute(base,run_id,limit,report,*,mode="validation",approval=None,request=False):
    require(mode in ("validation","production"),"Invalid mode")
    validation=mode=="validation"
    require(1<=limit<=(2 if validation else len(MANIFEST)),"Invalid lot limit")
    snapshot=resources()
    report["resources"]=snapshot
    ok,reason,_=feasible(snapshot,WORKERS)
    require(ok,f"Resource precheck: {reason}")
    print("Validando CP-030 e preparando dados...",flush=True)
    t=perf_counter()
    inputs=load()
    prepared=prepare_batch(inputs,BATCH)
    report["preparation_seconds"]=perf_counter()-t
    provenance={"mode":mode,"run_id":run_id,"scope":"G0 final driver CP-030 validation" if validation else "SC-013 independent reproduction",
                "workers":WORKERS,"batch":BATCH,"inputs":inputs.provenance,
                "code_sha256":{n:sha256(Path(__file__).with_name(n)) for n in
                 ("sc013_final_driver.py","sc013_production_ledger.py","sc013_consolidate.py",
                  "sc013_benchmark.py","sc013_benchmark_resources.py","sc013_audit_benchmark.py",
                  "sc013_parallel_resume.py")}}
    if request:
        # A proposal is not an authorization. Only a separately reviewed anchor
        # can enable the exact document; no ledger is created by this branch.
        report["authorization_template"]={"schema":1,"status":"APPROVED","scope":"SC-013",
            "manifest_sha256":manifest_identity(),"provenance_sha256":canonical_hash(provenance),
            "workers":WORKERS,"batch":BATCH}
        report["provenance"]=provenance
        report["authorization_granted"]=False
        return
    ledger=Ledger(base,run_id,provenance,mode=mode,approval=approval)
    if validation:
        reference=read_json(REFERENCE/"report.json")
        require(reference["status"]=="PASS" and reference["production_confirmations"]==0,
                "Accepted reference missing")
        reference_plans=read_json(REFERENCE/"serial_plans.json")
    def reference_result(lot):
        folder=REFERENCE/"g0_resume"/lot.id
        marker=read_json(folder/"confirmed.json")
        return restored_result(folder/marker["attempt"],lot)
    report["transactions"]=[]
    with ledger.writer():
        t=perf_counter()
        confirmed,pre,tail=ledger.chain(prepared.segments)
        report["initial_replay_seconds"]=perf_counter()-t
        completed=len(confirmed)
        require(completed<=limit,"Requested limit below confirmed prefix")
        count_field="confirmed_test_lots" if validation else "production_confirmations"
        report["initial_"+count_field]=completed
        report[count_field]=completed
        initial_completed=completed
        session_start=perf_counter()
        print(f"Lotes confirmados: {completed}/{limit} ({100*completed/limit:.1f}%)",flush=True)
        if completed<limit:
            with ProcessPoolExecutor(max_workers=WORKERS,mp_context=mp.get_context("spawn"),
                                     initializer=init_worker,initargs=(prepared,)) as pool:
                def compare(lot,items,record):
                    require(lot==MANIFEST[completed],"Unexpected lot")
                    if validation:
                        require(record==reference_plans[completed],"Unexpected reference plan")
                    ok,reason,_=feasible(resources(),WORKERS)
                    require(ok,f"Resource precheck: {reason}")
                    progress=Progress(f"{lot.id}: replicas retornadas",10)
                    start=perf_counter()
                    futures=[pool.submit(task,item) for item in items]
                    rows=[]
                    for future in as_completed(futures):
                        rows.append(future.result())
                        progress.update(len(rows))
                    phase["worker_wall_seconds"]=perf_counter()-start
                    start=perf_counter()
                    print(f"{lot.id}: validando comparacoes...",flush=True)
                    result=compare_lot(lot,rows,record,inputs.source,inputs.coverage,inputs.metrics,
                                       version="G0-final-driver-v1")
                    if validation and result["status"]=="PASS":
                        check_reports(same_as_baseline([result],[reference_result(lot)],[(lot,None,record)]))
                    phase["comparison_seconds"]=perf_counter()-start
                    print(f"{lot.id}: persistindo e verificando confirmacao...",flush=True)
                    return result
                while completed<limit:
                    lot=MANIFEST[completed]
                    phase={"lot":lot.id}
                    t=perf_counter()
                    _,record=plan_lot(lot,prepared.segments,pre)
                    phase["isolated_plan_seconds"]=perf_counter()-t
                    if validation:
                        require(record==reference_plans[completed],"Independent plan mismatch")
                    t=perf_counter()
                    result=ledger.run_next(prepared.segments,lambda plan,rep:(rep,plan),compare)
                    phase["transaction_seconds"]=perf_counter()-t
                    require(result["status"]=="PASS","Transaction failed")
                    t=perf_counter()
                    confirmed,pre,tail=ledger.chain(prepared.segments)
                    phase["post_transaction_replay_seconds"]=perf_counter()-t
                    require(len(confirmed)==completed+1,"Unexpected confirmation count")
                    attempt=confirmed[-1][1]
                    if validation:
                        check_reports(same_as_baseline([restored_result(attempt,lot)],
                                      [reference_result(lot)],[(lot,None,record)]))
                    phase["transaction_residual_seconds"]=phase["transaction_seconds"]-phase["worker_wall_seconds"]-phase["comparison_seconds"]
                    report["transactions"].append(phase)
                    completed+=1
                    report[count_field]=completed
                    elapsed=perf_counter()-session_start
                    eta=elapsed*(limit-completed)/(completed-initial_completed)
                    bar="#"*(24*completed//limit)+"-"*(24-24*completed//limit)
                    print(f"Lotes confirmados [{bar}] {completed}/{limit} {100*completed/limit:.1f}% elapsed={elapsed:.1f}s ETA={eta:.1f}s",flush=True)
        report.update(last_marker_sha256=tail,final_state_sha256=canonical_hash(pre))
        if validation:
            for lot,attempt,_ in confirmed:
                record=read_json(attempt/"plan.json")
                require(record==reference_plans[MANIFEST.index(lot)],"Persisted plan mismatch")
                check_reports(same_as_baseline([restored_result(attempt,lot)],
                              [reference_result(lot)],[(lot,None,record)]))
            report.update(confirmed_test_replicas=10*completed,persisted_equivalence_pass=True)
            if completed==2:
                require(report["final_state_sha256"]==reference["final_state_sha256"],"Final RNG mismatch")
        elif completed==len(MANIFEST):
            pg=Progress("Consolidacao: lotes auditados",len(MANIFEST))
            t=perf_counter()
            target,result=consolidate(ledger,prepared.segments,inputs.source,inputs.coverage,
                                      inputs.metrics,progress=pg.update)
            report.update(consolidation=str(target.relative_to(base)),
                          consolidation_status=result["status"],
                          consolidation_seconds=perf_counter()-t)
            require(result["status"]=="PASS","Global consolidation failed")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("validation","production","authorization-request"),required=True)
    parser.add_argument("--run-id",required=True)
    parser.add_argument("--limit",type=int)
    parser.add_argument("--approval",type=Path)
    args=parser.parse_args()
    request=args.mode=="authorization-request"
    mode="production" if request else args.mode
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,48}",args.run_id) is not None,"Invalid run ID")
    limit=args.limit if args.limit is not None else (2 if mode=="validation" else len(MANIFEST))
    require(1<=limit<=(2 if mode=="validation" else len(MANIFEST)),"Invalid lot limit")
    if args.mode=="production":
        require(APPROVED_AUTHORIZATION_SHA256 is not None,"Production blocked: G0 not accepted")
        require(args.approval is not None,"Authorization document required")
        require(sha256(args.approval)==APPROVED_AUTHORIZATION_SHA256,"Authorization identity mismatch")
    else:
        require(args.approval is None,"Approval not allowed in this mode")
    base=BASE/"fd"
    sessions=base/("authorization_requests" if request else "sessions_"+mode)/args.run_id
    sessions.mkdir(parents=True,exist_ok=True)
    dest=sessions/(uuid4().hex[:12]+".json")
    report={"status":"FAIL","scope":"authorization proposal only" if request else "SC-013 coordinator",
            "mode":args.mode,"production_confirmations":0,"started_utc":utc(),"run_id":args.run_id,"limit":limit}
    monitor=Monitor()
    t=perf_counter()
    try:
        with threadpool_limits(limits=1),monitor:
            pa.set_cpu_count(1);pa.set_io_thread_count(1)
            execute(base,args.run_id,limit,report,mode=mode,approval=args.approval,request=request)
        require(monitor.error is None and monitor.samples>0 and monitor.missed==0,"Resource monitor failed")
        report["status"]="PASS"
    except BaseException as exc:
        report.update(error=repr(exc),traceback=traceback.format_exc())
    report.update(memory=monitor.report(),wall_seconds=perf_counter()-t,finished_utc=utc())
    write_json(dest,report)
    print("Report:",dest)
    print("Status:",report["status"])
    print("SHA256:",sha256(dest))
    return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":
    mp.freeze_support()
    raise SystemExit(main())
