"""SC-013 candidate coordinator. Validation only until explicit G0 acceptance."""
from sc013_benchmark import init_worker, task, threadpool_limits, pa, resources, feasible
from sc013_benchmark_inputs import ROOT, load, prepare_batch, require
from sc013_driver_gate import authorize, open_validation
from sc013_integration import MANIFEST, compare_lot
from sc013_persistence import write_json, sha256
from sc013_audit_benchmark import Progress
from concurrent.futures import ProcessPoolExecutor, as_completed
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import argparse
import multiprocessing as mp
import traceback

WORKERS=4
BATCH=2048
VALIDATION_LIMIT=2

def run_validation(run_id, limit):
    authorize("validation")
    require(1<=limit<=VALIDATION_LIMIT,"Validation limited to L01/L02")
    print("Validando ambiente, recursos e entradas CP-030...",flush=True)
    snapshot=resources()
    ok,reason,_=feasible(snapshot,WORKERS)
    require(ok,f"Resource precheck: {reason}")
    inputs=load()
    prepared=prepare_batch(inputs,BATCH)
    provenance={"mode":"synthetic","scope":"G0 driver validation",
                "workers":WORKERS,"batch":BATCH,"inputs":inputs.provenance,
                "driver_sha256":sha256(Path(__file__)),
                "gate_sha256":sha256(Path(__file__).with_name("sc013_driver_gate.py")),
                "worker_sha256":sha256(Path(__file__).with_name("sc013_benchmark.py")),
                "progress_sha256":sha256(Path(__file__).with_name("sc013_audit_benchmark.py"))}
    ledger=open_validation(ROOT/"data/analysis/independent_reproduction/dv",run_id,provenance)
    with ledger.writer():
        attempt=ledger.root/("session_"+uuid4().hex[:12]+".json")
        report={"status":"FAIL","scope":"G0 driver validation","production_confirmations":0,
                "started_utc":datetime.now(timezone.utc).isoformat(),"resources":snapshot}
        try:
            completed,_,_=ledger.chain(prepared.segments)
            require(completed<=VALIDATION_LIMIT,"Invalid validation prefix")
            report["initial_confirmed_test_lots"]=completed
            pg=Progress("Lotes de teste confirmados",limit)
            pg.update(min(completed,limit))
            if completed<limit:
                with ProcessPoolExecutor(max_workers=WORKERS,mp_context=mp.get_context("spawn"),
                                         initializer=init_worker,initargs=(prepared,)) as pool:
                    def compare(lot,items,manifest):
                        require(lot==MANIFEST[completed],"Unexpected lot")
                        current=resources()
                        ok,reason,_=feasible(current,WORKERS)
                        # Resources now include allocated worker memory. The conservative
                        # precheck is retained rather than silently weakening it.
                        require(ok,f"Resource precheck: {reason}")
                        progress=Progress(f"{lot.id}: replicas retornadas",10)
                        futures=[pool.submit(task,item) for item in items]
                        rows=[]
                        for future in as_completed(futures):
                            rows.append(future.result())
                            progress.update(len(rows))
                        print(f"{lot.id}: comparando e persistindo...",flush=True)
                        return compare_lot(lot,rows,manifest,inputs.source,inputs.coverage,
                                           inputs.metrics,version="G0-driver-v1")
                    while completed<limit:
                        result=ledger.run_next(prepared.segments,lambda plan,rep:(rep,plan),compare)
                        require(result["status"]=="PASS","Lot comparison failed")
                        verified,_,_=ledger.chain(prepared.segments)
                        require(verified==completed+1,"Confirmation mismatch")
                        completed=verified
                        pg.update(completed)
            count,state,marker=ledger.chain(prepared.segments)
            require(count>=limit,"Incomplete validation prefix")
            report.update(status="PASS",confirmed_test_lots=count,
                          confirmed_test_replicas=10*count,final_state=state,
                          last_marker_sha256=marker)
        except BaseException as exc:
            report.update(error=repr(exc),traceback=traceback.format_exc())
        report["finished_utc"]=datetime.now(timezone.utc).isoformat()
        write_json(attempt,report)
        print("Report:",attempt)
        print("Status:",report["status"])
        print("SHA256:",sha256(attempt))
        return 0 if report["status"]=="PASS" else 1

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mode",choices=("validation","production"),required=True)
    parser.add_argument("--run-id",required=True)
    parser.add_argument("--limit",type=int,default=2)
    args=parser.parse_args()
    authorize(args.mode)
    with threadpool_limits(limits=1):
        pa.set_cpu_count(1);pa.set_io_thread_count(1)
        return run_validation(args.run_id,args.limit)

if __name__=="__main__":
    mp.freeze_support()
    raise SystemExit(main())
