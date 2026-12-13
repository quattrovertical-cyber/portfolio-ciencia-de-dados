from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURAÇÃO
# ============================================================

ROOT = Path(__file__).resolve().parents[2]
M1_FILE = ROOT / "data" / "processed" / "m1.parquet"
INDEX_DIR = ROOT / "data" / "processed" / "window_index"
FEATURE_FILE = ROOT / "data" / "analysis" / "multiscale_features.parquet"
OUTPUT_DIR = ROOT / "data" / "analysis" / "null_models"

OUTPUT_REPLICATES = OUTPUT_DIR / "conditional_shuffle_replicates.csv"
OUTPUT_COMPARISON = OUTPUT_DIR / "conditional_shuffle_comparison.csv"

SCALES = {"M5": 5, "M15": 15, "M30": 30, "M60": 60, "M120": 120}
METRICS = [
    "positive_move_rate",
    "negative_move_rate",
    "zero_move_rate",
    "path_length_per_increment",
    "directional_efficiency",
    "alternation_rate",
    "max_positive_run_ratio",
    "max_negative_run_ratio",
]

N_REPLICATES = 200
BATCH_SIZE = 4096
RANDOM_SEED = 20261214

# A: mantém magnitude e zeros nas posições originais; permuta sinais não nulos.
# B: mantém sinais e zeros nas posições originais; permuta magnitudes não nulas.
MODEL_A = "A_sign_shuffle"
MODEL_B = "B_magnitude_shuffle"


# ============================================================
# MÉTRICAS
# ============================================================

def calculate_max_run(signs: np.ndarray, target: int) -> np.ndarray:
    mask = signs == target
    padded = np.pad(mask, ((0, 0), (1, 1)), constant_values=False)
    changes = np.diff(padded.astype(np.int8), axis=1)
    starts = np.where(changes == 1)
    ends = np.where(changes == -1)
    lengths = ends[1] - starts[1]
    result = np.zeros(signs.shape[0], dtype=np.int32)
    if len(starts[0]):
        np.maximum.at(result, starts[0], lengths)
    return result


def calculate_metrics(deltas: np.ndarray) -> dict[str, np.ndarray]:
    signs = np.sign(deltas).astype(np.int8)
    increments = deltas.shape[1]

    positive_moves = (signs > 0).sum(axis=1)
    negative_moves = (signs < 0).sum(axis=1)
    zero_moves = (signs == 0).sum(axis=1)
    nonzero_moves = positive_moves + negative_moves

    path_length = np.abs(deltas).sum(axis=1)
    net_displacement = deltas.sum(axis=1)
    directional_efficiency = np.divide(
        np.abs(net_displacement),
        path_length,
        out=np.zeros(len(deltas), dtype=float),
        where=path_length > 0,
    )

    # Conta mudanças de sinal entre movimentos não nulos, ignorando zeros.
    positions = np.arange(increments)
    last_idx = np.maximum.accumulate(
        np.where(signs != 0, positions, -1), axis=1
    )
    safe_idx = np.maximum(last_idx, 0)
    last_sign = np.take_along_axis(signs, safe_idx, axis=1)
    transitions = (
        (last_idx[:, 1:] != last_idx[:, :-1])
        & (last_idx[:, 1:] >= 0)
        & (last_idx[:, :-1] >= 0)
        & (last_sign[:, 1:] != last_sign[:, :-1])
    )
    alternations = transitions.sum(axis=1)
    opportunities = np.maximum(nonzero_moves - 1, 0)
    alternation_rate = np.divide(
        alternations,
        opportunities,
        out=np.full(len(deltas), np.nan, dtype=float),
        where=opportunities > 0,
    )

    return {
        "positive_move_rate": positive_moves / increments,
        "negative_move_rate": negative_moves / increments,
        "zero_move_rate": zero_moves / increments,
        "path_length_per_increment": path_length / increments,
        "directional_efficiency": directional_efficiency,
        "alternation_rate": alternation_rate,
        "max_positive_run_ratio": calculate_max_run(signs, 1) / increments,
        "max_negative_run_ratio": calculate_max_run(signs, -1) / increments,
    }


def summarize_batches(starts: np.ndarray, window_size: int,
                      synthetic_deltas: np.ndarray) -> list[dict]:
    collected = {metric: [] for metric in METRICS}
    increment_count = window_size - 1

    for offset in range(0, len(starts), BATCH_SIZE):
        batch_starts = starts[offset:offset + BATCH_SIZE]
        positions = batch_starts[:, None] + np.arange(increment_count)
        delta_windows = synthetic_deltas[positions]
        metrics = calculate_metrics(delta_windows)
        for metric, values in metrics.items():
            collected[metric].append(values)

    rows = []
    for metric, chunks in collected.items():
        values = np.concatenate(chunks)
        rows.append({
            "metric": metric,
            "mean": float(np.nanmean(values)),
            "median": float(np.nanmedian(values)),
            "valid_count": int(np.isfinite(values).sum()),
        })
    return rows


