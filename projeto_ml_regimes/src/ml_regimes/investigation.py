"""Initialize A2 investigation runs from independent Parquet inputs."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timedelta, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import tomllib
from typing import Any
from zoneinfo import ZoneInfo

import pyarrow as pa
import pyarrow.parquet as pq


PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOCAL_ARTIFACT_ROOT = PROJECT_ROOT / "artifacts"
TICK_COLUMNS = ("<DATE>", "<TIME>", "<BID>", "<ASK>")
RAW_M5_COLUMNS = (
    "<DATE>",
    "<TIME>",
    "<OPEN>",
    "<HIGH>",
    "<LOW>",
    "<CLOSE>",
)


class InvestigationError(ValueError):
    """Raised when an A2 investigation declaration violates its contract."""


@dataclass(frozen=True)
class InputConfig:
    """A declared local source with independent provenance."""

    path: Path
    origin: str
    time_policy: str


@dataclass(frozen=True)
class InvestigationConfig:
    """The validated operational declaration for one A2 run."""

    name: str
    artifact_root: Path
    config_path: Path
    ticks: InputConfig
    raw_m5: InputConfig
    study_start: datetime
    study_end: datetime


def initialize_investigation(config_path: Path) -> dict[str, Any]:
    """Validate a dual-input A2 run and persist its observable local record."""
    config = read_investigation_config(config_path)
    identities = {
        "ticks": build_input_identity(config.ticks, "ticks"),
        "raw_m5": build_input_identity(config.raw_m5, "raw_m5"),
    }
    config_bytes = config.config_path.read_bytes()
    run_id = build_run_id(config.name, config_bytes, identities)
    run_directory = config.artifact_root / run_id
    record_path = run_directory / "run.json"
    config_copy_path = run_directory / "configuration.toml"
    result: dict[str, Any] = {
        "status": "initialized",
        "run_id": run_id,
        "run_name": config.name,
        "input_identities": identities,
        "study": {
            "instrument": "US500",
            "start": config.study_start.isoformat(),
            "end": config.study_end.isoformat(),
        },
        "artifact": {
            "record_path": str(record_path),
            "config_copy_path": str(config_copy_path),
            "config_sha256": sha256(config_bytes).hexdigest(),
        },
    }
    run_directory.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(config.config_path, config_copy_path)
    record_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n",
        encoding="utf-8",
    )
    return result


def read_investigation_config(config_path: Path) -> InvestigationConfig:
    """Read and validate the operational fields that A2 permits in TOML."""
    resolved_path = config_path.resolve()
    if not resolved_path.is_file():
        raise InvestigationError(
            f"Configuration file does not exist: {resolved_path}"
        )
    try:
        content = tomllib.loads(resolved_path.read_text(encoding="utf-8"))
        run, inputs, study, wfa = (
            content["run"],
            content["inputs"],
            content["study"],
            content["wfa"],
        )
    except (KeyError, TypeError, tomllib.TOMLDecodeError) as error:
        raise InvestigationError(
            "Configuration must declare [run], [inputs], [study] and [wfa]"
        ) from error

    allowed_sections = {"run", "inputs", "study", "wfa", "training"}
    unexpected = set(content).difference(allowed_sections)
    if unexpected:
        raise InvestigationError(
            "Unsupported operational sections: "
            f"{', '.join(sorted(unexpected))}"
        )
    name = require_name(run.get("name"))
    artifact_root = resolve_artifact_root(
        resolved_path,
        run.get("artifact_root"),
    )
    validate_study(study)
    validate_wfa(wfa)
    return InvestigationConfig(
        name=name,
        artifact_root=artifact_root,
        config_path=resolved_path,
        ticks=read_input_config(resolved_path, inputs.get("ticks"), "ticks"),
        raw_m5=read_input_config(
            resolved_path,
            inputs.get("raw_m5"),
            "raw_m5",
        ),
        study_start=parse_utc(study["start"], "study.start"),
        study_end=parse_utc(study["end"], "study.end"),
    )


def build_input_identity(source: InputConfig, kind: str) -> dict[str, Any]:
    """Return the independent identity and schema audit for one input."""
    files = parquet_files(source.path)
    expected = TICK_COLUMNS if kind == "ticks" else RAW_M5_COLUMNS
    schemas: list[str] = []
    digest = sha256()
    rows = 0
    first: datetime | None = None
    last: datetime | None = None
    for path in files:
        parquet = pq.ParquetFile(path)
        validate_schema(parquet.schema_arrow, expected, kind, path)
        schemas.append(str(parquet.schema_arrow))
        rows += parquet.metadata.num_rows
        file_first, file_last = parquet_interval(parquet, source.time_policy)
        first = file_first if first is None else min(first, file_first)
        last = file_last if last is None else max(last, file_last)
        digest.update(path.name.encode("utf-8"))
        digest.update(path.read_bytes())
    return {
        "origin": source.origin,
        "adapter": f"tickmill-{kind}-parquet/v1",
        "time_policy": source.time_policy,
        "interval": f"{first.isoformat()}/{last.isoformat()}",
        "schema": sorted(set(schemas)),
        "row_count": rows,
        "sha256": digest.hexdigest(),
        "file_count": len(files),
    }


def require_name(value: Any) -> str:
    """Validate the stable identifier used for a local run directory."""
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]*", value
    ):
        raise InvestigationError(
            "run.name must contain letters, digits, hyphens and underscores"
        )
    return value


def resolve_artifact_root(config_path: Path, value: Any) -> Path:
    """Resolve the only permitted local destination for generated artifacts."""
    if not isinstance(value, str) or not value:
        raise InvestigationError(
            "run.artifact_root must be a non-empty string"
        )
    artifact_root = (config_path.parent / value).resolve()
    if artifact_root != LOCAL_ARTIFACT_ROOT:
        raise InvestigationError(
            "artifact_root must be the local ignored directory: "
            f"{LOCAL_ARTIFACT_ROOT}"
        )
    return artifact_root


def validate_study(study: Any) -> None:
    """Validate the fixed A2 instrument and its declared UTC interval."""
    if not isinstance(study, dict) or study.get("instrument") != "US500":
        raise InvestigationError("study.instrument must be US500")
    if parse_utc(study.get("start"), "study.start") >= parse_utc(
        study.get("end"), "study.end"
    ):
        raise InvestigationError("study.start must precede study.end")


def validate_wfa(wfa: Any) -> None:
    """Validate A2's fixed WFA geometry without exposing methodology tuning."""
    expected = {
        "rolling_is_trading_dates": 21,
        "rolling_oos_trading_dates": 5,
        "anchored_is_trading_dates": [21, 42, 63],
    }
    if wfa != expected:
        raise InvestigationError(
            "wfa must use the fixed A2 trading-date geometry"
        )


