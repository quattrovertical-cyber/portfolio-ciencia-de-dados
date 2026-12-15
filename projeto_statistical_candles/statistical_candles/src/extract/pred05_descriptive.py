"""Extract descriptive coverage summaries from validated PRED-05.1 tables."""
from __future__ import annotations

import time
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq


PROJECT = Path(__file__).resolve().parents[3]
RUN = PROJECT / "statistical_candles/artifacts/predictive/pred05_1_market_campaign/PRED05_WFA_20261215_02"
CATALOG = PROJECT / "statistical_candles/artifacts/governance/PRED05_RECON_01/consolidated_catalog.parquet"
OUT = PROJECT / "statistical_candles/artifacts/governance/PRED05_RECON_01/descriptive_summary.parquet"
TABLES = {
    "aggregate", "coherence/dataset", "exposure/dataset", "metrics/dataset",
    "paired", "paired_aggregate", "primary/dataset", "resources/dataset", "support/dataset",
}
DIMENSIONS = {
    "mode", "partition", "horizon", "stratum", "task", "model", "metric",
    "level", "other_level", "exposure", "is_eligible",
}


def main() -> None:
    catalog = pq.read_table(CATALOG).to_pylist()
    selected = [
        row for row in catalog
        if row["artifact"] in {f"folds/consolidated/{name}" for name in TABLES}
    ]
    if len(selected) != len(TABLES):
        raise RuntimeError("Validated consolidated tables are missing")
    output = []
    started = time.monotonic()
    for number, item in enumerate(selected, 1):
        path = PROJECT / item["path"]
        parquet = pq.ParquetFile(path)
        names = set(parquet.schema.names)
        fields = sorted(names & DIMENSIONS)
        values = {field: set() for field in fields}
        n_sum = 0
        rows = 0
        for batch in parquet.iter_batches(batch_size=65536, columns=fields + (["n"] if "n" in names else [])):
            data = batch.to_pydict()
            size = batch.num_rows
            rows += size
            if "n" in data:
                n_sum += sum(value or 0 for value in data["n"])
            for field in fields:
                values[field].update(value for value in data[field] if value is not None)
        for field in fields:
            sample = sorted(map(str, values[field]))[:20]
            output.append({
                "artifact": item["artifact"],
                "field": field,
                "rows": rows,
                "n_sum": n_sum,
                "distinct_count": len(values[field]),
                "sample_values": "|".join(sample),
                "source_sha256": item["sha256"],
            })
        elapsed = time.monotonic() - started
        print(f"summary {number}/{len(selected)} {number * 100 / len(selected):.1f}% "
              f"elapsed={elapsed:.1f}s", flush=True)
    table = pa.Table.from_pylist(output)
    temporary = OUT.with_suffix(".parquet.tmp")
    pq.write_table(table, temporary)
    if not pq.read_table(temporary).equals(table):
        raise RuntimeError("Summary readback mismatch")
    temporary.replace(OUT)
    print(f"PASS rows={table.num_rows} output={OUT}", flush=True)


if __name__ == "__main__":
    main()