def calculate_original_summary(features: pd.DataFrame,
                               common_starts: np.ndarray) -> pd.DataFrame:
    matched = features[features["start_index"].isin(common_starts)].copy()
    increments = matched["observations"].to_numpy(dtype=float) - 1
    nonzero = (
        matched["positive_moves"].to_numpy()
        + matched["negative_moves"].to_numpy()
    )
    opportunities = np.maximum(nonzero - 1, 0)

    matched["positive_move_rate"] = matched["positive_moves"] / increments
    matched["negative_move_rate"] = matched["negative_moves"] / increments
    matched["zero_move_rate"] = matched["zero_moves"] / increments
    matched["path_length_per_increment"] = matched["path_length"] / increments
    matched["alternation_rate"] = np.divide(
        matched["alternations"].to_numpy(dtype=float),
        opportunities,
        out=np.full(len(matched), np.nan),
        where=opportunities > 0,
    )
    matched["max_positive_run_ratio"] = matched["max_positive_run"] / increments
    matched["max_negative_run_ratio"] = matched["max_negative_run"] / increments

    rows = []
    for scale in SCALES:
        group = matched[matched["scale"] == scale]
        for metric in METRICS:
            values = group[metric].to_numpy(dtype=float)
            rows.append({
                "scale": scale,
                "metric": metric,
                "mean": float(np.nanmean(values)),
                "median": float(np.nanmedian(values)),
                "valid_count": int(np.isfinite(values).sum()),
            })
    return pd.DataFrame(rows)


def assert_invariant_summary(summary: list[dict],
                             original: pd.DataFrame,
                             model: str,
                             scale: str) -> None:
    """Falha se uma randomização alterar métricas que deve preservar."""
    if model == MODEL_A:
        invariant_metrics = ["path_length_per_increment"]
    else:
        invariant_metrics = [
            "positive_move_rate",
            "negative_move_rate",
            "zero_move_rate",
            "alternation_rate",
            "max_positive_run_ratio",
            "max_negative_run_ratio",
        ]

    observed = original[original["scale"] == scale].set_index("metric")
    simulated = {row["metric"]: row for row in summary}

    for metric in invariant_metrics:
        expected = observed.loc[metric]
        actual = simulated[metric]

        for statistic in ("mean", "median"):
            if not np.isclose(
                float(actual[statistic]),
                float(expected[statistic]),
                rtol=1e-10,
                atol=1e-12,
                equal_nan=True,
            ):
                raise AssertionError(
                    f"Invariância violada: {model}, {scale}, "
                    f"{metric}, {statistic}: "
                    f"original={expected[statistic]}, "
                    f"simulado={actual[statistic]}"
                )

        if int(actual["valid_count"]) != int(expected["valid_count"]):
            raise AssertionError(
                f"Contagem válida alterada: {model}, {scale}, {metric}."
            )


# ============================================================
# RANDOMIZAÇÕES CONTROLADAS
# ============================================================

def make_sign_shuffle(valid_deltas: np.ndarray,
                      rng: np.random.Generator) -> np.ndarray:
    """Randomiza sinais não nulos; mantém magnitudes e zeros por posição."""
    result = valid_deltas.copy()
    nonzero = valid_deltas != 0
    shuffled_signs = rng.permutation(np.sign(valid_deltas[nonzero]))
    result[nonzero] = np.abs(valid_deltas[nonzero]) * shuffled_signs

    if not np.array_equal(np.abs(result), np.abs(valid_deltas)):
        raise AssertionError("Experimento A alterou magnitudes ou posições de zeros.")
    if not np.array_equal(np.sort(np.sign(result[nonzero])),
                          np.sort(np.sign(valid_deltas[nonzero]))):
        raise AssertionError("Experimento A não preservou a contagem de sinais.")
    return result


def make_magnitude_shuffle(valid_deltas: np.ndarray,
                           rng: np.random.Generator) -> np.ndarray:
    """Randomiza magnitudes não nulas; mantém sinais e zeros por posição."""
    result = valid_deltas.copy()
    nonzero = valid_deltas != 0
    shuffled_magnitudes = rng.permutation(np.abs(valid_deltas[nonzero]))
    result[nonzero] = np.sign(valid_deltas[nonzero]) * shuffled_magnitudes

    if not np.array_equal(np.sign(result), np.sign(valid_deltas)):
        raise AssertionError("Experimento B alterou sinais ou posições de zeros.")
    if not np.array_equal(np.sort(np.abs(result[nonzero])),
                          np.sort(np.abs(valid_deltas[nonzero]))):
        raise AssertionError("Experimento B não preservou a distribuição de magnitudes.")
    return result


def embed_valid_increments(valid_values: np.ndarray,
                           valid_mask: np.ndarray,
                           total_size: int) -> np.ndarray:
    result = np.zeros(total_size, dtype=float)
    result[valid_mask] = valid_values
    return result


