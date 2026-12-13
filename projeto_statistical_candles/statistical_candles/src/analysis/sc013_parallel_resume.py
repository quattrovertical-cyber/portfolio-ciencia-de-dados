"""G0 isolated interruption/retry test; no production confirmations."""
# Import benchmark first so thread limits precede numeric imports.
from sc013_benchmark import (init_worker, task, same_as_baseline, threadpool_limits,
                             pa, resources, feasible)
from sc013_benchmark_inputs import ROOT, load, prepare_batch, require
from sc013_integration import MANIFEST, plan_lot, compare_lot, evaluate_replica
from sc013_persistence import Sandbox, read_json, write_json, sha256, FILES
from sc013_audit_benchmark import Progress
from sc013_permutation import initial_rng, state_snapshot
from concurrent.futures import ProcessPoolExecutor, as_completed
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import multiprocessing as mp
import pandas as pd
import traceback

WORKERS=4
BATCH=2048

class SimulatedInterruption(Exception):
    pass

def pool_for(prepared):
    return ProcessPoolExecutor(max_workers=WORKERS,mp_context=mp.get_context("spawn"),
                               initializer=init_worker,initargs=(prepared,))

def check_reports(reports):
    require(all(r["status"]=="PASS" and not r.get("discrepancies") for r in reports),
            "Comparison discrepancies")

def confirmed(sandbox,lot):
    marker=read_json(sandbox.root/lot.id/"confirmed.json")
    attempt=sandbox.root/lot.id/marker["attempt"]
    return marker,attempt

def restored_result(attempt,lot):
    met=pd.read_csv(attempt/"metrics.csv",float_precision="round_trip")
    paired=pd.read_csv(attempt/"paired_counts.csv")
    keys=["block_size","replicate","scale","group","metric"]
    met=met.merge(paired,on=keys,validate="one_to_one",sort=False)
    require(len(met)==800,"Restored metrics count")
    return {"lot":lot.id,"coverage":pd.read_csv(attempt/"coverage.csv",float_precision="round_trip"),
            "metrics":met,"replica_evidence":read_json(attempt/"replica_evidence.json")}

