"""Versioned ledger candidate: production remains disabled in this revision.

The test namespace exercises production-format transactions but cannot issue
production markers. No CLI or production entry point is provided.
"""
from contextlib import contextmanager
from pathlib import Path
from uuid import uuid4
import json
import os
import re
import traceback

from sc013_integration import MANIFEST, plan_lot
from sc013_permutation import canonical_hash, initial_rng, state_snapshot, restore_rng
from sc013_persistence import FILES, require, sha256, utc, write_json, write_new, read_json, csv_bytes

SCHEMA=1
# A future reviewed code revision must bind the exact accepted authorization
# document hash. A local JSON flag or command-line option cannot enable this.
from sc013_release_anchor import APPROVED_AUTHORIZATION_SHA256

def manifest_identity():
    return canonical_hash([{"lot":l.id,"block_size":l.block_size,
                            "first":l.first,"last":l.last} for l in MANIFEST])

def authorization(path, provenance):
    require(APPROVED_AUTHORIZATION_SHA256 is not None,"Production blocked: G0 not accepted")
    require(path is not None,"Authorization document required")
    require(sha256(path)==APPROVED_AUTHORIZATION_SHA256,"Authorization identity mismatch")
    record=read_json(path)
    require(record=={"schema":SCHEMA,"status":"APPROVED","scope":"SC-013",
                     "manifest_sha256":manifest_identity(),
                     "provenance_sha256":canonical_hash(provenance),
                     "workers":4,"batch":2048},"Authorization content mismatch")
    return APPROVED_AUTHORIZATION_SHA256

