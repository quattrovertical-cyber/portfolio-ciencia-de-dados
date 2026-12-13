"""Read-only audit of the frozen benchmark, without evaluating any replica."""
import hashlib
import json
import math
import re
import sys
from pathlib import Path
from datetime import datetime,timezone
from statistics import median
from time import monotonic
from uuid import uuid4
import traceback
import pandas as pd
import numpy as np
from sc013_benchmark_inputs import ROOT,load,prepare_batch,sample_plans,design
from sc013_integration import MANIFEST
from sc013_compare import compare_tables,compare_metadata,META,METRIC_KEYS
from sc013_persistence import write_json
from sc013_permutation import canonical_hash

RUN="20261213T164926Z_905546af"
HEX=re.compile(r"[0-9a-f]{64}")
LOTS={l.id:l for l in MANIFEST if l.id in ("L01","L21","L41","L61","L81")}
CONFIGS=[f"w{w}b{b}" for w in (1,2,4) for b in (4096,2048)]
PHASES=("warmup","m1","m2","m3")
LOT_FILES=("coverage.csv","metrics.csv","comparison.json","replicas.json")
TOP_FILES={"resources.json","configurations.json","design.json","provenance.json","plans.json","report.json"}

class Progress:
    def __init__(self,label,total):
        self.label=label; self.total=total; self.start=monotonic(); self.last=0
        self.update(0)
    def update(self,n):
        now=monotonic()
        if n not in (0,self.total) and now-self.last<.5:
            return
        self.last=now
        elapsed=now-self.start
        eta=f"{elapsed*(self.total-n)/n:.1f}s" if n else "--"
        bars=int(24*n/self.total)
        msg=f"{self.label} [{'#'*bars}{'-'*(24-bars)}] {n}/{self.total} {100*n/self.total:.1f}% elapsed={elapsed:.1f}s ETA={eta}"
        print(("\r" if sys.stderr.isatty() else "")+msg,
              end="" if sys.stderr.isatty() and n<self.total else "\n",file=sys.stderr,flush=True)

def require(ok,msg):
    if not ok: raise ValueError(msg)

def read(path):
    return json.loads(path.read_text(encoding="utf-8"))

def sha(data):
    return hashlib.sha256(data).hexdigest()

def same_number(a,b):
    return math.isclose(a,b,rel_tol=1e-12,abs_tol=1e-12)

def check_report(r):
    require(r["status"]=="PASS" and not r.get("discrepancies"),"Comparison not clean")
    for s in r.get("statistics",[]):
        require(s["mask_mismatches"]==s["out_of_tolerance"]==0
                and s["max_normalized_error"] is not None
                and 0<=s["max_normalized_error"]<=1,"Comparison statistics")

