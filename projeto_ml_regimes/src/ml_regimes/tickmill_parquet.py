"""Adapt Tickmill Parquet inputs to the A2 dual-input contract."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from hashlib import sha256
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo

import pyarrow as pa
import pyarrow.parquet as pq

from ml_regimes.investigation import InvestigationError


TICK_COLUMNS = ("<DATE>", "<TIME>", "<BID>", "<ASK>")
RAW_M5_COLUMNS = (
    "<DATE>",
    "<TIME>",
    "<OPEN>",
    "<HIGH>",
    "<LOW>",
    "<CLOSE>",
)


def build_input_identity(path: Path, origin: str, kind: str) -> dict[str, Any]:
    """Build one independent A2 identity from Tickmill Parquet source files."""
    files = parquet_files(path)
    expected = TICK_COLUMNS if kind == "ticks" else RAW_M5_COLUMNS
    schemas: list[str] = []
    digest = sha256()
    row_count = 0
    interval_start: datetime | None = None
    interval_end: datetime | None = None

    previous_raw_timestamp: str | None = None
    for file_path in files:
        parquet = pq.ParquetFile(file_path)
        validate_schema(parquet.schema_arrow, expected, kind, file_path)
        schemas.append(str(parquet.schema_arrow))
        row_count += parquet.metadata.num_rows
        file_start, file_end, previous_raw_timestamp = parquet_interval(
            parquet,
            previous_raw_timestamp,
            kind,
        )
        interval_start = (
            file_start
            if interval_start is None
            else min(interval_start, file_start)
        )
        interval_end = (
            file_end if interval_end is None else max(interval_end, file_end)
        )
        digest.update(file_path.name.encode("utf-8"))
        digest.update(file_path.read_bytes())

    return {
        "origin": origin,
        "adapter": "tickmill-parquet/v1",
        "interval": f"{interval_start.isoformat()}/{interval_end.isoformat()}",
        "schema": sorted(set(schemas)),
        "row_count": row_count,
        "sha256": digest.hexdigest(),
        "file_count": len(files),
    }


def parquet_files(path: Path) -> list[Path]:
    """Return deterministic Parquet members for a file or directory source."""
    if path.is_file() and path.suffix.lower() == ".parquet":
        return [path]
    if path.is_dir():
        files = sorted(
            candidate
            for candidate in path.rglob("*.parquet")
            if candidate.is_file()
        )
        if files:
            return files
    raise InvestigationError(
        f"Parquet input does not exist or is empty: {path}"
    )


def validate_schema(
    schema: pa.Schema,
    expected: tuple[str, ...],
    kind: str,
    path: Path,
) -> None:
    """Reject a source with absent contract columns or nonnumeric prices."""
    missing = [column for column in expected if column not in schema.names]
    if missing:
        raise InvestigationError(
            f"{kind} input {path.name} is missing columns: "
            f"{', '.join(missing)}"
        )
    for column in expected[2:]:
        field_type = schema.field(column).type
        is_numeric = (
            pa.types.is_decimal(field_type) or pa.types.is_floating(field_type)
        )
        if not is_numeric:
            raise InvestigationError(
                f"{kind} input {path.name} has nonnumeric {column}"
            )


def parquet_interval(
    parquet: pq.ParquetFile,
    previous_raw_timestamp: str | None,
    kind: str,
) -> tuple[datetime, datetime, str]:
    """Validate source order while retaining permitted tick timestamp ties."""
    columns = ["<DATE>", "<TIME>"]
    first_raw_timestamp: str | None = None
    last_raw_timestamp = previous_raw_timestamp
    for batch in parquet.iter_batches(batch_size=65_536, columns=columns):
        current_timestamps = [
            f"{date_value.as_py()} {time_value.as_py()}"
            for date_value, time_value in zip(batch.column(0), batch.column(1))
        ]
        if first_raw_timestamp is None:
            first_raw_timestamp = current_timestamps[0]
        sequence = (
            [last_raw_timestamp, *current_timestamps]
            if last_raw_timestamp is not None
            else current_timestamps
        )
        is_unordered = (
            any(
                later < earlier
                for earlier, later in zip(sequence, sequence[1:])
            )
            if kind == "ticks"
            else any(
                later <= earlier
                for earlier, later in zip(sequence, sequence[1:])
            )
        )
        if is_unordered:
            raise InvestigationError("Parquet timestamps are not ordered")
        if kind == "raw_m5" and any(
            not is_m5_boundary(timestamp)
            for timestamp in current_timestamps
        ):
            raise InvestigationError(
                "raw_m5 timestamps must align to five-minute boundaries"
            )
        last_raw_timestamp = current_timestamps[-1]
    if first_raw_timestamp is None or last_raw_timestamp is None:
        raise InvestigationError("Parquet input must contain at least one row")
    first_date, first_time = first_raw_timestamp.split(" ", maxsplit=1)
    last_date, last_time = last_raw_timestamp.split(" ", maxsplit=1)
    first = normalize_tickmill_timestamp(first_date, first_time)
    last = normalize_tickmill_timestamp(last_date, last_time)
    return first, last, last_raw_timestamp


def is_m5_boundary(raw_timestamp: str) -> bool:
    """Return whether an MT5 timestamp belongs to the raw M5 temporal grid."""
    try:
        timestamp = datetime.strptime(raw_timestamp, "%Y.%m.%d %H:%M")
    except ValueError:
        return False
    return timestamp.minute % 5 == 0


def normalize_tickmill_timestamp(date_value: str, time_value: str) -> datetime:
    """Normalize the established Tickmill MT5 server clock to UTC."""
    server_time: datetime | None = None
    for timestamp_format in (
        "%Y.%m.%d %H:%M:%S.%f",
        "%Y.%m.%d %H:%M:%S",
        "%Y.%m.%d %H:%M",
    ):
        try:
            server_time = datetime.strptime(
                f"{date_value} {time_value}",
                timestamp_format,
            )
            break
        except ValueError:
            continue
    if server_time is None:
        raise InvestigationError(
            "input timestamp must use Tickmill MT5 date and time fields"
        )

    ny_timezone = ZoneInfo("America/New_York")
    ny_noon = server_time.replace(hour=12, tzinfo=ny_timezone)
    offset = 3 if ny_noon.dst() else 2
    return server_time.replace(
        tzinfo=timezone(timedelta(hours=offset))
    ).astimezone(timezone.utc)
