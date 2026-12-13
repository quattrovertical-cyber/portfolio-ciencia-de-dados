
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

OUTPUT_DIR = ROOT / "data" / "analysis" / "null_models"

OUTPUT_REPLICATES = (
    OUTPUT_DIR / "trajectory_component_shuffle_replicates.csv"
)

OUTPUT_COMPARISON = (
    OUTPUT_DIR / "trajectory_component_shuffle_comparison.csv"
)

SCALES = {
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "M60": 60,
    "M120": 120,
}

EXPERIMENTS = ["A_sign_shuffle", "B_magnitude_shuffle"]

N_REPLICATES = 100
BATCH_SIZE = 4096
RANDOM_SEED = 20261214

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
# RANDOMIZAÇÃO CONTROLADA
# ============================================================

def shuffle_signs_only(valid_deltas, rng):
    """
    Experimento A.

    Preserva:
    - magnitude absoluta em cada posição;
    - quantidade total de sinais positivos;
    - quantidade total de sinais negativos;
    - posições dos incrementos nulos.

    Embaralha somente os sinais dos incrementos não nulos.
    """

    magnitudes = np.abs(valid_deltas)

    signs = np.sign(valid_deltas).astype(np.int8)

    nonzero_positions = np.flatnonzero(signs != 0)

    shuffled_signs = signs.copy()

    shuffled_signs[nonzero_positions] = rng.permutation(
        signs[nonzero_positions]
    )

    return magnitudes * shuffled_signs


def shuffle_magnitudes_only(valid_deltas, rng):
    """
    Experimento B.

    Preserva:
    - sinal em cada posição;
    - sequência original de sinais;
    - posições dos incrementos nulos;
    - distribuição empírica das magnitudes.

    Embaralha somente as magnitudes entre incrementos não nulos.
    """

    magnitudes = np.abs(valid_deltas)

    signs = np.sign(valid_deltas).astype(np.int8)

    nonzero_positions = np.flatnonzero(signs != 0)

    shuffled_magnitudes = magnitudes.copy()

    shuffled_magnitudes[nonzero_positions] = rng.permutation(
        magnitudes[nonzero_positions]
    )

    return signs * shuffled_magnitudes


# ============================================================
# MÉTRICAS DE TRAJETÓRIA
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

    # Alternâncias ignorando movimentos nulos.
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

    max_positive_run = calculate_max_run(signs, 1)
    max_negative_run = calculate_max_run(signs, -1)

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


# ============================================================
# RESUMOS
# ============================================================

def summarize_arrays(arrays):

    rows = []

    for metric, batches in arrays.items():

        values = np.concatenate(batches)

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

    positive = matched["positive_moves"].to_numpy()
    negative = matched["negative_moves"].to_numpy()
    zero = matched["zero_moves"].to_numpy()

    nonzero = positive + negative
    opportunities = np.maximum(nonzero - 1, 0)

    matched["positive_move_rate"] = positive / increments
    matched["negative_move_rate"] = negative / increments
    matched["zero_move_rate"] = zero / increments

    matched["path_length_per_increment"] = (
        matched["path_length"].to_numpy(dtype=float)
        / increments
    )

    matched["alternation_rate"] = np.divide(
        matched["alternations"].to_numpy(dtype=float),
        opportunities,
        out=np.full(len(matched), np.nan),
        where=opportunities > 0,
    )

    matched["max_positive_run_ratio"] = (
        matched["max_positive_run"].to_numpy(dtype=float)
        / increments
    )

    matched["max_negative_run_ratio"] = (
        matched["max_negative_run"].to_numpy(dtype=float)
        / increments
    )

    rows = []

    for scale in SCALES:

        group = matched[matched["scale"] == scale]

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


# ============================================================
# PROCESSAMENTO DAS JANELAS
# ============================================================

def calculate_replicate(
    synthetic_valid_deltas,
    valid_increments,
    total_intervals,
    starts,
    window_size,
):

    # Reconstrói os incrementos na posição temporal original.
    synthetic_deltas = np.zeros(
        total_intervals,
        dtype=float,
    )

    synthetic_deltas[valid_increments] = synthetic_valid_deltas

    arrays = {
        metric: []
        for metric in METRICS
    }

    increment_count = window_size - 1

    for batch_start in range(0, len(starts), BATCH_SIZE):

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
# VALIDAÇÃO DA RANDOMIZAÇÃO
# ============================================================

def validate_randomization(original, randomized, experiment):

    if len(original) != len(randomized):
        raise ValueError(
            f"{experiment}: tamanho alterado."
        )

    if experiment == "A_sign_shuffle":

        if not np.array_equal(
            np.abs(original),
            np.abs(randomized),
        ):
            raise ValueError(
                "Experimento A alterou magnitudes."
            )

        if not np.array_equal(
            np.sort(np.sign(original)),
            np.sort(np.sign(randomized)),
        ):
            raise ValueError(
                "Experimento A alterou contagem de sinais."
            )

    elif experiment == "B_magnitude_shuffle":

        if not np.array_equal(
            np.sign(original),
            np.sign(randomized),
        ):
            raise ValueError(
                "Experimento B alterou a sequência de sinais."
            )

        if not np.array_equal(
            np.sort(np.abs(original)),
            np.sort(np.abs(randomized)),
        ):
            raise ValueError(
                "Experimento B alterou distribuição de magnitudes."
            )

    else:
        raise ValueError(
            f"Experimento desconhecido: {experiment}"
        )


