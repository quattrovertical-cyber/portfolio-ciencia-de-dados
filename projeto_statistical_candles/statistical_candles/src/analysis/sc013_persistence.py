"""SC-013.G0 candidate persistence primitives; synthetic sandbox only.

No production execution or production confirmation is enabled here. A future
gate-authorized driver must validate CP-030, environment, configuration and
provenance before invoking any production workflow.
"""
from contextlib import contextmanager
from pathlib import Path
from datetime import datetime, timezone
from uuid import uuid4
import hashlib
import json
import os
import re
import traceback

from sc013_integration import MANIFEST, plan_lot
from sc013_permutation import canonical_hash, initial_rng, state_snapshot, restore_rng

FILES = ("plan.json", "coverage.csv", "metrics.csv", "paired_counts.csv",
         "comparison.json", "replica_evidence.json")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def utc():
    return datetime.now(timezone.utc).isoformat()


def write_new(path, data):
    """Exclusive publication via hard link; no overwrite, readback checked."""
    tmp = path.with_name(path.name + "." + uuid4().hex + ".tmp")
    with tmp.open("xb") as stream:
        stream.write(data)
        stream.flush()
        os.fsync(stream.fileno())
    os.link(tmp, path)
    require(path.read_bytes() == data, "Persisted bytes differ")
    tmp.unlink()


def write_json(path, value):
    data = (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=True,
                       allow_nan=False) + "\n").encode("utf-8")
    write_new(path, data)


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def csv_bytes(frame):
    # Round-trip precision, not historical 12-place formatting.
    return frame.to_csv(index=False, float_format="%.17g", lineterminator="\n").encode("utf-8")


