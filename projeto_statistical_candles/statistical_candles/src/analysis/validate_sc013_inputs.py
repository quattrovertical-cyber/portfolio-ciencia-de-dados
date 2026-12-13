"""SC-013.G0: read-only independent CP-030 input validation; no RNG or replicas."""
from pathlib import Path
from itertools import product
import hashlib
import json
import platform
import sys
import traceback
import os
from datetime import datetime, timezone
from importlib.metadata import version
from uuid import uuid4
import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[2]
SCALES = {f"M{w}": w for w in (5, 15, 30, 60, 120)}
BLOCKS = tuple(SCALES.values())
METRICS = ("positive_move_rate", "negative_move_rate", "zero_move_rate",
           "path_length_per_increment", "directional_efficiency", "alternation_rate",
           "max_positive_run_ratio", "max_negative_run_ratio")
MANIFEST = {
    "data/processed/m1.parquet": "9fd32720f1780fc8654d37c51212a9ee995277f1",
    "data/processed/window_index/m5.parquet": "0b022de352cba94d85d67b52f92551175a00e024",
    "data/processed/window_index/m15.parquet": "7aa57f9cb8dc61f0202b8c421b48838b68627af3",
    "data/processed/window_index/m30.parquet": "dc0a57079aec247ab3e3cd111bf38f822e924f5a",
    "data/processed/window_index/m60.parquet": "49bc0fc67b1afd102c33ef4e0b22bf743b4a0fc1",
    "data/processed/window_index/m120.parquet": "729226b14b610a35dfdfa6ad900c2f4dcd27909b",
    "data/analysis/multiscale_features.parquet": "95eb4ec3d7d1bdfeb81f7b06839d56a063713b52",
    "data/analysis/null_models/block_shuffle_replicates.csv": "e4d3eb926d0a56b334f8ba3f3dfe6c78f98a9a48",
    "data/analysis/null_models/block_boundary_contamination_coverage.csv": "8170d976e9e444325d9bb9729e7e31ff1c7508f0",
    "data/analysis/null_models/block_boundary_contamination_metrics.csv": "79cc9787f207d5ae1d56a34a5ac393289b58b8d5",
    "src/analysis/audit_block_boundary_contamination.py": "1141a7483a44f87b0f66392ee0dbef08994542b1",
}
CSV_DIR = ROOT / "data/analysis/null_models"
META = ["segment_count", "block_count", "artificial_joins", "short_final_blocks"]


def require(condition, message):
    if not condition:
        raise ValueError(message)


def blob(data):
    return hashlib.sha1(b"blob " + str(len(data)).encode("ascii") + b"\0" + data).hexdigest()


def verify_manifest():
    modes = {}
    for name, expected in MANIFEST.items():
        data = (ROOT / name).read_bytes()
        raw = blob(data)
        if raw == expected:
            mode = "exact"
        elif name.endswith((".csv", ".py")) and blob(data.replace(b"\r\n", b"\n")) == expected:
            mode = "CRLF_to_LF"
        else:
            raise ValueError(f"Blob mismatch: {name}: {raw} != {expected}")
        modes[name] = mode
    return modes


def exact_keys(frame, columns, domains, label):
    require(not frame[columns].isna().any().any(), f"{label}: null key")
    require(not frame.duplicated(columns).any(), f"{label}: duplicate key")
    actual = set(frame[columns].itertuples(index=False, name=None))
    expected = set(product(*domains))
    require(actual == expected, f"{label}: missing={len(expected-actual)}, extra={len(actual-expected)}")


