"""Initialize A2 investigation runs from independent input adapters."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from hashlib import sha256
import json
from pathlib import Path
import re
import shutil
import tomllib
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOCAL_ARTIFACT_ROOT = PROJECT_ROOT / "artifacts"
INPUT_KINDS = ("ticks", "raw_m5")
WFA_GEOMETRY = {
    "rolling_is_trading_dates": 21,
    "rolling_oos_trading_dates": 5,
    "anchored_is_trading_dates": [21, 42, 63],
}


class InvestigationError(ValueError):
    """Raised when an A2 investigation declaration violates its contract."""


@dataclass(frozen=True)
class InputConfig:
    """A provider-specific source selected by the generic engine."""

    path: Path
    origin: str
    adapter: str


@dataclass(frozen=True)
class InvestigationConfig:
    """The validated operational declaration for one A2 run."""

    name: str
    artifact_root: Path
    config_path: Path
    inputs: dict[str, InputConfig]
    study_start: datetime
    study_end: datetime


def initialize_investigation(config_path: Path) -> dict[str, Any]:
    """Validate inputs and materialize the first observable A2 artifact."""
    config = read_investigation_config(config_path)
    identities = {
        kind: build_input_identity(config.inputs[kind], kind)
        for kind in INPUT_KINDS
    }
    config_bytes = config.config_path.read_bytes()
    run_id = build_run_id(config.name, config_bytes, identities)
    run_directory = config.artifact_root / run_id
    record_path = run_directory / "run.json"
    config_copy_path = run_directory / "configuration.toml"
    run_directory.mkdir(parents=True, exist_ok=True)
    statistical_candle_paths = build_statistical_candles(config, run_directory)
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
            "statistical_candle_paths": [
                str(path) for path in statistical_candle_paths
            ],
        },
    }
    shutil.copyfile(config.config_path, config_copy_path)
    record_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True)
        + "\n",
        encoding="utf-8",
    )
    return result


def build_statistical_candles(
    config: InvestigationConfig,
    run_directory: Path,
) -> list[Path]:
    """Delegate the fixed A2 tick contract to the deterministic materializer."""
    from ml_regimes.statistical_candles import materialize_statistical_candles

    return materialize_statistical_candles(
        config.inputs["ticks"],
        config.inputs["raw_m5"],
        run_directory,
    )


def read_investigation_config(config_path: Path) -> InvestigationConfig:
    """Read and validate all currently configurable A2 TOML fields."""
    resolved_path = config_path.resolve()
    if not resolved_path.is_file():
        raise InvestigationError(
            f"Configuration file does not exist: {resolved_path}"
        )
    try:
        content = tomllib.loads(resolved_path.read_text(encoding="utf-8"))
        run = require_table(content, "run")
        inputs = require_table(content, "inputs")
        study = require_table(content, "study")
        wfa = require_table(content, "wfa")
    except tomllib.TOMLDecodeError as error:
        raise InvestigationError("Configuration must be valid TOML") from error

    require_exact_keys(
        content,
        {"run", "inputs", "study", "wfa", "training"},
        "root",
    )
    require_exact_keys(run, {"name", "artifact_root"}, "run")
    require_exact_keys(inputs, set(INPUT_KINDS), "inputs")
    validate_study(study)
    validate_wfa(wfa)
    validate_training(content.get("training", {}))

    input_configs = {
        kind: read_input_config(resolved_path, inputs[kind], kind)
        for kind in INPUT_KINDS
    }
    return InvestigationConfig(
        name=require_name(run["name"]),
        artifact_root=resolve_artifact_root(
            resolved_path,
            run["artifact_root"],
        ),
        config_path=resolved_path,
        inputs=input_configs,
        study_start=parse_utc(study["start"], "study.start"),
        study_end=parse_utc(study["end"], "study.end"),
    )


def require_table(content: dict[str, Any], name: str) -> dict[str, Any]:
    """Return a required TOML table or reject an incomplete declaration."""
    table = content.get(name)
    if not isinstance(table, dict):
        raise InvestigationError(f"Configuration must declare [{name}]")
    return table


def require_exact_keys(
    table: dict[str, Any],
    expected: set[str],
    table_name: str,
) -> None:
    """Reject ignored settings that could create an incompatible execution."""
    actual = set(table)
    if actual != expected:
        unexpected = actual.difference(expected)
        missing = expected.difference(actual)
        details = []
        if unexpected:
            details.append(f"unsupported: {', '.join(sorted(unexpected))}")
        if missing:
            details.append(f"missing: {', '.join(sorted(missing))}")
        raise InvestigationError(
            f"{table_name} keys are invalid ({'; '.join(details)})"
        )


def read_input_config(
    config_path: Path,
    source: Any,
    kind: str,
) -> InputConfig:
    """Resolve one provider-specific source relative to the declaration."""
    if not isinstance(source, dict):
        raise InvestigationError(f"inputs.{kind} must be a TOML table")
    require_exact_keys(source, {"path", "origin", "adapter"}, f"inputs.{kind}")
    path, origin, adapter = (
        source["path"],
        source["origin"],
        source["adapter"],
    )
    values = (path, origin, adapter)
    if not all(isinstance(value, str) and value for value in values):
        raise InvestigationError(
            f"inputs.{kind} requires path, origin and adapter strings"
        )
    return InputConfig(
        path=(config_path.parent / path).resolve(),
        origin=origin,
        adapter=adapter,
    )


def build_input_identity(source: InputConfig, kind: str) -> dict[str, Any]:
    """Delegate physical schema handling to the selected provider adapter."""
    if source.adapter == "tickmill-parquet":
        from ml_regimes.tickmill_parquet import (
            build_input_identity as build_tickmill,
        )

        return build_tickmill(source.path, source.origin, kind)
    raise InvestigationError(
        f"Unsupported adapter for inputs.{kind}: {source.adapter}"
    )


def require_name(value: Any) -> str:
    """Validate the stable identifier used for a local run directory."""
    if not isinstance(value, str) or not re.fullmatch(
        r"[A-Za-z0-9][A-Za-z0-9_-]*",
        value,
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
    if not isinstance(study, dict):
        raise InvestigationError("study must be a TOML table")
    require_exact_keys(study, {"instrument", "start", "end"}, "study")
    if study["instrument"] != "US500":
        raise InvestigationError("study.instrument must be US500")
    start = parse_utc(study["start"], "study.start")
    end = parse_utc(study["end"], "study.end")
    if start.year != 2026 or end.year != 2026:
        raise InvestigationError("study interval must remain within 2026")
    if start >= end:
        raise InvestigationError("study.start must precede study.end")


def validate_wfa(wfa: Any) -> None:
    """Validate A2's fixed WFA geometry without methodology tuning."""
    if wfa != WFA_GEOMETRY:
        raise InvestigationError(
            "wfa must use the fixed A2 trading-date geometry"
        )


def validate_training(training: Any) -> None:
    """Validate the only training value defined before the FanMLP ticket."""
    if not isinstance(training, dict):
        raise InvestigationError("training must be a TOML table")
    require_exact_keys(training, {"seed"}, "training")
    seed = training["seed"]
    if isinstance(seed, bool) or not isinstance(seed, int) or seed < 0:
        raise InvestigationError(
            "training.seed must be a non-negative integer"
        )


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
    name: str,
    config_bytes: bytes,
    identities: dict[str, dict[str, Any]],
) -> str:
    """Derive a stable run identity from configuration and input identities."""
    digest = sha256(name.encode("utf-8") + config_bytes)
    for kind in INPUT_KINDS:
        digest.update(identities[kind]["sha256"].encode("ascii"))
    return f"{name}-{digest.hexdigest()[:16]}"
