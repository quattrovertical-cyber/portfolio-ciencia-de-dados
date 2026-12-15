"""PRED-02: build the approved M1 supervised dataset without fitting a model."""
from pathlib import Path
import hashlib
import json
import sys
import time
from datetime import datetime, timezone
from uuid import uuid4

import numpy as np
import pandas as pd
import pyarrow

ROOT = Path(__file__).resolve().parents[2]
M1 = ROOT / "artifacts/processed/m1.parquet"
FEATURES = ROOT / "artifacts/analysis/multiscale_features.parquet"
OUT = ROOT / "artifacts/predictive/pred02"
META = ["window_id", "scale", "segment_id", "window_start", "window_end",
        "start_index", "end_index", "observations"]
X = [f"{p}_{s}" for p in ("close", "delta") for s in
     ("mean", "median", "std", "min", "max", "q05", "q25", "q50", "q75", "q95",
      "skewness", "excess_kurtosis")] + [
    "amplitude_total", "amplitude_positive", "amplitude_negative", "body_signed",
    "body_absolute", "close_position", "body_range_ratio", "upper_wick", "lower_wick",
    "net_displacement", "path_length", "directional_efficiency", "positive_moves",
    "negative_moves", "zero_moves", "alternations", "max_positive_move",
    "max_negative_move", "max_positive_run", "max_negative_run",
    "mean_abs_acceleration", "std_acceleration", "max_acceleration",
    "min_acceleration", "intensity_change", "std_abs_delta"]