def validate():
    modes = verify_manifest()
    m1 = pd.read_parquet(ROOT / "data/processed/m1.parquet", columns=["datetime", "close"])
    require(len(m1) == 100000, "M1 row count")
    dates = m1.datetime
    close = m1.close.to_numpy(dtype=np.float64)
    require(not dates.isna().any() and dates.is_monotonic_increasing and dates.is_unique,
            "M1 timestamps not strictly increasing")
    deltas = np.diff(close)
    require(np.isfinite(close).all() and np.isfinite(deltas).all(), "Nonfinite prices/increments")
    valid = dates.diff().iloc[1:].eq(pd.Timedelta(minutes=1)).to_numpy(dtype=bool)
    invalid_prefix = np.r_[0, np.cumsum(~valid, dtype=np.int64)]
    features = pd.read_parquet(ROOT / "data/analysis/multiscale_features.parquet",
                               columns=["scale", "start_index"])
    require(len(features) == 483575 and not features.isna().any().any(), "Feature dimensions/null keys")
    require(set(features.scale) == set(SCALES), "Unexpected feature scales")
    require(not features.duplicated(["scale", "start_index"]).any(), "Duplicate feature keys")
    common = None
    counts = {}
    for scale, w in SCALES.items():
        idx = pd.read_parquet(ROOT / f"data/processed/window_index/{scale.lower()}.parquet")
        require(not idx[["start_index", "end_index", "scale", "observations"]].isna().any().any(),
                f"{scale}: null index fields")
        require(set(idx.scale) == {scale}, f"{scale}: invalid scale")
        require(pd.api.types.is_integer_dtype(idx.start_index), f"{scale}: start dtype")
        starts = idx.start_index.to_numpy(dtype=np.int64)
        require(len(np.unique(starts)) == len(starts), f"{scale}: duplicate start")
        require(((starts >= 0) & (starts + w <= len(m1))).all(), f"{scale}: out of bounds")
        require((idx.end_index.to_numpy() == starts + w - 1).all(), f"{scale}: end index")
        require((idx.observations == w).all(), f"{scale}: observations")
        require((invalid_prefix[starts + w - 1] == invalid_prefix[starts]).all(), f"{scale}: gap")
        fs = features.loc[features.scale == scale, "start_index"]
        require(pd.api.types.is_integer_dtype(fs), f"{scale}: feature start dtype")
        require(set(fs) == set(starts), f"{scale}: index/feature mismatch")
        common = set(starts) if common is None else common.intersection(starts)
        counts[scale] = len(starts)
    require(len(common) == 91313, "Common starts count")
    source = pd.read_csv(CSV_DIR / "block_shuffle_replicates.csv")
    cov = pd.read_csv(CSV_DIR / "block_boundary_contamination_coverage.csv")
    met = pd.read_csv(CSV_DIR / "block_boundary_contamination_metrics.csv")
    # Source metric names need not match the audit metric names; verify its observed
    # eight-name domain, while freezing the full audit key universe explicitly.
    source_names = tuple(sorted(source.metric.dropna().unique()))
    require(len(source_names) == 8, "Source metric domain size")
    reps = range(1, 201)
    exact_keys(source, ["block_size", "replicate", "scale", "metric"],
               [BLOCKS, reps, SCALES, source_names], "source")
    exact_keys(cov, ["block_size", "replicate", "scale"],
               [BLOCKS, reps, (*SCALES, "ALL_SCALES")], "coverage")
    exact_keys(met, ["block_size", "replicate", "scale", "group", "metric"],
               [BLOCKS, reps, SCALES, ("clean", "contaminated"), METRICS], "metrics")
    for label, frame in (("source", source), ("coverage", cov), ("metrics", met)):
        require(not np.isinf(frame.select_dtypes(include="number").to_numpy(dtype=float)).any(),
                f"{label}: infinity")
    require(not source[META].isna().any().any(), "Missing source metadata")
    require((source[META] >= 0).all().all(), "Negative source metadata")
    require((source[META] % 1 == 0).all().all(), "Noninteger source metadata")
    require((source.groupby(["block_size", "replicate"])[META].nunique() == 1).all().all(),
            "Inconsistent source metadata")
    require((cov.window_count == len(common)).all(), "Coverage window count")
    require((cov.clean_windows + cov.contaminated_windows == cov.window_count).all(), "Coverage closure")
    require((cov.zero_boundary_windows == cov.clean_windows).all(), "Coverage zero count")
    require((cov[["clean_windows", "contaminated_windows", "boundary_count"]] >= 0).all().all(),
            "Negative coverage count")
    keys = ["block_size", "replicate", "scale"]
    expected_groups = cov.set_index(keys)[["clean_windows", "contaminated_windows"]]
    for group, column in (("clean", "clean_windows"), ("contaminated", "contaminated_windows")):
        rows = met.loc[met.group == group]
        expected = expected_groups[column].reindex(pd.MultiIndex.from_frame(rows[keys])).to_numpy()
        require(np.array_equal(rows.window_count.to_numpy(), expected), f"{group}: group count")
    for column in ("original_valid_count", "synthetic_valid_count"):
        require(((met[column] >= 0) & (met[column] <= met.window_count)).all(), f"{column}: bounds")
    return {"status": "PASS", "scope": "CP-030 input preflight only",
                      "blob_modes": modes, "m1": len(m1), "valid_increments": int(valid.sum()),
                      "scale_rows": counts, "common_starts": len(common),
                      "source_rows": len(source), "coverage_rows": len(cov),
                      "metric_rows": len(met), "replicas_executed": 0}


def main():
    started = datetime.now(timezone.utc)
    report = {
        "schema_version": 1,
        "started_utc": started.isoformat(),
        "scope": "CP-030 input preflight only",
        "replicas_executed": 0,
        "environment": {"python": sys.version, "platform": platform.platform(),
                        "machine": platform.machine(), "numpy": np.__version__,
                        "pandas": pd.__version__},
        "expected_git_blobs": MANIFEST,
        "validator_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
    }
    try:
        report["environment"]["pyarrow"] = version("pyarrow")
        lock = ROOT.parents[1] / "uv.lock"
        report["lock_sha256"] = hashlib.sha256(lock.read_bytes()).hexdigest()
        report.update(validate())
    except Exception as exc:
        report.update(status="FAIL", error_type=type(exc).__name__,
                      error=str(exc), traceback=traceback.format_exc())
    report["finished_utc"] = datetime.now(timezone.utc).isoformat()
    output = ROOT / "data/analysis/independent_reproduction/preflight"
    output.mkdir(parents=True, exist_ok=True)
    name = started.strftime("%Y%m%dT%H%M%S%fZ") + "_" + uuid4().hex
    destination = output / (name + ".json")
    temporary = output / (name + ".tmp")
    serialized = json.dumps(report, indent=2, ensure_ascii=True, allow_nan=False) + "\n"
    with temporary.open("x", encoding="utf-8", newline="\n") as stream:
        stream.write(serialized)
        stream.flush()
        os.fsync(stream.fileno())
    temporary.rename(destination)
    if destination.read_bytes() != serialized.encode("utf-8"):
        raise OSError("Persisted report readback mismatch")
    print(serialized, end="")
    print("Report:", destination)
    print("Report SHA256:", hashlib.sha256(destination.read_bytes()).hexdigest())
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
