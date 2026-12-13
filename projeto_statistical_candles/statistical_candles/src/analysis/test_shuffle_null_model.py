
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURAÇÃO
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

M1_FILE = ROOT / "data" / "processed" / "m1.parquet"

INDEX_DIR = ROOT / "data" / "processed" / "window_index"

FEATURE_FILE = (
    ROOT / "data" / "analysis" / "multiscale_features.parquet"
)

OUTPUT_DIR = (
    ROOT / "data" / "analysis" / "null_models"
)

OUTPUT_REPLICATES = (
    OUTPUT_DIR / "trajectory_shuffle_replicates.csv"
)

OUTPUT_COMPARISON = (
    OUTPUT_DIR / "trajectory_shuffle_comparison.csv"
)

SCALES = {
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "M60": 60,
    "M120": 120,
}

N_REPLICATES = 30
BATCH_SIZE = 4096
RANDOM_SEED = 20261213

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


# ============================================================
# FUNÇÕES
# ============================================================

def calculate_max_run(signs, target):
    mask = signs == target

    padded = np.pad(
        mask,
        ((0, 0), (1, 1)),
        constant_values=False,
    )

    changes = np.diff(
        padded.astype(np.int8),
        axis=1,
    )

    starts = np.where(changes == 1)
    ends = np.where(changes == -1)

    lengths = ends[1] - starts[1]

    result = np.zeros(
        signs.shape[0],
        dtype=np.int32,
    )

    if len(starts[0]):
        np.maximum.at(
            result,
            starts[0],
            lengths,
        )

    return result


def calculate_metrics(deltas):
    signs = np.sign(deltas).astype(np.int8)

    increments = deltas.shape[1]

    positive = signs > 0
    negative = signs < 0
    zero = signs == 0

    positive_moves = positive.sum(axis=1)
    negative_moves = negative.sum(axis=1)
    zero_moves = zero.sum(axis=1)

    nonzero_moves = positive_moves + negative_moves

    path_length = np.abs(deltas).sum(axis=1)

    net_displacement = deltas.sum(axis=1)

    directional_efficiency = np.divide(
        np.abs(net_displacement),
        path_length,
        out=np.zeros(len(deltas), dtype=float),
        where=path_length > 0,
    )

    # Conta alternâncias ignorando movimentos nulos.
    positions = np.arange(increments)

    last_idx = np.maximum.accumulate(
        np.where(signs != 0, positions, -1),
        axis=1,
    )

    safe_idx = np.maximum(last_idx, 0)

    last_sign = np.take_along_axis(
        signs,
        safe_idx,
        axis=1,
    )

    transitions = (
        (last_idx[:, 1:] != last_idx[:, :-1])
        & (last_idx[:, 1:] >= 0)
        & (last_idx[:, :-1] >= 0)
        & (last_sign[:, 1:] != last_sign[:, :-1])
    )

    alternations = transitions.sum(axis=1)

    opportunities = np.maximum(
        nonzero_moves - 1,
        0,
    )

    alternation_rate = np.divide(
        alternations,
        opportunities,
        out=np.full(len(deltas), np.nan),
        where=opportunities > 0,
    )

    max_positive_run = calculate_max_run(
        signs,
        1,
    )

    max_negative_run = calculate_max_run(
        signs,
        -1,
    )

    return {
        "positive_move_rate": positive_moves / increments,
        "negative_move_rate": negative_moves / increments,
        "zero_move_rate": zero_moves / increments,
        "path_length_per_increment": path_length / increments,
        "directional_efficiency": directional_efficiency,
        "alternation_rate": alternation_rate,
        "max_positive_run_ratio": max_positive_run / increments,
        "max_negative_run_ratio": max_negative_run / increments,
    }


def summarize_arrays(arrays):
    rows = []

    for metric, values in arrays.items():

        values = np.concatenate(values)

        rows.append({
            "metric": metric,
            "mean": np.nanmean(values),
            "median": np.nanmedian(values),
            "valid_count": np.isfinite(values).sum(),
        })

    return rows


def calculate_original_summary(features, common_starts):

    matched = features[
        features["start_index"].isin(common_starts)
    ].copy()

    increments = (
        matched["observations"].to_numpy(dtype=float) - 1
    )

    nonzero = (
        matched["positive_moves"].to_numpy()
        + matched["negative_moves"].to_numpy()
    )

    opportunities = np.maximum(nonzero - 1, 0)

    matched["positive_move_rate"] = (
        matched["positive_moves"] / increments
    )

    matched["negative_move_rate"] = (
        matched["negative_moves"] / increments
    )

    matched["zero_move_rate"] = (
        matched["zero_moves"] / increments
    )

    matched["path_length_per_increment"] = (
        matched["path_length"] / increments
    )

    matched["directional_efficiency"] = (
        matched["directional_efficiency"]
    )

    matched["alternation_rate"] = np.divide(
        matched["alternations"].to_numpy(dtype=float),
        opportunities,
        out=np.full(len(matched), np.nan),
        where=opportunities > 0,
    )

    matched["max_positive_run_ratio"] = (
        matched["max_positive_run"] / increments
    )

    matched["max_negative_run_ratio"] = (
        matched["max_negative_run"] / increments
    )

    rows = []

    for scale in SCALES:

        group = matched[
            matched["scale"] == scale
        ]

        for metric in METRICS:

            values = group[metric].to_numpy(dtype=float)

            rows.append({
                "scale": scale,
                "metric": metric,
                "mean": np.nanmean(values),
                "median": np.nanmedian(values),
                "valid_count": np.isfinite(values).sum(),
            })

    return pd.DataFrame(rows)