EXTRA = ["target_index", "prediction_time", "target_time", "target_displacement"]
LOOKBACK, HORIZON = 15, 5
EXPECTED = {"m1": "9fd32720f1780fc8654d37c51212a9ee995277f1",
            "features": "95eb4ec3d7d1bdfeb81f7b06839d56a063713b52"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def hashes(path):
    sha = hashlib.sha256()
    git = hashlib.sha1()
    git.update(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            sha.update(chunk)
            git.update(chunk)
    return {"sha256": sha.hexdigest(), "git_blob": git.hexdigest()}


def progress(label, done, total, started):
    elapsed = time.perf_counter() - started
    fraction = done / total
    eta = f" ETA {elapsed * (1-fraction)/fraction:.1f}s" if done else ""
    print(f"{label} [{'#'*int(20*fraction):20s}] {done}/{total} etapas "
          f"{fraction:.0%} | {elapsed:.1f}s{eta}", flush=True)


def build(m1, features):
    require(len(X) == len(set(X)) == 50, "Manifesto X inválido")
    require(not features.columns.duplicated().any() and
            set(features.columns) == set(META + X), "Esquema de features divergente")
    require(len(m1) >= LOOKBACK + HORIZON, "Histórico insuficiente")
    times = pd.to_datetime(m1["datetime"])
    require(times.notna().all() and times.is_monotonic_increasing
            and times.is_unique and times.dt.tz is None, "Relógio M1 inválido")
    close = m1["close"].to_numpy(dtype=np.float64)
    require(np.isfinite(close).all(), "Fechamentos inválidos")
    segments = (times.diff() != pd.Timedelta(minutes=1)).cumsum().to_numpy()
    f = features.loc[features["scale"].eq("M15"), META + X].copy()
    require(len(f) > 0, "M15 ausente")
    for key in ("start_index", "end_index", "segment_id", "observations"):
        require(pd.api.types.is_integer_dtype(f[key]) and f[key].notna().all(),
                f"Metadado inteiro inválido: {key}")
    f = f.sort_values("end_index").reset_index(drop=True)
    i = f["end_index"].to_numpy(dtype=np.int64)
    start = f["start_index"].to_numpy(dtype=np.int64)
    require(np.all((start >= 0) & (i < len(m1)) & (i-start == LOOKBACK-1)),
            "Índices de entrada inválidos")
    require(f["window_id"].is_unique and f["end_index"].is_unique,
            "Janelas duplicadas")
    expected = np.arange(LOOKBACK-1, len(m1))
    expected = expected[segments[expected] == segments[expected-LOOKBACK+1]]
    require(np.array_equal(i, expected), "Universo M15 incompleto ou divergente")
    require(np.array_equal(f["segment_id"].to_numpy(), segments[i]) and
            f["observations"].eq(LOOKBACK).all(), "Segmentos/observações divergentes")
    require(np.array_equal(pd.to_datetime(f["window_start"]).to_numpy(),
                           times.iloc[start].to_numpy()) and
            np.array_equal(pd.to_datetime(f["window_end"]).to_numpy(),
                           times.iloc[i].to_numpy()), "Datas divergentes")
    require(f["window_id"].tolist() == [f"M15_{s:09d}" for s in start],
            "Identificadores divergentes")
    require(all(pd.api.types.is_numeric_dtype(f[c]) for c in X)
            and np.isfinite(f[X].to_numpy(dtype=np.float64)).all(),
            "Features não numéricas ou não finitas")
    target = i + HORIZON
    available = target < len(m1)
    continuous = np.zeros(len(i), dtype=bool)
    continuous[available] = segments[target[available]] == segments[i[available]]
    keep = available & continuous
    require(keep.any(), "Nenhuma amostra supervisionada elegível")
    result = f.loc[keep].reset_index(drop=True)
    j, t = i[keep], target[keep]
    result["target_index"] = t
    # Standard MT5 bar opening timestamp; no inferred timezone.
    result["prediction_time"] = times.iloc[j].to_numpy() + np.timedelta64(1, "m")
    result["target_time"] = times.iloc[t].to_numpy() + np.timedelta64(1, "m")
    result["target_displacement"] = close[t] - close[j]
    require(np.isfinite(result["target_displacement"]).all(), "Alvo não finito")
    require((result["target_time"]-result["prediction_time"]).eq(
        pd.Timedelta(minutes=HORIZON)).all(), "Horizonte incorreto")
    counts = {"m1_bars": len(m1), "m15_candidates": len(f),
              "excluded_end_of_series": int((~available).sum()),
              "excluded_future_gap": int((available & ~continuous).sum()),
              "eligible": len(result),
              "zero_targets": int(result["target_displacement"].eq(0).sum())}
    require(counts["eligible"] + counts["excluded_end_of_series"] +
            counts["excluded_future_gap"] == len(f), "Contagens divergentes")
    return result, counts


def self_test():
    # Two continuous segments, deliberate gap, zero and nonzero targets.
    times = pd.Series(pd.date_range("2026-01-01", periods=50, freq="min"))
    times.iloc[25:] += pd.Timedelta(minutes=10)
    close = np.arange(50, dtype=float)
    close[19] = close[14]
    m1 = pd.DataFrame({"datetime": times, "close": close})
    rows = []
    for a, b, seg in ((0, 25, 1), (25, 50, 2)):
        for i in range(a+14, b):
            rows.append([f"M15_{i-14:09d}", "M15", seg, times.iloc[i-14],
                         times.iloc[i], i-14, i, 15] + [float(i)]*50)
    f = pd.DataFrame(rows, columns=META+X)
    result, counts = build(m1, f)
    require(result["end_index"].tolist() == list(range(14,20))+list(range(39,45)),
            "Teste sintético: seleção")
    require(counts["excluded_future_gap"] == 5 and
            counts["excluded_end_of_series"] == 5 and counts["zero_targets"] == 1,
            "Teste sintético: exclusões")
    require(result.iloc[0]["target_displacement"] == 0 and
            result.iloc[1]["target_displacement"] == 5 and
            result.iloc[0]["prediction_time"] == times.iloc[14]+pd.Timedelta(minutes=1),
            "Teste sintético: alvo e disponibilidade")
    bad = f.copy()
    bad.loc[0, "window_end"] += pd.Timedelta(minutes=1)
    try:
        build(m1, bad)
    except ValueError as exc:
        require(str(exc) == "Datas divergentes", "Teste negativo: motivo incorreto")
    else:
        raise ValueError("Teste negativo não rejeitou data incorreta")


def main():
    started = time.perf_counter()
    run = OUT / (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") +
                 "_" + uuid4().hex[:8])
    run.mkdir(parents=True, exist_ok=False)
    report = {"schema": 1, "unit": "PRED-02", "status": "FAIL",
              "lookback": LOOKBACK, "horizon": HORIZON, "feature_columns": X,
              "metadata_columns": META + EXTRA[:-1], "target_column": EXTRA[-1],
              "timestamp_convention": "MT5 bar opening; close = opening + 1 minute; timezone unspecified",
              "timestamp_reference": "https://www.mql5.com/en/docs/constants/structures/mqlrates",
              "split": None, "python": sys.version, "numpy": np.__version__,
              "pandas": pd.__version__, "pyarrow": pyarrow.__version__}
    try:
        progress("Preparação", 0, 5, started)
        self_test()
        report["synthetic_alignment"] = "PASS"
        progress("Teste sintético", 1, 5, started)
        report["inputs"] = {key: hashes(path) for key, path in
                            (("m1", M1), ("features", FEATURES))}
        require(all(report["inputs"][k]["git_blob"] == v for k,v in EXPECTED.items()),
                "Entradas não correspondem aos blobs aprovados")
        report["executor"] = hashes(Path(__file__))
        m1 = pd.read_parquet(M1)
        features = pd.read_parquet(FEATURES, filters=[("scale", "==", "M15")])
        require(len(m1) == 100000 and len(features) == 98978, "Dimensões de origem divergentes")
        progress("Entradas verificadas", 2, 5, started)
        result, report["counts"] = build(m1, features)
        progress("Dataset construído", 3, 5, started)
        path = run / "supervised.parquet"
        result.to_parquet(path, index=False, compression="zstd")
        progress("Persistência", 4, 5, started)
        restored = pd.read_parquet(path)
        pd.testing.assert_frame_equal(result, restored, check_exact=True)
        require(all(hashes(path0) == report["inputs"][key] for key,path0 in
                    (("m1", M1), ("features", FEATURES))), "Entradas alteradas durante execução")
        report["output"] = {"file": path.name, "rows": len(restored),
                            "columns": len(restored.columns), **hashes(path)}
        report["status"] = "PASS"
    except Exception as exc:
        report["error"] = repr(exc)
        raise
    finally:
        report["wall_seconds"] = time.perf_counter()-started
        (run / "report.json").write_text(json.dumps(report, indent=2, ensure_ascii=False,
                                                   allow_nan=False), encoding="utf-8")
        print(f"Relatório: {run / 'report.json'}", flush=True)
    progress("Verificação concluída", 5, 5, started)
    print(json.dumps(report["counts"], indent=2), flush=True)


if __name__ == "__main__":
    main()