def audit(root,out):
    expected=set(TOP_FILES)
    for c in CONFIGS:
        expected.add(f"{c}/summary.json")
        for phase in PHASES:
            prefix=f"{c}/{phase}/"
            expected.update(prefix+x for x in ("equivalence.json","measurement.json","hashes.json","io_time.json"))
            expected.update(prefix+l+"/"+x for l in LOTS for x in LOT_FILES)
    require(len(expected)==588,"Internal inventory error")
    actual={p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file()}
    require(actual==expected,f"Inventory mismatch: missing={sorted(expected-actual)}, extra={sorted(actual-expected)}")
    require(not any(p.is_symlink() for p in root.rglob("*")),"Unexpected symlink")
    hashes={}; canonical={}; pg=Progress("Inventario e hashes",588)
    for i,name in enumerate(sorted(expected),1):
        data=(root/name).read_bytes()
        hashes[name]=sha(data)
        canonical[name]=sha(data.replace(b"\r\n",b"\n"))
        pg.update(i)
    modes={"exact":0,"CRLF_to_LF":0}
    for c in CONFIGS:
        for phase in PHASES:
            prefix=f"{c}/{phase}/"
            manifest=read(root/prefix/"hashes.json")
            required={l+"/"+x for l in LOTS for x in LOT_FILES}|{"equivalence.json","measurement.json"}
            require(set(manifest)==required,"Incomplete hash manifest "+prefix)
            for name,value in manifest.items():
                key=prefix+name
                if hashes[key]==value: modes["exact"]+=1
                elif canonical[key]==value: modes["CRLF_to_LF"]+=1
                else: raise ValueError("Persisted hash mismatch "+key)
    out["inventory_count"]=len(actual); out["original_hash_matches"]=modes
    out["observed_sha256"]=hashes
    print("Validando entradas CP-030 e reconstituindo planos (sem replicas)...",flush=True)
    inputs=load()
    provenance=read(root/"provenance.json")
    for field in ("environment","cp030_blobs","blob_modes","deltas_sha256","valid_sha256","starts_sha256"):
        require(inputs.provenance[field]==provenance[field],"Provenance mismatch "+field)
    for name,h in provenance["code_sha256"].items():
        require(Path(name).name==name,"Invalid code name")
        data=Path(__file__).with_name(name).read_bytes()
        require(h in (sha(data),sha(data.replace(b"\r\n",b"\n").replace(b"\n",b"\r\n"))),"Code mismatch "+name)
    require(read(root/"design.json")==design(),"Design changed")
    samples=sample_plans(prepare_batch(inputs,4096))
    plans=read(root/"plans.json")
    require(plans==[record for _,_,record in samples],"RNG replay mismatch")
    plan_by_id={r["lot"]:r for r in plans}
    report=read(root/"report.json")
    require(report["status"]=="PASS" and report["production_confirmations"]==0
            and report["replicas_executed_production"]==0,"Benchmark report status")
    require([c["id"] for c in report["configurations"]]==CONFIGS,"Configuration universe")
    require([c["id"] for c in read(root/"configurations.json") if c["eligible"]]==CONFIGS,"Eligibility mismatch")
    base={}; total_cov=total_met=0; pg=Progress("Auditoria de lotes",120)
    for ci,c in enumerate(report["configurations"]):
        require(c["status"]=="PASS","Configuration status")
        summary=read(root/c["id"]/"summary.json")
        for key,value in summary.items():
            require(c[key]==value,"Summary mismatch "+key)
        require([m["phase"] for m in c["measurements"]]==list(PHASES),"Phase order")
        for pi,m in enumerate(c["measurements"]):
            folder=root/c["id"]/m["phase"]
            observed=read(folder/"measurement.json")
            require(observed=={k:v for k,v in m.items() if k!="phase"},"Measurement mismatch")
            require(m["status"]=="PASS" and all(m[k] for k in ("historical_comparison_pass","serial_equivalence_pass","instrumentation_pass")),"Measurement status")
            mem=m["memory"]
            require(mem["missed_process_samples"]==0 and mem["monitor_error"] is None and mem["samples"]>0
                    and mem["max_observed_children"]==(c["workers"] if c["workers"]>1 else 0),"Memory monitor")
            require(m["replicas"]==50 and m["wall_seconds"]>0 and same_number(m["replicas_per_second"],50/m["wall_seconds"]),"Throughput")
            eq=read(folder/"equivalence.json")
            require(len(eq)==(0 if ci==pi==0 else 10),"Equivalence report count")
            for item in eq: check_report(item)
            for li,(id,lot) in enumerate(LOTS.items()):
                path=folder/id
                cov=pd.read_csv(path/"coverage.csv",float_precision="round_trip")
                met=pd.read_csv(path/"metrics.csv",float_precision="round_trip")
                require((len(cov),len(met))==(60,800),"Lot row count")
                total_cov+=len(cov); total_met+=len(met)
                comp=read(path/"comparison.json")
                require(comp["status"]=="PASS" and len(comp["reports"])==12,"Comparison count")
                for item in comp["reports"]: check_report(item)
                evidence=read(path/"replicas.json")
                require([e["replicate"] for e in evidence]==list(range(lot.first,lot.last+1)),"Replica order")
                require([{"replicate":e["replicate"],"sha256":e["plan_sha256"]} for e in evidence]==plan_by_id[id]["plan_hashes"],"Plan hash mismatch")
                for e in evidence:
                    require(e["block_size"]==lot.block_size,"Replica block")
                    require([x["scale"] for x in e["masks"]]==["M5","M15","M30","M60","M120"],"Mask scales")
                    for h in [e[k] for k in ("boundaries_sha256","synthetic_sha256","all_clean_sha256")]+[v for x in e["masks"] for k,v in x.items() if k.endswith("_sha256")]:
                        require(HEX.fullmatch(h),"Invalid evidence hash")
                    src=inputs.source.loc[(inputs.source.block_size==lot.block_size)&(inputs.source.replicate==e["replicate"]),list(META)]
                    require(len(src)==40 and len(src.drop_duplicates())==1,"Source metadata")
                    check_report(compare_metadata(e["metadata"],src.iloc[0].to_dict(),block_size=lot.block_size,replicate=e["replicate"],lot=id,version="audit"))
                for kind,frame,ref in (("coverage",cov,inputs.coverage),("metrics",met,inputs.metrics)):
                    selected=ref.loc[(ref.block_size==lot.block_size)&ref.replicate.between(lot.first,lot.last)]
                    check_report(compare_tables(frame,selected,kind=kind,block_size=lot.block_size,first=lot.first,last=lot.last,lot=id,version="audit"))
                require((cov.window_count==91313).all() and (cov.clean_windows+cov.contaminated_windows==cov.window_count).all(),"Coverage closure")
                grouped=cov.set_index(["block_size","replicate","scale"])
                for group,col in (("clean","clean_windows"),("contaminated","contaminated_windows")):
                    subset=met.loc[met.group==group]
                    expected_counts=grouped[col].reindex(pd.MultiIndex.from_frame(subset[["block_size","replicate","scale"]])).to_numpy()
                    require(np.array_equal(subset.window_count.to_numpy(),expected_counts),"Group counts")
                if ci==pi==0: base[id]=(cov,met,evidence)
                else:
                    bc,bm,be=base[id]
                    require(evidence==be,"Exact evidence mismatch")
                    require(met.set_index(list(METRIC_KEYS)).paired_valid_count.sort_index().equals(bm.set_index(list(METRIC_KEYS)).paired_valid_count.sort_index()),"Paired counts mismatch")
                    for kind,frame,ref in (("coverage",cov,bc),("metrics",met,bm.drop(columns="paired_valid_count"))):
                        check_report(compare_tables(frame,ref,kind=kind,block_size=lot.block_size,first=lot.first,last=lot.last,lot=id,version="audit-baseline"))
                pg.update(ci*20+pi*5+li+1)
        times=[m["wall_seconds"] for m in c["measurements"][1:]]
        require(all(same_number(c[k],v) for k,v in (("median_wall_seconds",median(times)),("min_wall_seconds",min(times)),("max_wall_seconds",max(times)))),"Timing summaries")
        baseline=report["configurations"][0]
        speed=baseline["median_wall_seconds"]/median(times)
        require(same_number(c["speedup"],speed) and same_number(c["efficiency"],speed/c["workers"]),"Speedup or efficiency")
        require(c["consistent_gain"]==(ci!=0 and max(times)<baseline["min_wall_seconds"]),"Gain criterion")
    require((total_cov,total_met)==(7200,96000),"Global row totals")
    out.update(status="PASS",coverage_rows=total_cov,metric_rows=total_met,
               lot_evaluations=120,measurements=24,plans_replayed=5,
               candidate="w4b2048",production_confirmations=0)

def main():
    started=datetime.now(timezone.utc)
    source=ROOT/"data/analysis/independent_reproduction/bm"/RUN
    dest=ROOT/"data/analysis/independent_reproduction/ba"/(started.strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    dest.mkdir(parents=True)
    out={"scope":"G0 artifact audit; no replica evaluation","source":RUN,"status":"FAIL",
         "started_utc":started.isoformat(),"production_confirmations":0,
         "auditor_sha256":sha(Path(__file__).read_bytes())}
    try: audit(source,out)
    except BaseException as exc:
        out.update(error=repr(exc),traceback=traceback.format_exc())
    out["finished_utc"]=datetime.now(timezone.utc).isoformat()
    write_json(dest/"report.json",out)
    print("Report:",dest/"report.json")
    print("Status:",out["status"])
    print("SHA256:",sha((dest/"report.json").read_bytes()))
    return 0 if out["status"]=="PASS" else 1

if __name__=="__main__":
    raise SystemExit(main())
