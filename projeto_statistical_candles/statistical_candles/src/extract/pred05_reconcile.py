"""Reconcile the canonical and preserved local PRED-05.1 artifact layers."""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


PROJECT = Path(__file__).resolve().parents[3]
RUN = "PRED05_WFA_20261215_02"
CANONICAL = PROJECT / "statistical_candles/artifacts/predictive/pred05_1_market_campaign" / RUN
LEGACY = PROJECT / "statistical_candles/data/predictive/pred05_1_market_campaign" / RUN
MAP = PROJECT / "statistical_candles/artifacts/governance/MIG_01/map_v1/map.parquet"
OUT = PROJECT / "statistical_candles/artifacts/governance/PRED05_RECON_01"
EXPECTED_MAP_SHA = "a52197ce7453cf43ee5dafe4ca3461586af5ec70547ebc7c65563344c12aaf62"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(4 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def progress(label: str, done: int, total: int, started: float) -> None:
    elapsed = time.monotonic() - started
    eta = elapsed * (total - done) / done if done else 0.0
    print(f"{label} {done}/{total} {done * 100 / total:.1f}% "
          f"elapsed={elapsed:.1f}s eta={eta:.1f}s", flush=True)


def expected_index() -> dict[str, str]:
    if sha256(MAP) != EXPECTED_MAP_SHA:
        raise RuntimeError("MIG-01 map identity mismatch")
    rows = pq.read_table(MAP).to_pylist()
    result = {}
    for row in rows:
        if (
            row["path"].startswith("statistical_candles/data/predictive/")
            and f"/{RUN}/" in row["path"]
        ):
            result[row["path"]] = row["sha256"]
            result[row["destination"]] = row["sha256"]
    return result


def scan(files: list[Path], layer: str, expected: dict[str, str]) -> list[dict]:
    files = sorted(files)
    started = time.monotonic()
    rows = []
    for number, path in enumerate(files, 1):
        relative = path.relative_to(PROJECT).as_posix()
        actual = sha256(path)
        expected_sha = expected.get(relative)
        rows.append({
            "layer": layer,
            "path": relative,
            "bytes": path.stat().st_size,
            "sha256": actual,
            "expected_sha256": expected_sha,
            "identity": (
                "MATCH" if expected_sha == actual
                else "UNMAPPED" if expected_sha is None
                else "MISMATCH"
            ),
        })
        if number == 1 or number % 250 == 0 or number == len(files):
            progress(layer, number, len(files), started)
    return rows


def main() -> None:
    if not CANONICAL.is_dir() or not LEGACY.is_dir():
        raise FileNotFoundError("Both PRED-05.1 layers are required")
    expected = expected_index()
    legacy_files = [path for path in LEGACY.rglob("*") if path.is_file()]
    canonical_files = [
        PROJECT / relative
        for relative in expected
        if relative.startswith("statistical_candles/artifacts/")
    ]
    if not all(path.is_file() for path in canonical_files):
        raise FileNotFoundError("A mapped canonical destination is missing")
    rows = scan(canonical_files, "canonical", expected)
    rows.extend(scan(legacy_files, "legacy", expected))
    by_sha = {}
    for row in rows:
        by_sha.setdefault(row["sha256"], []).append(row["layer"])
    for row in rows:
        layers = sorted(set(by_sha[row["sha256"]]))
        row["present_layers"] = ",".join(layers)
        row["duplicate_across_layers"] = len(layers) == 2
    OUT.mkdir(parents=True, exist_ok=True)
    table = pa.Table.from_pylist(rows)
    temporary = OUT / "inventory.parquet.tmp"
    final = OUT / "inventory.parquet"
    pq.write_table(table, temporary)
    if not pq.read_table(temporary).equals(table):
        raise RuntimeError("Inventory readback mismatch")
    temporary.replace(final)
    summary = table.group_by(["layer", "identity"]).aggregate([
        ("path", "count"),
        ("bytes", "sum"),
    ])
    pq.write_table(summary, OUT / "summary.parquet")
    print(f"PASS rows={table.num_rows} output={final}", flush=True)


if __name__ == "__main__":
    main()