# ============================================================
# EXECUÇÃO PRINCIPAL
# ============================================================

def main():

    print("=" * 70)
    print("RANDOMIZAÇÃO SEPARADA: SINAIS E MAGNITUDES")
    print("=" * 70)

    m1 = pd.read_parquet(M1_FILE)
    features = pd.read_parquet(FEATURE_FILE)

    close = m1["close"].to_numpy(dtype=float)
    datetimes = pd.to_datetime(m1["datetime"])

    if not datetimes.is_monotonic_increasing:
        raise ValueError("Datas M1 fora de ordem.")

    original_deltas = np.diff(close)

    valid_increments = (
        datetimes.diff()
        .iloc[1:]
        .eq(pd.Timedelta(minutes=1))
        .to_numpy()
    )

    valid_deltas = original_deltas[valid_increments]

    print(f"\nRegistros M1: {len(close):,}")
    print(f"Incrementos válidos: {len(valid_deltas):,}")
    print(f"Incrementos nulos: {(valid_deltas == 0).sum():,}")

    # Inícios presentes nas cinco escalas.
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

    # Carregar os índices das cinco escalas.
    scale_starts = {}

    for scale, window_size in SCALES.items():

        index_file = INDEX_DIR / f"{scale.lower()}.parquet"

        index = pd.read_parquet(index_file)

        selected = index[
            index["start_index"].isin(common_starts)
        ]

        starts = selected["start_index"].to_numpy(dtype=int)

        if len(starts) != len(common_starts):
            raise ValueError(
                f"Quantidade incorreta de janelas em {scale}."
            )

        if len(np.unique(starts)) != len(starts):
            raise ValueError(
                f"Inícios duplicados em {scale}."
            )

        if not np.all(
            selected["end_index"].to_numpy(dtype=int)
            - starts == window_size - 1
        ):
            raise ValueError(
                f"Dimensão incorreta das janelas em {scale}."
            )

        scale_starts[scale] = starts

        print(f"{scale}: {len(starts):,} janelas")

    rng = np.random.default_rng(RANDOM_SEED)

    replicate_rows = []

    # --------------------------------------------------------
    # EXPERIMENTOS A E B
    # --------------------------------------------------------

    for experiment in EXPERIMENTS:

        print("\n" + "=" * 70)
        print(experiment)
        print("=" * 70)

        for replicate in range(1, N_REPLICATES + 1):

            print(
                f"\nSimulação {replicate}/{N_REPLICATES}"
            )

            if experiment == "A_sign_shuffle":

                randomized = shuffle_signs_only(
                    valid_deltas,
                    rng,
                )

            else:

                randomized = shuffle_magnitudes_only(
                    valid_deltas,
                    rng,
                )

            # Confere se a randomização preservou
            # exatamente as propriedades exigidas.
            if replicate == 1:
                validate_randomization(
                    valid_deltas,
                    randomized,
                    experiment,
                )

            for scale, window_size in SCALES.items():

                print(f"  {scale}...", end=" ", flush=True)

                summary = calculate_replicate(
                    randomized,
                    valid_increments,
                    len(original_deltas),
                    scale_starts[scale],
                    window_size,
                )

                for row in summary:

                    replicate_rows.append({
                        "experiment": experiment,
                        "replicate": replicate,
                        "scale": scale,
                        **row,
                    })

                print("concluído")

    # --------------------------------------------------------
    # COMPARAÇÃO
    # --------------------------------------------------------

    replicates = pd.DataFrame(replicate_rows)

    comparison_rows = []

    for _, original_row in original.iterrows():

        scale = original_row["scale"]
        metric = original_row["metric"]

        for experiment in EXPERIMENTS:

            simulated = replicates[
                (replicates["experiment"] == experiment)
                & (replicates["scale"] == scale)
                & (replicates["metric"] == metric)
            ]

            for statistic in ["mean", "median"]:

                values = simulated[statistic].to_numpy(dtype=float)

                observed = original_row[statistic]

                comparison_rows.append({
                    "experiment": experiment,
                    "scale": scale,
                    "metric": metric,
                    "statistic": statistic,
                    "original": observed,
                    "shuffle_mean": np.nanmean(values),
                    "shuffle_std": np.nanstd(values, ddof=1),
                    "shuffle_q05": np.nanquantile(values, 0.05),
                    "shuffle_q95": np.nanquantile(values, 0.95),
                    "shuffle_percentile": (
                        np.mean(values <= observed) * 100
                    ),
                    "n_simulations": len(values),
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

    print("\n" + "=" * 70)
    print("RESULTADO")
    print("=" * 70)

    print(f"Experimentos: {len(EXPERIMENTS)}")
    print(f"Simulações por experimento: {N_REPLICATES}")
    print(f"Total de simulações: {len(EXPERIMENTS) * N_REPLICATES}")
    print(f"Escalas: {len(SCALES)}")
    print(f"Métricas: {len(METRICS)}")

    print("\nArquivos gerados:")
    print(OUTPUT_REPLICATES)
    print(OUTPUT_COMPARISON)

    print("\nEXPERIMENTOS CONCLUÍDOS.")


if __name__ == "__main__":
    main()