def test(root,report):
    snapshot=resources()
    write_json(root/"resources.json",snapshot)
    ok,reason,_=feasible(snapshot,WORKERS)
    require(ok,f"Resource precheck: {reason}")
    print("Validando entradas CP-030 e preparando dados...",flush=True)
    inputs=load()
    serial=prepare_batch(inputs,4096)
    parallel=prepare_batch(inputs,BATCH)
    provenance={"mode":"synthetic","scope":"G0 parallel resume using CP-030 inputs in isolated test namespace",
                "workers":WORKERS,"batch":BATCH,"inputs":inputs.provenance,
                "executor_sha256":sha256(Path(__file__))}
    write_json(root/"design.json",{"lots":["L01","L02"],"interruption":"L02 after three returned futures",
               "workers":WORKERS,"batch":BATCH,"serial_batch":4096,"production_confirmations":0})
    lots=MANIFEST[:2]
    samples=[]; baseline=[]
    pre=state_snapshot(initial_rng())
    pg=Progress("Baseline serial: replicas",20)
    done=0
    for lot in lots:
        plans,record=plan_lot(lot,serial.segments,pre)
        rows=[]
        for rep,plan in plans:
            rows.append(evaluate_replica(serial,plan,rep))
            done+=1; pg.update(done)
        result=compare_lot(lot,rows,record,inputs.source,inputs.coverage,inputs.metrics,
                           version="G0-resume-v1")
        require(result["status"]=="PASS","Serial historical comparison")
        check_reports(result["reports"])
        baseline.append(result); samples.append((lot,plans,record))
        pre=record["post_state"]
    write_json(root/"serial_plans.json",[x[2] for x in samples])
    # Compare callback executes real parallel tasks after Sandbox has persisted the plan.
    # The serial evaluate callback merely collects descriptors; workers alone calculate.
    sandbox=Sandbox(root,"resume",provenance)
    def descriptor(plan,rep):
        return rep,plan
    def compare(interrupt=False):
        def callback(lot,items,manifest):
            require(manifest==samples[lots.index(lot)][2],"Plan differs from serial")
            pg=Progress(f"{lot.id}: replicas retornadas",10)
            rows=[]
            with pool_for(parallel) as pool:
                futures=[pool.submit(task,item) for item in items]
                for future in as_completed(futures):
                    row=future.result()
                    rows.append(row); pg.update(len(rows))
                    if interrupt and len(rows)==3:
                        # Preserve actual completed results' keys and evidence hashes.
                        write_json(root/"interrupted_partial.json",{
                            "lot":lot.id,"returned_replicas":[r["replicate"] for r in rows],
                            "plan_sha256":[r["plan_sha256"] for r in rows],
                            "pre_state_sha256":manifest["pre_state_sha256"]})
                        for f in futures: f.cancel()
                        print("\nInterrupcao simulada; aguardando encerramento dos workers.",flush=True)
                        raise SimulatedInterruption("L02 interrupted after three returned results")
            print(f"{lot.id}: validando resultados e persistindo tentativa...",flush=True)
            # Intentionally reverse by key to exercise order-independent consolidation.
            rows.sort(key=lambda x:x["replicate"],reverse=True)
            result=compare_lot(lot,rows,manifest,inputs.source,inputs.coverage,inputs.metrics,
                               version="G0-resume-v1")
            require(result["status"]=="PASS","Parallel historical comparison")
            check_reports(result["reports"])
            check_reports(same_as_baseline([result],[baseline[lots.index(lot)]],
                                          [samples[lots.index(lot)]]))
            return result
        return callback
    with sandbox.writer():
        require(sandbox.chain(parallel.segments)[0]==0,"Unexpected prefix")
        result=sandbox.run_next(parallel.segments,descriptor,compare())
        require(result["status"]=="PASS" and result["lot"]=="L01","L01 confirmation")
        prefix=sandbox.chain(parallel.segments)
        marker1,attempt1=confirmed(sandbox,lots[0])
        frozen={p.name:sha256(p) for p in attempt1.iterdir() if p.is_file()}
        frozen_marker=sha256(sandbox.root/"L01/confirmed.json")
        require(prefix[0]==1 and prefix[1]==samples[0][2]["post_state"],"L01 chain")
        try:
            sandbox.run_next(parallel.segments,descriptor,compare(interrupt=True))
        except SimulatedInterruption:
            pass
        else:
            raise ValueError("Interruption not raised")
        require(sandbox.chain(parallel.segments)==prefix,"Interrupted attempt advanced prefix")
        require(not (sandbox.root/"L02/confirmed.json").exists(),"Partial confirmation")
        attempts=list((sandbox.root/"L02").iterdir())
        require(len(attempts)==1 and attempts[0].is_dir(),"Interrupted attempt identity")
        failed=attempts[0]
        require(read_json(failed/"exception.json")["error_type"]=="SimulatedInterruption",
                "Unexpected interruption")
        failed_hashes={p.name:sha256(p) for p in failed.iterdir() if p.is_file()}
        require(read_json(failed/"plan.json")==samples[1][2],"Interrupted plan")
    # Fresh coordinator and fresh pool; recover only from persisted confirmed prefix.
    reopened=Sandbox(root,"resume",provenance)
    with reopened.writer():
        require(reopened.chain(parallel.segments)==prefix,"Reopened prefix mismatch")
        result=reopened.run_next(parallel.segments,descriptor,compare())
        require(result["status"]=="PASS" and result["lot"]=="L02","Retry confirmation")
        marker2,attempt2=confirmed(reopened,lots[1])
        require(attempt2!=failed,"Retry reused failed attempt")
        require(read_json(attempt2/"plan.json")==read_json(failed/"plan.json"),"Retry plan mismatch")
        require(reopened.chain(parallel.segments)[0:2]==(2,samples[1][2]["post_state"]),
                "Final chain")
        require(marker2["predecessor_sha256"]==frozen_marker,"Predecessor mismatch")
        require(sha256(reopened.root/"L01/confirmed.json")==frozen_marker,"L01 marker changed")
        require({p.name:sha256(p) for p in attempt1.iterdir() if p.is_file()}==frozen,"L01 changed")
        require({p.name:sha256(p) for p in failed.iterdir() if p.is_file()}==failed_hashes,
                "Failed evidence changed")
        require(len(list((reopened.root/"L02").iterdir()))==3,"Duplicate attempts/markers")
        pg=Progress("Validacao persistida: lotes",2)
        for i,lot in enumerate(lots):
            marker,attempt=confirmed(reopened,lot)
            check_reports(read_json(attempt/"comparison.json")["reports"])
            check_reports(same_as_baseline([restored_result(attempt,lot)],[baseline[i]],[samples[i]]))
            pg.update(i+1)
    report.update(status="PASS",workers=WORKERS,batch=BATCH,
                  serial_replicas=20,confirmed_test_lots=2,confirmed_test_replicas=20,
                  interrupted_returned_replicas=3,failed_attempt_preserved=True,
                  prefix_preserved=True,plan_replay_pass=True,serial_equivalence_pass=True,
                  persisted_equivalence_pass=True,production_confirmations=0,
                  interrupted_attempt=failed.name,retry_attempt=attempt2.name,
                  final_state_sha256=samples[1][2]["post_state_sha256"])

def main():
    started=datetime.now(timezone.utc)
    root=ROOT/"data/analysis/independent_reproduction/pr"/(
        started.strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True)
    report={"scope":"G0 controlled parallel interruption; no production","status":"FAIL",
            "started_utc":started.isoformat(),"production_confirmations":0}
    try:
        with threadpool_limits(limits=1):
            pa.set_cpu_count(1); pa.set_io_thread_count(1)
            test(root,report)
    except BaseException as exc:
        report.update(error=repr(exc),traceback=traceback.format_exc())
    report["finished_utc"]=datetime.now(timezone.utc).isoformat()
    write_json(root/"report.json",report)
    print("Report:",root/"report.json")
    print("Status:",report["status"])
    print("SHA256:",sha256(root/"report.json"))
    return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":
    mp.freeze_support()
    raise SystemExit(main())
