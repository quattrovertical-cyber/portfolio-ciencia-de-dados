"""Catalog consolidated PRED-05.1 outputs without interpreting metrics."""
from __future__ import annotations

import hashlib
import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


PROJECT = Path(__file__).resolve().parents[3]
RUN = PROJECT / "statistical_candles/artifacts/predictive/pred05_1_market_campaign/PRED05_WFA_20261215_02"
INVENTORY = PROJECT / "statistical_candles/artifacts/governance/PRED05_RECON_01/inventory.parquet"
OUT = PROJECT / "statistical_candles/artifacts/governance/PRED05_RECON_01/consolidated_catalog.parquet"
EXPECTED_INVENTORY_SHA = "a52197ce7453cf43ee5dafe4ca3461586af5ec70547ebc7c65563344c12aaf62"


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        while chunk := stream.read(4 * 1024 * 1024):
            digest.update(chunk)
    return digest.hexdigest()


def main() -> None:
    if not RUN.is_dir() or not INVENTORY.is_file():
        raise FileNotFoundError("PRED-05.1 run and reconciliation inventory are required")
    inventory = pq.read_table(INVENTORY).to_pylist()
    by_path = {row["path"]: row for row in inventory if row["layer"] == "canonical"}
    files = sorted(
        path for path in RUN.joinpath("folds/consolidated").rglob("*.parquet")
        if path.name in {"dataset.parquet", "aggregate.parquet", "paired.parquet",
                         "paired_aggregate.parquet"}
    )
    rows = []
    started = time.monotonic()
    for number, path in enumerate(files, 1):
        relative = path.relative_to(PROJECT).as_posix()
        metadata = pq.ParquetFile(path).metadata
        identity = by_path.get(relative)
        if identity is None or identity["sha256"] != sha256(path):
            raise RuntimeError(f"Inventory identity mismatch: {relative}")
        rows.append({
            "run_id": "PRED05_WFA_20261215_02",
            "artifact": path.relative_to(RUN).with_suffix("").as_posix(),
            "path": relative,
            "bytes": path.stat().st_size,
            "sha256": identity["sha256"],
            "rows": metadata.num_rows,
            "columns": metadata.num_columns,
            "readback": "PASS",
        })
        elapsed = time.monotonic() - started
        print(f"catalog {number}/{len(files)} {number * 100 / len(files):.1f}% "
              f"elapsed={elapsed:.1f}s", flush=True)
    table = pa.Table.from_pylist(rows)
    temporary = OUT.with_suffix(".parquet.tmp")
    pq.write_table(table, temporary)
    if not pq.read_table(temporary).equals(table):
        raise RuntimeError("Catalog readback mismatch")
    temporary.replace(OUT)
    print(f"PASS rows={table.num_rows} output={OUT}", flush=True)


if __name__ == "__main__":
    main()