class Ledger:
    def __init__(self, base, run_id, provenance, *, mode="validation", approval=None):
        require(mode in ("validation","production"),"Unknown ledger mode")
        require(re.fullmatch(r"[A-Za-z0-9_-]{1,48}",run_id) is not None,"Invalid run ID")
        require(provenance.get("mode")==mode,"Provenance mode mismatch")
        require(provenance.get("workers")==4 and provenance.get("batch")==2048,
                "Configuration mismatch")
        require(mode!="production" or provenance.get("run_id")==run_id,"Authorized run identity mismatch")
        auth=authorization(approval,provenance) if mode=="production" else None
        require(mode!="validation" or approval is None,"Approval not allowed in validation")
        self.mode=mode
        self.root=Path(base).resolve()/("production" if mode=="production" else "ledger_validation")/run_id
        self.identity={"schema":SCHEMA,"mode":mode,"manifest_sha256":manifest_identity(),
                       "authorization_sha256":auth,"provenance":json.loads(json.dumps(provenance,allow_nan=False))}
        self.identity_hash=canonical_hash(self.identity)
        self.approval=approval
        self.locked=False

    def _gate(self):
        if self.mode=="production":
            require(authorization(self.approval,self.identity["provenance"])==
                    self.identity["authorization_sha256"],"Authorization changed")

    @contextmanager
    def writer(self):
        self._gate()
        require(not self.locked,"Reentrant writer")
        self.root.mkdir(parents=True,exist_ok=True)
        lock=self.root/"writer.lock"
        with lock.open("x",encoding="utf-8") as f:
            f.write(json.dumps({"pid":os.getpid(),"started_utc":utc()}))
            f.flush()
            os.fsync(f.fileno())
        self.locked=True
        try:
            path=self.root/"identity.json"
            if not path.exists(): write_json(path,self.identity)
            require(read_json(path)==self.identity,"Ledger identity mismatch")
            yield self
        finally:
            self.locked=False
            lock.unlink()

    def _check(self):
        require(self.locked,"Writer required")
        self._gate()
        require(read_json(self.root/"identity.json")==self.identity,"Ledger identity changed")

    def chain(self,segments):
        self._check()
        pre=state_snapshot(initial_rng())
        predecessor=None
        confirmed=[]
        gap=False
        expected_ids={l.id for l in MANIFEST}
        for path in self.root.iterdir():
            if path.is_dir(): require(path.name in expected_ids,"Unexpected ledger directory")
        for lot in MANIFEST:
            marker=self.root/lot.id/"confirmed.json"
            if not marker.exists():
                gap=True
                continue
            require(not gap,"Noncontiguous confirmation chain")
            m=read_json(marker)
            require(m["schema"]==SCHEMA and m["mode"]==self.mode and m["lot"]==lot.id
                    and m["identity_sha256"]==self.identity_hash
                    and m["predecessor_sha256"]==predecessor,"Marker identity mismatch")
            require(re.fullmatch(r"[0-9a-f]{12}",m["attempt"]) is not None,"Invalid attempt")
            attempt=marker.parent/m["attempt"]
            require(set(m["files"])==set(FILES)|{"started.json","result.json"},"Artifact manifest")
            for name,h in m["files"].items():
                require(sha256(attempt/name)==h,f"Artifact mismatch {lot.id}/{name}")
            started=read_json(attempt/"started.json")
            require(started["mode"]==self.mode and started["lot"]==lot.id
                    and started["identity_sha256"]==self.identity_hash
                    and started["predecessor_sha256"]==predecessor
                    and started["pre_state"]==pre
                    and started["pre_state_sha256"]==canonical_hash(pre),"Attempt identity")
            result=read_json(attempt/"result.json")
            comparison=read_json(attempt/"comparison.json")
            require(result["status"]==comparison["status"]=="PASS"
                    and result["coverage_rows"]==60 and result["metric_rows"]==800
                    and len(comparison["reports"])==12
                    and all(r["status"]=="PASS" and not r.get("discrepancies")
                            for r in comparison["reports"]),"Invalid comparison")
            _,plan=plan_lot(lot,segments,pre)
            require(read_json(attempt/"plan.json")==plan
                    and m["post_state_sha256"]==plan["post_state_sha256"],"RNG replay mismatch")
            pre=state_snapshot(restore_rng(plan["post_state"]))
            predecessor=sha256(marker)
            confirmed.append((lot,attempt,predecessor))
        return tuple(confirmed),pre,predecessor

    def run_next(self,segments,evaluate,compare):
        confirmed,pre,predecessor=self.chain(segments)
        require(len(confirmed)<len(MANIFEST),"Manifest complete")
        lot=MANIFEST[len(confirmed)]
        folder=self.root/lot.id
        folder.mkdir(exist_ok=True)
        attempt=folder/uuid4().hex[:12]
        attempt.mkdir()
        write_json(attempt/"started.json",{"schema":SCHEMA,"mode":self.mode,"lot":lot.id,
                   "identity_sha256":self.identity_hash,"predecessor_sha256":predecessor,
                   "pre_state":pre,"pre_state_sha256":canonical_hash(pre),"started_utc":utc()})
        try:
            plans,record=plan_lot(lot,segments,pre)
            write_json(attempt/"plan.json",record)
            result=compare(lot,[evaluate(plan,rep) for rep,plan in plans],record)
            require(result["lot"]==lot.id and result["status"] in ("PASS","FAIL"),"Result identity")
            cov,met=result["coverage"],result["metrics"]
            require(len(cov)==60 and len(met)==800,"Incomplete lot")
            keys=["block_size","replicate","scale","group","metric"]
            write_new(attempt/"coverage.csv",csv_bytes(cov))
            write_new(attempt/"metrics.csv",csv_bytes(met.drop(columns=["paired_valid_count"])))
            write_new(attempt/"paired_counts.csv",csv_bytes(met[keys+["paired_valid_count"]]))
            write_json(attempt/"comparison.json",{"status":result["status"],"reports":result["reports"]})
            write_json(attempt/"replica_evidence.json",result["replica_evidence"])
            write_json(attempt/"result.json",{"status":result["status"],"coverage_rows":len(cov),
                       "metric_rows":len(met),"finished_utc":utc()})
            if result["status"]!="PASS": return {"status":"FAIL","lot":lot.id,"attempt":attempt.name}
            require(len(result["reports"])==12 and all(r["status"]=="PASS" and not r.get("discrepancies")
                    for r in result["reports"]),"Unresolved discrepancies")
            require(self.chain(segments)==(confirmed,pre,predecessor),"Prefix changed")
            hashes={name:sha256(attempt/name) for name in (*FILES,"started.json","result.json")}
            write_json(folder/"confirmed.json",{"schema":SCHEMA,"mode":self.mode,"lot":lot.id,
                       "identity_sha256":self.identity_hash,"predecessor_sha256":predecessor,
                       "attempt":attempt.name,"files":hashes,"post_state_sha256":record["post_state_sha256"],
                       "confirmed_utc":utc()})
            require(len(self.chain(segments)[0])==len(confirmed)+1,"Confirmation readback")
            return {"status":"PASS","lot":lot.id,"attempt":attempt.name}
        except BaseException as exc:
            write_json(attempt/"exception.json",{"status":"FAIL","error_type":type(exc).__name__,
                       "error":str(exc),"traceback":traceback.format_exc(),"finished_utc":utc()})
            raise
