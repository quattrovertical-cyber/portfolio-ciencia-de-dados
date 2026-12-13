"""Isolated G0 benchmark. Never writes production state or confirmations."""
import os
# Set before importing numeric libraries, including in spawned Windows workers.
for name in ("OMP_NUM_THREADS","OPENBLAS_NUM_THREADS","MKL_NUM_THREADS",
             "BLIS_NUM_THREADS","NUMEXPR_NUM_THREADS","VECLIB_MAXIMUM_THREADS"):
    os.environ[name]="1"
import hashlib
import multiprocessing as mp
from concurrent.futures import ProcessPoolExecutor
from datetime import datetime, timezone
from pathlib import Path
from statistics import median
from time import perf_counter
from uuid import uuid4
import traceback
import pandas as pd
import numpy as np
import pyarrow as pa
from threadpoolctl import threadpool_limits, threadpool_info
from sc013_benchmark_inputs import (ROOT,load,prepare_batch,sample_plans,design,
    BATCHES,WORKER_CANDIDATES,WARMUPS,MEASURED_REPEATS,require)
from sc013_benchmark_resources import resources,feasible,Monitor
from sc013_integration import evaluate_replica,compare_lot,digest_array
from sc013_compare import compare_tables, METRIC_KEYS
from sc013_persistence import write_json,write_new,csv_bytes,sha256
from sc013_permutation import canonical_hash

_WORK=None
_LIMIT=None

def init_worker(prepared):
    global _WORK,_LIMIT
    _LIMIT=threadpool_limits(limits=1)
    pa.set_cpu_count(1)
    pa.set_io_thread_count(1)
    for a in (prepared.deltas,prepared.valid,prepared.starts,*prepared.originals):
        a.flags.writeable=False
    _WORK=prepared

def task(item):
    rep,plan=item
    return evaluate_replica(_WORK,plan,rep)

def bundle(inputs,prepared,samples,pool):
    output=[]
    for lot,plans,record in samples:
        tasks=iter(plans)
        if pool is None:
            rows=[evaluate_replica(prepared,plan,rep) for rep,plan in tasks]
        else:
            # map at most one ten-replica lot at a time.
            rows=list(pool.map(task,tasks,chunksize=1))
        output.append(compare_lot(lot,rows,record,inputs.source,inputs.coverage,
                                  inputs.metrics,version="G0-benchmark-v1"))
    return output

def same_as_baseline(candidate,baseline,samples):
    """Compare exact evidence and paired counts; CP-034 tolerance for reals."""
    reports=[]
    for new,old,(lot,_,_) in zip(candidate,baseline,samples,strict=True):
        if new["lot"]!=old["lot"] or new["replica_evidence"]!=old["replica_evidence"]:
            reports.append({"status":"FAIL","lot":lot.id,"diagnosis":"exact replica evidence mismatch",
                            "expected":old["replica_evidence"],"obtained":new["replica_evidence"]})
        for kind in ("coverage","metrics"):
            a,b=new[kind],old[kind]
            if kind=="metrics":
                x=a.set_index(list(METRIC_KEYS))["paired_valid_count"].sort_index()
                y=b.set_index(list(METRIC_KEYS))["paired_valid_count"].sort_index()
                if not x.equals(y):
                    reports.append({"status":"FAIL","lot":lot.id,"diagnosis":"paired counts mismatch",
                                    "expected":y.reset_index().to_dict("records"),
                                    "obtained":x.reset_index().to_dict("records")})
                b=b.drop(columns=["paired_valid_count"])
            reports.append(compare_tables(a,b,kind=kind,block_size=lot.block_size,
                first=lot.first,last=lot.last,lot=lot.id,version="G0-serial-equivalence-v1"))
    return reports

def persist(directory,output,equivalence,measurement):
    for result in output:
        lot=directory/result["lot"]; lot.mkdir()
        write_new(lot/"coverage.csv",csv_bytes(result["coverage"]))
        write_new(lot/"metrics.csv",csv_bytes(result["metrics"]))
        write_json(lot/"comparison.json",{"status":result["status"],"reports":result["reports"]})
        write_json(lot/"replicas.json",result["replica_evidence"])
    write_json(directory/"equivalence.json",equivalence)
    write_json(directory/"measurement.json",measurement)
    hashes={str(p.relative_to(directory)).replace("\\","/"):sha256(p)
            for p in sorted(directory.rglob("*")) if p.is_file()}
    write_json(directory/"hashes.json",hashes)

def run_once(inputs,workers,batch,expected_plans,directory,baseline):
    directory.mkdir()
    start=perf_counter()
    with Monitor() as monitor:
        prepared=prepare_batch(inputs,batch)
        samples=sample_plans(prepared)
        require([r for _,_,r in samples]==expected_plans,"RNG manifest changed")
        preparation=perf_counter()-start
        t=perf_counter()
        if workers==1:
            output=bundle(inputs,prepared,samples,None)
        else:
            with ProcessPoolExecutor(max_workers=workers,mp_context=mp.get_context("spawn"),
                                     initializer=init_worker,initargs=(prepared,)) as pool:
                output=bundle(inputs,prepared,samples,pool)
        computation=perf_counter()-t
        equivalence=[] if baseline is None else same_as_baseline(output,baseline,samples)
        elapsed=perf_counter()-start
    memory=monitor.report()
    scientific=all(x["status"]=="PASS" for x in output)
    equivalent=all(x["status"]=="PASS" for x in equivalence)
    instrument_ok=(memory["monitor_error"] is None and memory["samples"]>0
                   and (workers==1 or memory["max_observed_children"]>=workers))
    measurement={"workers":workers,"batch":batch,"preparation_seconds":preparation,
        "calculation_communication_consolidation_seconds":computation,
        "wall_seconds":elapsed,"replicas":50,"replicas_per_second":50/elapsed,
        "windows_per_second":50*91313*5/elapsed,"memory":memory,
        "historical_comparison_pass":scientific,"serial_equivalence_pass":equivalent,
        "instrumentation_pass":instrument_ok,
        "status":"PASS" if scientific and equivalent and instrument_ok else "FAIL"}
    t=perf_counter()
    persist(directory,output,equivalence,measurement)
    write_json(directory/"io_time.json",{"persistence_seconds":perf_counter()-t,
                 "wall_plus_persistence_seconds":elapsed+perf_counter()-t})
    return output,measurement