def calculate_shuffle_replicate(
    synthetic_deltas,
    starts,
    window_size,
):
    arrays = {
        metric: []
        for metric in METRICS
    }

    increment_count = window_size - 1

    for batch_start in range(
        0,
        len(starts),
        BATCH_SIZE,
    ):

        batch_starts = starts[
            batch_start:batch_start + BATCH_SIZE
        ]

        positions = (
            batch_starts[:, None]
            + np.arange(increment_count)
        )

        delta_windows = synthetic_deltas[positions]

        metrics = calculate_metrics(delta_windows)

        for metric, values in metrics.items():
            arrays[metric].append(values)

    return summarize_arrays(arrays)


# ============================================================
# PROCESSAMENTO
# ============================================================

def main():

    print("=" * 65)
    print("MODELO NULO: EMBARALHAMENTO DOS INCREMENTOS M1")
    print("=" * 65)

    m1 = pd.read_parquet(M1_FILE)

    features = pd.read_parquet(FEATURE_FILE)

    close = m1["close"].to_numpy(dtype=float)

    datetime = pd.to_datetime(m1["datetime"])

    original_deltas = np.diff(close)

    valid_increments = (
        datetime.diff()
        .iloc[1:]
        .eq(pd.Timedelta(minutes=1))
        .to_numpy()
    )

    valid_deltas = original_deltas[valid_increments]

    print(f"\nRegistros M1: {len(close):,}")
    print(f"Incrementos M1 válidos: {len(valid_deltas):,}")

    # Inícios comuns às cinco escalas.
    common_counts = (
        features.groupby("start_index")["scale"]
        .nunique()
    )

    common_starts = common_counts[
        common_counts == len(SCALES)
    ].index.to_numpy(dtype=int)

    print(f"Inícios comuns: {len(common_starts):,}")

    original = calculate_original_summary(
        features,
        common_starts,
    )

    # Carregar índices das cinco escalas.
    scale_starts = {}

    for scale, window_size in SCALES.items():

        index_file = (
            INDEX_DIR / f"{scale.lower()}.parquet"
        )

        index = pd.read_parquet(index_file)

        selected = index[
            index["start_index"].isin(common_starts)
        ]

        starts = selected["start_index"].to_numpy(dtype=int)

        if len(starts) != len(common_starts):
            raise ValueError(
                f"Quantidade de janelas incorreta em {scale}."
            )

        scale_starts[scale] = starts

        print(
            f"{scale}: {len(starts):,} janelas"
        )

    rng = np.random.default_rng(RANDOM_SEED)

    replicate_rows = []

    # --------------------------------------------------------
    # SIMULAÇÕES
    # --------------------------------------------------------

    for replicate in range(1, N_REPLICATES + 1):

        print(
            f"\nSimulação {replicate}/{N_REPLICATES}"
        )

        # Preserva exatamente a distribuição empírica
        # dos incrementos válidos, destruindo sua ordem.
        shuffled = rng.permutation(valid_deltas)

        synthetic_deltas = np.zeros(
            len(original_deltas),
            dtype=float,
        )

        synthetic_deltas[valid_increments] = shuffled

        for scale, window_size in SCALES.items():

            print(f"  {scale}...", end=" ", flush=True)

            summary = calculate_shuffle_replicate(
                synthetic_deltas,
                scale_starts[scale],
                window_size,
            )

            for row in summary:

                replicate_rows.append({
                    "replicate": replicate,
                    "scale": scale,
                    **row,
                })

            print("concluído")

    # --------------------------------------------------------
    # RESULTADOS DAS SIMULAÇÕES
    # --------------------------------------------------------

    replicates = pd.DataFrame(replicate_rows)

    comparison_rows = []

    for _, original_row in original.iterrows():

        scale = original_row["scale"]
        metric = original_row["metric"]

        simulated = replicates[
            (replicates["scale"] == scale)
            & (replicates["metric"] == metric)
        ]

        for statistic in ["mean", "median"]:

            values = simulated[statistic].to_numpy(dtype=float)

            observed = original_row[statistic]

            comparison_rows.append({
                "scale": scale,
                "metric": metric,
                "statistic": statistic,
                "original": observed,
                "shuffle_mean": np.mean(values),
                "shuffle_std": np.std(values, ddof=1),
                "shuffle_q05": np.quantile(values, 0.05),
                "shuffle_q95": np.quantile(values, 0.95),
                "shuffle_percentile": (
                    np.mean(values <= observed) * 100
                ),
            })

    comparison = pd.DataFrame(comparison_rows)

    # --------------------------------------------------------
    # EXPORTAÇÃO
    # --------------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    replicates.to_csv(
        OUTPUT_REPLICATES,
        index=False,
        float_format="%.12f",
    )

    comparison.to_csv(
        OUTPUT_COMPARISON,
        index=False,
        float_format="%.12f",
    )

    print("\n" + "=" * 65)
    print("RESULTADO")
    print("=" * 65)

    print(f"Simulações: {N_REPLICATES}")
    print(f"Escalas: {len(SCALES)}")
    print(f"Métricas: {len(METRICS)}")

    print("\nArquivos gerados:")
    print(OUTPUT_REPLICATES)
    print(OUTPUT_COMPARISON)

    print("\nMODELO NULO CONCLUÍDO.")


if __name__ == "__main__":
    main()
