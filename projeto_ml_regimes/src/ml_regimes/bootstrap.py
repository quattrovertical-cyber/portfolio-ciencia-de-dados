"""Initialize observable local artifacts for an investigation run."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import re
import tomllib
from typing import Any


PROJECT_ROOT = Path(__file__).resolve().parents[2]
LOCAL_ARTIFACT_ROOT = PROJECT_ROOT / "artifacts"


class BootstrapError(ValueError):
    """Raised when a bootstrap configuration cannot declare a valid run."""


@dataclass(frozen=True)
class RunConfig:
    """The minimal, versioned declaration needed to start an investigation run."""

    name: str
    input_path: Path
    origin: str
    artifact_root: Path
    config_path: Path


def initialize_investigation_run(config_path: Path) -> dict[str, Any]:
    """Read one TOML declaration and persist its observable local run record."""
    config = _read_config(config_path)
    config_bytes = config.config_path.read_bytes()
    from ml_regimes.ingestion import ingest_mt5_csv
    input_record = ingest_mt5_csv(config.input_path, config.origin)
    run_id = _run_id(config.name, config_bytes, input_record["input_identity"]["sha256"].encode())
    record_path = config.artifact_root / run_id / "run.json"

    result: dict[str, Any] = {
        "status": "initialized",
        "run_id": run_id,
        "run_name": config.name,
        "input_identity": input_record["input_identity"],
        "market_data": input_record["market_data"],
        "artifact": {
            "record_path": str(record_path),
            "config_sha256": _sha256(config_bytes),
            "input_record_path": input_record["artifact"]["record_path"],
        },
    }
    record_path.parent.mkdir(parents=True, exist_ok=True)
    record_path.write_text(
        json.dumps(result, ensure_ascii=False, indent=2, sort_keys=True) + "\n",
        encoding="utf-8",
    )
    return result


def _read_config(config_path: Path) -> RunConfig:
    """Load and resolve the small bootstrap configuration relative to its file."""
    resolved_config_path = config_path.resolve()
    if not resolved_config_path.is_file():
        raise BootstrapError(f"Configuration file does not exist: {resolved_config_path}")

    try:
        content = tomllib.loads(resolved_config_path.read_text(encoding="utf-8"))
        run = content["run"]
        name = run["name"]
        input_path = run["input_path"]
        origin = run["origin"]
        artifact_root = run["artifact_root"]
    except (KeyError, TypeError, tomllib.TOMLDecodeError) as error:
        raise BootstrapError("Configuration must declare [run] name, input_path, origin and artifact_root") from error

    if not all(isinstance(value, str) and value for value in (name, input_path, origin, artifact_root)):
        raise BootstrapError("Run name, input_path, origin and artifact_root must be non-empty strings")

    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_-]*", name):
        raise BootstrapError("Run name must contain only letters, digits, hyphens and underscores")

    resolved_artifact_root = (resolved_config_path.parent / artifact_root).resolve()
    if resolved_artifact_root != LOCAL_ARTIFACT_ROOT:
        raise BootstrapError(f"artifact_root must be the local ignored directory: {LOCAL_ARTIFACT_ROOT}")

    return RunConfig(
        name=name,
        input_path=(resolved_config_path.parent / input_path).resolve(),
        origin=origin,
        artifact_root=resolved_artifact_root,
        config_path=resolved_config_path,
    )




def _run_id(name: str, config_bytes: bytes, fixture_bytes: bytes) -> str:
    """Derive a stable identity from the declared run and its versioned inputs."""
    digest = sha256(name.encode("utf-8") + config_bytes + fixture_bytes).hexdigest()[:16]
    return f"{name}-{digest}"


def _sha256(content: bytes) -> str:
    """Return the content hash used to identify a declared input."""
    return sha256(content).hexdigest()
