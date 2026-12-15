"""Temporary authorized CPU extension for one existing PRED-05 campaign."""
import argparse
from contextlib import contextmanager
from pathlib import Path
import hashlib
import time

import pyarrow as pa
import pyarrow.parquet as pq
import campaign_executor as original

RID = "PRED05_WFA_20261215_02"
ATTEMPT = "attempt_e71e91ce808f4886891bd7a75dfdd0ac"
SOURCE_BLOB = "5418714b9d022a0d26edbb1532cedb92889af8d8"
OLD, NEW = 129600.0, 151200.0
OLD_WORKERS, NEW_WORKERS = 6, 8
EXPECTED = dict(status="BUDGET_STOP", error="", confirmed=798,
                cpu_seconds=128975.953125, elapsed_seconds=31685.17511390001)
ROOT = original.DATA / "pred05_1_market_campaign" / RID
require = original.require


@contextmanager
def extension():
    """Keep original identity and use new ceiling only for resource admission."""
    old_identity = original.production_identity
    old_admission = original.budget_allows
    require(original.CPU_BUDGET == OLD and original.WORKERS == OLD_WORKERS,
            "Unexpected original budget or workers")
    def preserved_identity():
        original.CPU_BUDGET = OLD
        try:
            return old_identity()
        finally:
            original.CPU_BUDGET = NEW
    def extended_admission(spent, batch, free):
        return old_admission(spent, batch, free, limit=NEW)
    original.production_identity = preserved_identity
    original.budget_allows = extended_admission
    original.CPU_BUDGET = NEW
    original.WORKERS = NEW_WORKERS
    try:
        yield
    finally:
        original.CPU_BUDGET = OLD
        original.WORKERS = OLD_WORKERS
        original.production_identity = old_identity
        original.budget_allows = old_admission


def verify_source():
    data = Path(original.__file__).read_bytes()
    def blob(b):
        return hashlib.sha1(("blob " + str(len(b)) + "\0").encode() + b).hexdigest()
    require(SOURCE_BLOB in (blob(data), blob(data.replace(b"\r\n", b"\n"))),
            "Canonical executor source changed")


def fixture():
    """Test the actual adapter without market reads or fits."""
    started = time.perf_counter()
    verify_source()
    calls = []
    identity = original.production_identity
    admission = original.budget_allows
    def fake_identity():
        calls.append(original.CPU_BUDGET)
        return "unchanged", "digest"
    original.production_identity = fake_identity
    checks = []
    def passed(name):
        checks.append(dict(check=name, status="PASS"))
        original.progress("Fixture extensao CPU", len(checks), 7, started)
    try:
        batch = [dict(is_origins=23661)]
        free = original.DISK_PROXY
        require(not admission(OLD, batch, free), "Original ceiling")
        passed("original_ceiling")
        with extension():
            require(original.production_identity() == ("unchanged", "digest")
                    and calls == [OLD] and original.CPU_BUDGET == NEW,
                    "Original identity not preserved")
            passed("identity_preserved")
            require(original.WORKERS == NEW_WORKERS, "Worker extension not applied")
            passed("eight_workers")
            require(original.budget_allows(OLD, batch, free), "Extension not applied")
            passed("extended_admission")
            require(not original.budget_allows(NEW, batch, free), "New ceiling bypass")
            passed("new_ceiling")
            require(not original.budget_allows(OLD, batch, free-1), "Disk guard bypass")
            passed("disk_guard")
        require(original.CPU_BUDGET == OLD and original.WORKERS == OLD_WORKERS
                and original.budget_allows is admission
                and original.production_identity is fake_identity, "Restoration")
        passed("restoration")
    finally:
        original.production_identity = identity
    return checks


def preflight():
    require(ROOT.is_dir(), "Campaign missing")
    require(sorted(p.name for p in ROOT.glob("attempt_*")) == [ATTEMPT],
            "Unexpected attempt history; reconcile before executing")
    path = ROOT / ATTEMPT / "report.parquet"
    require(pq.read_table(path).to_pylist() == [EXPECTED], "Prior report differs")
    # No persisted identities are changed. The canonical coordinator will
    # independently revalidate the entire plan and each confirmed fold.
    with extension():
        ids, digest = original.production_identity()
        require(ids.equals(pq.read_table(ROOT / "identity.parquet")),
                "Original identity mismatch")
        checkpoint = ROOT / "folds" / "checkpoint"
        records = pq.read_table(checkpoint / "manifest.parquet").to_pylist()
        plan = pq.read_table(checkpoint / "plan.parquet").to_pylist()
        require(len(records) == 798 and len(plan) == 820
                and all(r["identity"] == digest for r in plan)
                and [r["unit"] for r in records] == [r["unit"] for r in plan[:798]]
                and all(r["state"] == "PASS" for r in records), "Checkpoint mismatch")
    return digest


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--test", action="store_true")
    group.add_argument("--resume", action="store_true")
    args = parser.parse_args()
    checks = fixture()
    if args.test:
        out = original.DATA / "pred05_1_budget_extension" / (RID + "_workers8")
        out.mkdir(parents=True, exist_ok=False)
        original.atomic_table(pa.Table.from_pylist(checks), out / "checks.parquet")
        original.atomic_table(pa.Table.from_pylist([dict(status="PASS", checks=len(checks),
            market_fits=0, original_budget=OLD, effective_budget=NEW,
            original_workers=OLD_WORKERS, effective_workers=NEW_WORKERS,
            source_sha256=original.sha256(Path(__file__)))]), out / "report.parquet")
        print(out, "PASS", flush=True)
        return
    out = original.DATA / "pred05_1_budget_extension" / (RID + "_workers8")
    report = pq.read_table(out / "report.parquet").to_pylist()
    require(report == [dict(status="PASS", checks=7, market_fits=0,
            original_budget=OLD, effective_budget=NEW,
            original_workers=OLD_WORKERS, effective_workers=NEW_WORKERS,
            source_sha256=original.sha256(Path(__file__)))], "Missing matching fixture acceptance")
    digest = preflight()
    # Keep the amendment beside the attempt history, outside identity and
    # attempt glob. No overwrite; retain evidence even if resume fails.
    amendment = ROOT / "budget_extension.parquet"
    require(not amendment.exists(), "Extension already recorded; reconcile")
    original.atomic_table(pa.Table.from_pylist([dict(campaign=RID, prior_attempt=ATTEMPT,
        prior_report_sha256=original.sha256(ROOT / ATTEMPT / "report.parquet"),
        original_identity=digest, original_budget=OLD, effective_budget=NEW,
        prior_cpu=EXPECTED["cpu_seconds"], confirmed_before=798,
        original_workers=OLD_WORKERS, effective_workers=NEW_WORKERS,
        adapter_sha256=original.sha256(Path(__file__)))]), amendment)
    print("Retomada autorizada: 8 workers, BLAS1, 42 h CPU cumulativas", flush=True)
    with extension():
        original.production_phase(ROOT, False)


if __name__ == "__main__":
    main()
