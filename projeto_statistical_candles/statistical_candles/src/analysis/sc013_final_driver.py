"""Definitive-ledger coordinator candidate; validation only, production closed."""
from sc013_benchmark import init_worker, task, threadpool_limits, pa, resources, feasible, same_as_baseline
from sc013_benchmark_resources import Monitor
from sc013_benchmark_inputs import ROOT, load, prepare_batch, require
from sc013_production_ledger import Ledger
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

BASE=ROOT/"data/analysis/independent_reproduction"
REFERENCE=BASE/"pr/20261213T171317Z_36b9b3f6"
WORKERS=4
BATCH=2048

def execute(base,run_id,limit,report):
    require(1<=limit<=2,"Validation limited to L01/L02")
    snapshot=resources()
    report["resources"]=snapshot
    ok,reason,_=feasible(snapshot,WORKERS)
    require(ok,f"Resource precheck: {reason}")
    print("Validando CP-030 e preparando dados...",flush=True)
    t=perf_counter()
    inputs=load()
    prepared=prepare_batch(inputs,BATCH)
    report["preparation_seconds"]=perf_counter()-t
    provenance={"mode":"validation","scope":"G0 final driver CP-030 validation",
                "workers":WORKERS,"batch":BATCH,"inputs":inputs.provenance,
                "code_sha256":{n:sha256(Path(__file__).with_name(n)) for n in
                 ("sc013_final_driver.py","sc013_production_ledger.py","sc013_consolidate.py",
                  "sc013_benchmark.py","sc013_benchmark_resources.py","sc013_audit_benchmark.py",
                  "sc013_parallel_resume.py")}}
    ledger=Ledger(base,run_id,provenance)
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
        report["initial_confirmed_test_lots"]=completed
        pg=Progress("Lotes de validacao confirmados",limit)
        pg.update(completed)
        if completed<limit:
            with ProcessPoolExecutor(max_workers=WORKERS,mp_context=mp.get_context("spawn"),
                                     initializer=init_worker,initargs=(prepared,)) as pool:
                def compare(lot,items,record):
                    require(lot==MANIFEST[completed] and record==reference_plans[completed],
                            "Unexpected lot or plan")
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
                    check_reports(result["reports"])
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
                    check_reports(same_as_baseline([restored_result(attempt,lot)],
                                  [reference_result(lot)],[(lot,None,record)]))
                    phase["transaction_residual_seconds"]=phase["transaction_seconds"]-phase["worker_wall_seconds"]-phase["comparison_seconds"]
                    report["transactions"].append(phase)
                    completed+=1
                    pg.update(completed)
        # Verify persisted equivalence for the entire prefix, including resumed lots.
        for lot,attempt,_ in confirmed:
            record=read_json(attempt/"plan.json")
            require(record==reference_plans[MANIFEST.index(lot)],"Persisted plan mismatch")
            check_reports(same_as_baseline([restored_result(attempt,lot)],
                          [reference_result(lot)],[(lot,None,record)]))
        report.update(confirmed_test_lots=completed,confirmed_test_replicas=10*completed,
                      last_marker_sha256=tail,final_state_sha256=canonical_hash(pre),
                      persisted_equivalence_pass=True)
        if completed==2:
            require(report["final_state_sha256"]==reference["final_state_sha256"],"Final RNG mismatch")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("validation","production"),required=True)
    parser.add_argument("--run-id",required=True)
    parser.add_argument("--limit",type=int,default=2)
    args=parser.parse_args()
    require(args.mode=="validation","Production blocked: G0 not accepted")
    require(1<=args.limit<=2,"Validation limited to L01/L02")
    import re
    require(re.fullmatch(r"[A-Za-z0-9_-]{1,48}",args.run_id) is not None,"Invalid run ID")
    base=BASE/"fd"
    sessions=base/"sessions"/args.run_id
    sessions.mkdir(parents=True,exist_ok=True)
    dest=sessions/(uuid4().hex[:12]+".json")
    report={"status":"FAIL","scope":"G0 final driver integration","mode":"validation",
            "production_confirmations":0,"started_utc":utc(),"run_id":args.run_id,"limit":args.limit}
    monitor=Monitor()
    t=perf_counter()
    try:
        with threadpool_limits(limits=1),monitor:
            pa.set_cpu_count(1);pa.set_io_thread_count(1)
            execute(base,args.run_id,args.limit,report)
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
