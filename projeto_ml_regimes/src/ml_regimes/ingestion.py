"""Adapt MT5-compatible CSV inputs to the US500 market-data contract."""

from __future__ import annotations

import csv
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
from typing import Any

from ml_regimes.bootstrap import LOCAL_ARTIFACT_ROOT


REQUIRED_COLUMNS = ("<DATE>", "<TIME>", "<OPEN>", "<HIGH>", "<LOW>", "<CLOSE>", "<TICKVOL>", "<VOL>", "<SPREAD>")


class InputContractError(ValueError):
    """Raised when a local input cannot satisfy the market-data contract."""


def ingest_mt5_csv(input_path: Path, origin: str) -> dict[str, Any]:
    """Validate a local MT5 CSV and record its identity without copying raw input."""
    resolved_path = input_path.resolve()
    if not resolved_path.is_file() or not origin:
        raise InputContractError("input must be a file and origin must be non-empty")
    raw_bytes = resolved_path.read_bytes()
    try:
        rows = list(csv.DictReader(raw_bytes.decode("utf-8-sig").splitlines()))
    except UnicodeDecodeError as error:
        raise InputContractError("input must be UTF-8 CSV") from error
    if not rows or tuple(rows[0]) != REQUIRED_COLUMNS:
        raise InputContractError("input must use the MT5 CSV schema with required OHLC and metadata columns")

    timestamps = [_validate_row(row, index) for index, row in enumerate(rows, start=2)]
    if any(later <= earlier for earlier, later in zip(timestamps, timestamps[1:])):
        raise InputContractError("bars must be strictly ordered by UTC timestamp")
    gaps = sum((later - earlier).total_seconds() > 60 for earlier, later in zip(timestamps, timestamps[1:]))
    digest = sha256(raw_bytes).hexdigest()
    identity = {"origin": origin, "adapter": "mt5-csv", "interval": f"{timestamps[0].isoformat()}/{timestamps[-1].isoformat()}", "schema": "mt5-csv/v1", "row_count": len(rows), "sha256": digest}
    path = LOCAL_ARTIFACT_ROOT / "input-identities" / f"{digest}.json"
    record = {"status": "accepted", "input_identity": identity, "market_data": {"instrument": "US500", "bar_interval": "M1", "timestamp_timezone": "UTC", "gap_count": gaps, "metadata_columns": ["tick_volume", "volume", "spread"]}, "artifact": {"record_path": str(path)}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return record


def _validate_row(row: dict[str, str], index: int) -> datetime:
    """Validate one bar and return its UTC timestamp for contract-level ordering."""
    try:
        timestamp = datetime.strptime(f"{row['<DATE>']} {row['<TIME>']}", "%Y.%m.%d %H:%M").replace(tzinfo=timezone.utc)
        open_, high, low, close = (float(row[column]) for column in ("<OPEN>", "<HIGH>", "<LOW>", "<CLOSE>"))
        int(row["<TICKVOL>"]); int(row["<VOL>"]); int(row["<SPREAD>"])
    except (KeyError, ValueError) as error:
        raise InputContractError(f"row {index} has invalid timestamp, OHLC or metadata") from error
    if low > min(open_, close) or high < max(open_, close) or high < low:
        raise InputContractError(f"row {index} has incoherent OHLC")
    return timestamp