# ============================================================
# EXECUÇÃO
# ============================================================

def main() -> None:
    print("=" * 72)
    print("MODELOS NULOS CONDICIONAIS: RANDOMIZAÇÃO DE SINAIS E MAGNITUDES")
    print("=" * 72)

    m1 = pd.read_parquet(M1_FILE)
    features = pd.read_parquet(FEATURE_FILE)

    close = m1["close"].to_numpy(dtype=float)
    datetimes = pd.to_datetime(m1["datetime"])
    original_deltas = np.diff(close)

    valid_mask = (
        datetimes.diff().iloc[1:]
        .eq(pd.Timedelta(minutes=1))
        .to_numpy()
    )
    valid_deltas = original_deltas[valid_mask]
    nonzero_count = int(np.count_nonzero(valid_deltas))

    print(f"Registros M1: {len(close):,}")
    print(f"Incrementos M1 temporalmente válidos: {len(valid_deltas):,}")
    print(f"Incrementos não nulos: {nonzero_count:,}")
    print(f"Incrementos nulos: {len(valid_deltas) - nonzero_count:,}")

    common_counts = features.groupby("start_index")["scale"].nunique()
    common_starts = common_counts[
        common_counts == len(SCALES)
    ].index.to_numpy(dtype=int)
    print(f"Inícios comuns às cinco escalas: {len(common_starts):,}")

    original = calculate_original_summary(features, common_starts)

    scale_starts = {}
    for scale, window_size in SCALES.items():
        index = pd.read_parquet(INDEX_DIR / f"{scale.lower()}.parquet")
        selected = index[index["start_index"].isin(common_starts)]
        starts = selected["start_index"].to_numpy(dtype=int)
        if len(starts) != len(common_starts):
            raise ValueError(f"Quantidade incorreta de janelas em {scale}.")
        scale_starts[scale] = starts
        print(f"{scale}: {len(starts):,} janelas pareadas")

    rng = np.random.default_rng(RANDOM_SEED)
    replicate_rows = []

    for model in (MODEL_A, MODEL_B):
        print(f"\nINICIANDO {model}: {N_REPLICATES} simulações")

        for replicate in range(1, N_REPLICATES + 1):
            if model == MODEL_A:
                randomized_valid = make_sign_shuffle(valid_deltas, rng)
            else:
                randomized_valid = make_magnitude_shuffle(valid_deltas, rng)

            synthetic_deltas = embed_valid_increments(
                randomized_valid, valid_mask, len(original_deltas)
            )

            for scale, window_size in SCALES.items():
                summary = summarize_batches(
                    scale_starts[scale], window_size, synthetic_deltas
                )
                assert_invariant_summary(summary, original, model, scale)
                for row in summary:
                    replicate_rows.append({
                        "model": model,
                        "replicate": replicate,
                        "scale": scale,
                        **row,
                    })

            if replicate % 10 == 0 or replicate == N_REPLICATES:
                print(f"  Simulação {replicate}/{N_REPLICATES} concluída")

    replicates = pd.DataFrame(replicate_rows)
    comparison_rows = []

    for _, observed_row in original.iterrows():
        scale = observed_row["scale"]
        metric = observed_row["metric"]
        simulated = replicates[
            (replicates["scale"] == scale)
            & (replicates["metric"] == metric)
        ]

        for model in (MODEL_A, MODEL_B):
            model_values = simulated[simulated["model"] == model]

            for statistic in ("mean", "median"):
                values = model_values[statistic].to_numpy(dtype=float)
                observed = float(observed_row[statistic])
                finite = values[np.isfinite(values)]

                comparison_rows.append({
                    "model": model,
                    "scale": scale,
                    "metric": metric,
                    "statistic": statistic,
                    "original": observed,
                    "null_mean": float(np.mean(finite)),
                    "null_std": float(np.std(finite, ddof=1)),
                    "null_q05": float(np.quantile(finite, 0.05)),
                    "null_q95": float(np.quantile(finite, 0.95)),
                    "empirical_percentile": float(np.mean(finite <= observed) * 100),
                    "replicates": int(len(finite)),
                })

    comparison = pd.DataFrame(comparison_rows)
    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    replicates.to_csv(OUTPUT_REPLICATES, index=False, float_format="%.12f")
    comparison.to_csv(OUTPUT_COMPARISON, index=False, float_format="%.12f")

    print("\n" + "=" * 72)
    print("EXPERIMENTOS CONCLUÍDOS")
    print("=" * 72)
    print(f"Simulações por modelo: {N_REPLICATES}")
    print(f"Modelos: {MODEL_A}, {MODEL_B}")
    print(f"Métricas: {len(METRICS)}")
    print(f"Linhas de réplicas: {len(replicates):,}")
    print(f"Linhas de comparação: {len(comparison):,}")
    print(f"Arquivo: {OUTPUT_REPLICATES}")
    print(f"Arquivo: {OUTPUT_COMPARISON}")


if __name__ == "__main__":
    main()
