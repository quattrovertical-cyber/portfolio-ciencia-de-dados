"""Initialize observable local artifacts for an investigation run."""

from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
from pathlib import Path
import tomllib
from typing import Any


class BootstrapError(ValueError):
    """Raised when a bootstrap configuration cannot declare a valid run."""


@dataclass(frozen=True)
class RunConfig:
    """The minimal, versioned declaration needed to start an investigation run."""

    name: str
    fixture_path: Path
    artifact_root: Path
    config_path: Path


def initialize_investigation_run(config_path: Path) -> dict[str, Any]:
    """Read one TOML declaration and persist its observable local run record."""
    config = _read_config(config_path)
    config_bytes = config.config_path.read_bytes()
    fixture_bytes = _read_fixture(config.fixture_path)
    run_id = _run_id(config.name, config_bytes, fixture_bytes)
    record_path = config.artifact_root / run_id / "run.json"

    result: dict[str, Any] = {
        "status": "initialized",
        "run_id": run_id,
        "run_name": config.name,
        "fixture_sha256": _sha256(fixture_bytes),
        "artifact": {
            "record_path": str(record_path),
            "config_sha256": _sha256(config_bytes),
            "fixture_sha256": _sha256(fixture_bytes),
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
        fixture_path = run["fixture_path"]
        artifact_root = run["artifact_root"]
    except (KeyError, TypeError, tomllib.TOMLDecodeError) as error:
        raise BootstrapError("Configuration must declare [run] name, fixture_path and artifact_root") from error

    if not all(isinstance(value, str) and value for value in (name, fixture_path, artifact_root)):
        raise BootstrapError("Run name, fixture_path and artifact_root must be non-empty strings")

    return RunConfig(
        name=name,
        fixture_path=(resolved_config_path.parent / fixture_path).resolve(),
        artifact_root=(resolved_config_path.parent / artifact_root).resolve(),
        config_path=resolved_config_path,
    )


def _read_fixture(fixture_path: Path) -> bytes:
    """Confirm that the declared synthetic fixture exists before recording the run."""
    if not fixture_path.is_file():
        raise BootstrapError(f"Fixture file does not exist: {fixture_path}")
    return fixture_path.read_bytes()


def _run_id(name: str, config_bytes: bytes, fixture_bytes: bytes) -> str:
    """Derive a stable identity from the declared run and its versioned inputs."""
    digest = sha256(name.encode("utf-8") + config_bytes + fixture_bytes).hexdigest()[:16]
    return f"{name}-{digest}"


def _sha256(content: bytes) -> str:
    """Return the content hash used to identify a declared input."""
    return sha256(content).hexdigest()