def read_input_config(
    config_path: Path,
    source: Any,
    kind: str,
) -> InputConfig:
    """Resolve one declared Parquet source relative to its TOML file."""
    if not isinstance(source, dict):
        raise InvestigationError(f"inputs.{kind} must be a TOML table")
    path, origin, time_policy = (
        source.get("path"),
        source.get("origin"),
        source.get("time_policy"),
    )
    values = (path, origin, time_policy)
    if not all(isinstance(value, str) and value for value in values):
        raise InvestigationError(
            f"inputs.{kind} requires path, origin and time_policy strings"
        )
    if time_policy != "tickmill-mt5":
        raise InvestigationError(
            f"inputs.{kind}.time_policy must be tickmill-mt5"
        )
    return InputConfig(
        path=(config_path.parent / path).resolve(),
        origin=origin,
        time_policy=time_policy,
    )


def parquet_files(path: Path) -> list[Path]:
    """Return deterministic Parquet members for a declared source."""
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
    schema: pa.Schema, expected: tuple[str, ...], kind: str, path: Path
) -> None:
    """Reject a source with absent required columns or nonnumeric prices."""
    missing = [column for column in expected if column not in schema.names]
    if missing:
        raise InvestigationError(
            f"{kind} input {path.name} is missing columns: "
            f"{', '.join(missing)}"
        )
    for column in expected[2:]:
        field_type = schema.field(column).type
        is_numeric = (
            pa.types.is_decimal(field_type)
            or pa.types.is_floating(field_type)
        )
        if not is_numeric:
            raise InvestigationError(
                f"{kind} input {path.name} has nonnumeric {column}"
            )


def parquet_interval(
    parquet: pq.ParquetFile, time_policy: str
) -> tuple[datetime, datetime]:
    """Read boundary rows only, preserving memory for the 2026 tick source."""
    columns = ["<DATE>", "<TIME>"]
    first_batch = next(parquet.iter_batches(batch_size=1, columns=columns))
    last_batch = first_batch
    for batch in parquet.iter_batches(
        batch_size=65_536,
        row_groups=[parquet.num_row_groups - 1],
        columns=columns,
    ):
        last_batch = batch
    first = timestamp_from_values(
        first_batch.column(0)[0].as_py(),
        first_batch.column(1)[0].as_py(),
        time_policy,
    )
    last = timestamp_from_values(
        last_batch.column(0)[len(last_batch) - 1].as_py(),
        last_batch.column(1)[len(last_batch) - 1].as_py(),
        time_policy,
    )
    return first, last


def timestamp_from_values(
    date_value: str, time_value: str, time_policy: str
) -> datetime:
    """Normalize established Tickmill MT5 server time to UTC."""
    if time_policy != "tickmill-mt5":
        raise InvestigationError(f"Unsupported time policy: {time_policy}")
    server_time: datetime | None = None
    for timestamp_format in (
        "%Y.%m.%d %H:%M:%S.%f",
        "%Y.%m.%d %H:%M:%S",
        "%Y.%m.%d %H:%M",
    ):
        try:
            server_time = datetime.strptime(
                f"{date_value} {time_value}", timestamp_format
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


def parse_utc(value: Any, field_name: str) -> datetime:
    """Parse an explicit UTC ISO timestamp declared by the investigation."""
    if not isinstance(value, str):
        raise InvestigationError(f"{field_name} must be an ISO UTC timestamp")
    try:
        timestamp = datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError as error:
        raise InvestigationError(
            f"{field_name} must be an ISO UTC timestamp"
        ) from error
    if timestamp.tzinfo != timezone.utc:
        raise InvestigationError(f"{field_name} must use UTC")
    return timestamp


def build_run_id(
    name: str, config_bytes: bytes, identities: dict[str, dict[str, Any]]
) -> str:
    """Derive a stable run identity from configuration and input identities."""
    digest = sha256(name.encode("utf-8") + config_bytes)
    for kind in ("ticks", "raw_m5"):
        digest.update(identities[kind]["sha256"].encode("ascii"))
    return f"{name}-{digest.hexdigest()[:16]}"

