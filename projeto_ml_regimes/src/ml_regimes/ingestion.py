"""Adapt MT5-compatible CSV inputs to the US500 market-data contract."""

from __future__ import annotations

import csv
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
import math
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

from ml_regimes.bootstrap import LOCAL_ARTIFACT_ROOT


REQUIRED_COLUMNS = ("<DATE>", "<TIME>", "<OPEN>", "<HIGH>", "<LOW>", "<CLOSE>", "<TICKVOL>", "<VOL>", "<SPREAD>")


class InputContractError(ValueError):
    """Raised when a local input cannot satisfy the market-data contract."""


def ingest_mt5_csv(input_path: Path, origin: str, time_policy: str = "tickmill-mt5") -> dict[str, Any]:
    """Validate a local MT5 CSV and record its identity without copying raw input."""
    resolved_path = input_path.resolve()
    if not resolved_path.is_file() or not origin:
        raise InputContractError("input must be a file and origin must be non-empty")
    raw_bytes = resolved_path.read_bytes()
    try:
        reader = csv.DictReader(raw_bytes.decode("utf-8-sig").splitlines(), restkey="__extra__")
        rows = list(reader)
    except UnicodeDecodeError as error:
        raise InputContractError("input must be UTF-8 CSV") from error
    if not rows or tuple(reader.fieldnames or ()) != REQUIRED_COLUMNS or any(row.get("__extra__") for row in rows):
        raise InputContractError("input must use the MT5 CSV schema with required OHLC and metadata columns")

    bars = [_validate_row(row, index, time_policy) for index, row in enumerate(rows, start=2)]
    timestamps = [bar["timestamp"] for bar in bars]
    if any(later <= earlier for earlier, later in zip(timestamps, timestamps[1:])):
        raise InputContractError("bars must be strictly ordered by UTC timestamp")
    gaps = [{"after": earlier, "before": later} for earlier, later in zip(timestamps, timestamps[1:]) if (datetime.fromisoformat(later) - datetime.fromisoformat(earlier)).total_seconds() > 60]
    digest = sha256(raw_bytes).hexdigest()
    identity = {"origin": origin, "adapter": "tickmill-mt5-csv", "time_policy": time_policy, "interval": f"{timestamps[0]}/{timestamps[-1]}", "schema": "mt5-csv/v1", "row_count": len(rows), "sha256": digest}
    path = LOCAL_ARTIFACT_ROOT / "input-identities" / f"{digest}.json"
    record = {"status": "accepted", "input_identity": identity, "market_data": {"instrument": "US500", "bar_interval": "M1", "timestamp_timezone": "UTC", "gaps": gaps, "bars": bars}, "artifact": {"record_path": str(path)}}
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(record, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return record


def _validate_row(row: dict[str, str], index: int, time_policy: str) -> dict[str, Any]:
    """Validate one bar and return its UTC timestamp for contract-level ordering."""
    try:
        server_time = datetime.strptime(f"{row['<DATE>']} {row['<TIME>']}", "%Y.%m.%d %H:%M")
        open_, high, low, close = (float(row[column]) for column in ("<OPEN>", "<HIGH>", "<LOW>", "<CLOSE>"))
        tick_volume, volume, spread = (int(row[column]) for column in ("<TICKVOL>", "<VOL>", "<SPREAD>"))
    except (KeyError, ValueError) as error:
        raise InputContractError(f"row {index} has invalid timestamp, OHLC or metadata") from error
    if not all(math.isfinite(value) for value in (open_, high, low, close)) or min(tick_volume, volume, spread) < 0:
        raise InputContractError(f"row {index} has non-finite OHLC or negative metadata")
    if low > min(open_, close) or high < max(open_, close) or high < low:
        raise InputContractError(f"row {index} has incoherent OHLC")
    if time_policy != "tickmill-mt5":
        raise InputContractError(f"unsupported time policy: {time_policy}")
    ny_noon = server_time.replace(hour=12, tzinfo=ZoneInfo("America/New_York"))
    server_offset = 3 if ny_noon.dst() else 2
    timestamp = (server_time.replace(tzinfo=timezone(timedelta(hours=server_offset))).astimezone(timezone.utc)).isoformat()
    return {"timestamp": timestamp, "open": open_, "high": high, "low": low, "close": close, "tick_volume": tick_volume, "volume": volume, "spread": spread}