def main():
    started=datetime.now(timezone.utc)
    root=ROOT/"data/analysis/independent_reproduction/bm"/(
        started.strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True)
    report={"scope":"G0 benchmark only","status":"FAIL","production_confirmations":0,
            "replicas_executed_production":0,"started_utc":started.isoformat(),
            "configurations":[]}
    try:
        with threadpool_limits(limits=1):
            pa.set_cpu_count(1); pa.set_io_thread_count(1)
            t=perf_counter()
            snapshot=resources()
            configurations=[]
            for workers in WORKER_CANDIDATES:
                for batch in BATCHES:
                    ok,reason,estimate=feasible(snapshot,workers)
                    configurations.append({"id":f"w{workers}b{batch}","workers":workers,
                        "batch":batch,"eligible":ok,"exclusion_reason":reason,
                        "estimated_memory_bytes":estimate})
            write_json(root/"resources.json",snapshot)
            write_json(root/"configurations.json",configurations)
            require(configurations[0]["eligible"],"Baseline resources insufficient")
            inputs=load()
            initial=prepare_batch(inputs,4096)
            samples=sample_plans(initial)
            manifests=[r for _,_,r in samples]
            del initial,samples
            provenance=dict(inputs.provenance)
            for name in ("sc013_benchmark.py","sc013_benchmark_resources.py"):
                provenance["code_sha256"][name]=hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
            write_json(root/"design.json",design())
            write_json(root/"provenance.json",provenance)
            write_json(root/"plans.json",manifests)
            report["initial_validation_and_planning_seconds"]=perf_counter()-t
            report["threadpools"]=threadpool_info()
            baseline=None
            for config in configurations:
                row=dict(config); row["measurements"]=[]
                report["configurations"].append(row)
                if not config["eligible"]:
                    row["status"]="EXCLUDED"; continue
                folder=root/config["id"]; folder.mkdir()
                for i in range(WARMUPS+MEASURED_REPEATS):
                    phase="warmup" if i<WARMUPS else f"m{i-WARMUPS+1}"
                    try:
                        current=resources()
                        ok,reason,_=feasible(current,config["workers"])
                        require(ok,f"Resource precheck: {reason}")
                        output,measurement=run_once(inputs,config["workers"],config["batch"],
                            manifests,folder/phase,baseline)
                        if baseline is None:
                            require(measurement["status"]=="PASS","Serial baseline failed")
                            baseline=output
                        row["measurements"].append({"phase":phase,**measurement})
                        require(measurement["status"]=="PASS","Measurement failed")
                    except Exception as exc:
                        row["status"]="FAIL"
                        write_json(folder/("error_"+phase+".json"),{"error":repr(exc),
                            "traceback":traceback.format_exc()})
                        if config==configurations[0]:
                            raise
                        break
                else:
                    row["status"]="PASS"
                    measured=[m for m in row["measurements"] if m["phase"]!="warmup"]
                    row["median_wall_seconds"]=median(m["wall_seconds"] for m in measured)
                    row["min_wall_seconds"]=min(m["wall_seconds"] for m in measured)
                    row["max_wall_seconds"]=max(m["wall_seconds"] for m in measured)
                    row["peak_sampled_rss_bytes"]=max(m["memory"]["peak_sampled_rss_bytes"] for m in measured)
                    row["peak_sampled_private_bytes"]=max(m["memory"]["peak_sampled_private_bytes"] for m in measured)
                write_json(folder/"summary.json",row)
            base=report["configurations"][0]
            require(base["status"]=="PASS","Baseline not accepted")
            for row in report["configurations"]:
                if row["status"]=="PASS":
                    row["speedup"]=base["median_wall_seconds"]/row["median_wall_seconds"]
                    row["efficiency"]=row["speedup"]/row["workers"]
                    row["consistent_gain"]=(row["max_wall_seconds"]<base["min_wall_seconds"]
                                             and row["id"]!=base["id"])
            report["status"]="PASS" if all(row["status"] in ("PASS","EXCLUDED")
                                             for row in report["configurations"]) else "REVIEW"
            report["configuration_selection"]="PENDING_REVIEW"
    except BaseException as exc:
        report["error"]=repr(exc)
        report["traceback"]=traceback.format_exc()
    report["finished_utc"]=datetime.now(timezone.utc).isoformat()
    write_json(root/"report.json",report)
    print("Report:",root/"report.json")
    print("Status:",report["status"])
    print("SHA256:",sha256(root/"report.json"))
    return 0 if report["status"]=="PASS" else 1

if __name__=="__main__":
    mp.freeze_support()
    raise SystemExit(main())