class Sandbox:
    """Synthetic-test namespace with exclusive writer and contiguous commit chain."""

    def __init__(self, parent, run_id, provenance):
        require(re.fullmatch(r"[A-Za-z0-9_-]{1,80}", run_id) is not None, "Invalid run ID")
        require(provenance.get("mode") == "synthetic", "Production blocked by G0")
        self.root = Path(parent).resolve() / ("g0_synthetic_" + run_id)
        self.root.mkdir(parents=True, exist_ok=True)
        self.provenance = json.loads(json.dumps(provenance, allow_nan=False))
        self.provenance_hash = canonical_hash(self.provenance)
        self.locked = False

    @contextmanager
    def writer(self):
        require(not self.locked, "Reentrant writer")
        lock = self.root / "writer.lock"
        # A crashed writer leaves a lock. Never remove it automatically.
        with lock.open("x", encoding="utf-8") as stream:
            stream.write(json.dumps({"pid": os.getpid(), "started_utc": utc()}))
            stream.flush()
            os.fsync(stream.fileno())
        self.locked = True
        try:
            path = self.root / "provenance.json"
            if not path.exists():
                write_json(path, self.provenance)
            require(read_json(path) == self.provenance, "Provenance mismatch")
            yield self
        finally:
            self.locked = False
            lock.unlink()

    def _require_writer(self):
        require(self.locked, "Exclusive writer required")

    def chain(self, segments):
        """Verify every confirmed prefix, replaying plans from isolated states."""
        self._require_writer()
        pre = state_snapshot(initial_rng())
        predecessor = None
        seen_gap = False
        completed = 0
        for lot in MANIFEST:
            directory = self.root / lot.id
            marker = directory / "confirmed.json"
            if not marker.exists():
                seen_gap = True
                continue
            require(not seen_gap, "Noncontiguous confirmation chain")
            record = read_json(marker)
            require(record["lot"] == lot.id and record["mode"] == "synthetic",
                    "Invalid confirmation identity")
            require(record["provenance_sha256"] == self.provenance_hash
                    and record["predecessor_sha256"] == predecessor, "Chain identity mismatch")
            attempt_id = record["attempt"]
            require(re.fullmatch(r"[0-9a-f]{32}", attempt_id) is not None, "Invalid attempt ID")
            attempt = directory / attempt_id
            require(set(record["files"]) == set(FILES) | {"started.json", "result.json"},
                    "Incomplete artifact manifest")
            for name, expected in record["files"].items():
                require(sha256(attempt / name) == expected, f"Artifact mismatch: {lot.id}/{name}")
            started = read_json(attempt / "started.json")
            require(started["lot"] == lot.id and started["pre_state"] == pre
                    and started["provenance_sha256"] == self.provenance_hash
                    and started["predecessor_sha256"] == predecessor, "Attempt chain mismatch")
            result = read_json(attempt / "result.json")
            comparison = read_json(attempt / "comparison.json")
            require(result["status"] == "PASS" and comparison["status"] == "PASS"
                    and result["coverage_rows"] == 60 and result["metric_rows"] == 800,
                    "Nonpassing or incomplete confirmed attempt")
            _, expected_plan = plan_lot(lot, segments, pre)
            actual = read_json(attempt / "plan.json")
            require(actual == expected_plan, "RNG/plan replay mismatch")
            require(record["post_state_sha256"] == actual["post_state_sha256"], "Post-state mismatch")
            pre = state_snapshot(restore_rng(actual["post_state"]))
            predecessor = sha256(marker)
            completed += 1
        return completed, pre, predecessor

    def run_next(self, segments, evaluate, compare):
        """Execute ONE synthetic lot attempt via injected test callbacks.

        evaluate(plan, replica) and compare(lot, results, manifest) must follow
        the integration contracts. No scientific data loader is provided.
        """
        self._require_writer()
        completed, pre, predecessor = self.chain(segments)
        require(completed < len(MANIFEST), "Synthetic manifest complete")
        lot = MANIFEST[completed]
        directory = self.root / lot.id
        directory.mkdir(exist_ok=True)
        attempt_id = uuid4().hex
        attempt = directory / attempt_id
        attempt.mkdir()
        write_json(attempt / "started.json", {
            "mode": "synthetic", "lot": lot.id, "started_utc": utc(),
            "pre_state": pre, "pre_state_sha256": canonical_hash(pre),
            "predecessor_sha256": predecessor, "provenance_sha256": self.provenance_hash,
        })
        try:
            plans, manifest = plan_lot(lot, segments, pre)
            write_json(attempt / "plan.json", manifest)
            results = [evaluate(plan, rep) for rep, plan in plans]
            result = compare(lot, results, manifest)
            require(result["lot"] == lot.id and result["status"] in ("PASS", "FAIL"),
                    "Invalid comparison identity")
            cov, met = result["coverage"], result["metrics"]
            require(len(cov) == 60 and len(met) == 800, "Incomplete lot outputs")
            paired = met[["block_size", "replicate", "scale", "group", "metric",
                          "paired_valid_count"]]
            write_new(attempt / "coverage.csv", csv_bytes(cov))
            write_new(attempt / "metrics.csv", csv_bytes(met.drop(columns=["paired_valid_count"])))
            write_new(attempt / "paired_counts.csv", csv_bytes(paired))
            write_json(attempt / "comparison.json", {
                "status": result["status"], "reports": result["reports"],
            })
            write_json(attempt / "replica_evidence.json", result["replica_evidence"])
            write_json(attempt / "result.json", {
                "status": result["status"], "finished_utc": utc(),
                "coverage_rows": len(cov), "metric_rows": len(met),
            })
            if result["status"] != "PASS":
                return {"status": "FAIL", "lot": lot.id, "attempt": attempt_id}
            # Recheck the prefix immediately before publication.
            require(self.chain(segments) == (completed, pre, predecessor), "Chain changed")
            hashes = {name: sha256(attempt / name)
                      for name in (*FILES, "started.json", "result.json")}
            require(all(report["status"] == "PASS" and not report.get("discrepancies")
                        for report in result["reports"]), "Unresolved discrepancies")
            write_json(directory / "confirmed.json", {
                "mode": "synthetic", "lot": lot.id, "attempt": attempt_id,
                "provenance_sha256": self.provenance_hash, "predecessor_sha256": predecessor,
                "post_state_sha256": manifest["post_state_sha256"], "files": hashes,
                "confirmed_utc": utc(),
            })
            require(self.chain(segments)[0] == completed + 1, "Confirmation readback failed")
            return {"status": "PASS", "lot": lot.id, "attempt": attempt_id}
        except BaseException as exc:
            # A partial attempt is never deleted or silently reused.
            write_json(attempt / "exception.json", {
                "status": "FAIL", "finished_utc": utc(), "error_type": type(exc).__name__,
                "error": str(exc), "traceback": traceback.format_exc(),
            })
            raise
