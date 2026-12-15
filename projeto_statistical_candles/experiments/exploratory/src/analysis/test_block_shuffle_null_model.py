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

OUTPUT_REPLICATES = OUTPUT_DIR / "block_shuffle_replicates.csv"
OUTPUT_COMPARISON = OUTPUT_DIR / "block_shuffle_comparison.csv"

SCALES = {
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "M60": 60,
    "M120": 120,
}

BLOCK_SIZES = [5, 15, 30, 60, 120]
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
RANDOM_SEED = 20261215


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

    # Alternâncias entre movimentos não nulos sucessivos; zeros são ignorados.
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


def summarize_windows(
    starts: np.ndarray,
    window_size: int,
    synthetic_deltas: np.ndarray,
) -> list[dict]:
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


def calculate_original_summary(
    features: pd.DataFrame,
    common_starts: np.ndarray,
) -> pd.DataFrame:
    matched = features[
        features["start_index"].isin(common_starts)
    ].copy()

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
    matched["max_positive_run_ratio"] = (
        matched["max_positive_run"] / increments
    )
    matched["max_negative_run_ratio"] = (
        matched["max_negative_run"] / increments
    )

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


# ============================================================
# SEGMENTAÇÃO E PERMUTAÇÃO DE BLOCOS
# ============================================================

def get_contiguous_segments(valid_mask: np.ndarray) -> list[np.ndarray]:
    """Retorna índices de incrementos válidos, separados por gaps temporais."""
    valid_positions = np.flatnonzero(valid_mask)
    if len(valid_positions) == 0:
        raise ValueError("Nenhum incremento M1 temporalmente válido.")

    split_points = np.where(np.diff(valid_positions) > 1)[0] + 1
    return [
        segment
        for segment in np.split(valid_positions, split_points)
        if len(segment)
    ]


def permute_blocks(
    original_deltas: np.ndarray,
    segments: list[np.ndarray],
    block_size: int,
    rng: np.random.Generator,
) -> tuple[np.ndarray, dict]:
    """
    Permuta blocos dentro de cada segmento temporal contínuo.

    A ordem interna de cada bloco e o pareamento sinal-magnitude são mantidos.
    Nenhum bloco é formado através de um gap temporal.
    """
    synthetic = np.zeros(len(original_deltas), dtype=float)

    total_blocks = 0
    artificial_joins = 0
    short_blocks = 0

    for segment_positions in segments:
        segment_values = original_deltas[segment_positions]

        blocks = [
            segment_values[start:start + block_size]
            for start in range(0, len(segment_values), block_size)
        ]

        if len(blocks) > 1:
            order = rng.permutation(len(blocks))
        else:
            order = np.arange(len(blocks))

        # Uma junção é artificial quando os blocos adjacentes na sequência
        # simulada não eram adjacentes, na mesma ordem, na sequência original.
        if len(order) > 1:
            artificial_joins += int(np.count_nonzero(np.diff(order) != 1))

        total_blocks += len(blocks)
        short_blocks += sum(len(block) < block_size for block in blocks)

        shuffled_values = np.concatenate([blocks[index] for index in order])
        if len(shuffled_values) != len(segment_positions):
            raise AssertionError("A permutação alterou o tamanho de um segmento.")

        synthetic[segment_positions] = shuffled_values

    # Verifica preservação exata do conjunto de incrementos válidos.
    original_valid = original_deltas[np.concatenate(segments)]
    synthetic_valid = synthetic[np.concatenate(segments)]

    if not np.array_equal(np.sort(original_valid), np.sort(synthetic_valid)):
        raise AssertionError("A permutação alterou a distribuição dos incrementos.")

    # Como cada incremento é movido integralmente, sinal e magnitude permanecem
    # pareados. Esta verificação também confirma os valores assinados exatos.
    if not np.array_equal(
        np.sort(original_valid.view(np.uint64)),
        np.sort(synthetic_valid.view(np.uint64)),
    ):
        raise AssertionError("O pareamento sinal-magnitude não foi preservado.")

    metadata = {
        "segment_count": len(segments),
        "block_count": total_blocks,
        "artificial_joins": artificial_joins,
        "short_final_blocks": short_blocks,
    }
    return synthetic, metadata


# ============================================================
# AUDITORIA DAS JANELAS
# ============================================================

def load_and_validate_starts(
    common_starts: np.ndarray,
    valid_mask: np.ndarray,
) -> dict[str, np.ndarray]:
    scale_starts = {}

    for scale, window_size in SCALES.items():
        index = pd.read_parquet(INDEX_DIR / f"{scale.lower()}.parquet")
        selected = index[index["start_index"].isin(common_starts)]
        starts = selected["start_index"].to_numpy(dtype=int)

        if len(starts) != len(common_starts):
            raise ValueError(f"Quantidade incorreta de janelas em {scale}.")

        if len(np.unique(starts)) != len(starts):
            raise ValueError(f"Índices duplicados em {scale}.")

        increment_count = window_size - 1
        for offset in range(0, len(starts), BATCH_SIZE):
            batch = starts[offset:offset + BATCH_SIZE]
            positions = batch[:, None] + np.arange(increment_count)
            if not valid_mask[positions].all():
                raise ValueError(
                    f"Janela de {scale} atravessa gap temporal ou incremento inválido."
                )

        scale_starts[scale] = starts

    return scale_starts


# ============================================================
# EXECUÇÃO
# ============================================================

def main() -> None:
    print("=" * 72)
    print("MODELO NULO C: PERMUTAÇÃO DE BLOCOS DE INCREMENTOS PAREADOS")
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
    segments = get_contiguous_segments(valid_mask)

    valid_positions = np.flatnonzero(valid_mask)
    valid_deltas = original_deltas[valid_mask]

    print(f"Registros M1: {len(close):,}")
    print(f"Incrementos válidos: {len(valid_deltas):,}")
    print(f"Segmentos temporais contínuos: {len(segments):,}")
    print(f"Incrementos nulos: {np.count_nonzero(valid_deltas == 0):,}")

    common_counts = features.groupby("start_index")["scale"].nunique()
    common_starts = common_counts[
        common_counts == len(SCALES)
    ].index.to_numpy(dtype=int)

    print(f"Inícios comuns às cinco escalas: {len(common_starts):,}")

    original = calculate_original_summary(features, common_starts)
    scale_starts = load_and_validate_starts(common_starts, valid_mask)

    rng = np.random.default_rng(RANDOM_SEED)
    replicate_rows = []

    total_experiments = len(BLOCK_SIZES) * N_REPLICATES
    experiment_number = 0

    for block_size in BLOCK_SIZES:
        print(f"\n{'=' * 60}")
        print(f"TAMANHO DO BLOCO: {block_size} INCREMENTOS")
        print(f"{'=' * 60}")

        for replicate in range(1, N_REPLICATES + 1):
            experiment_number += 1

            synthetic_deltas, metadata = permute_blocks(
                original_deltas=original_deltas,
                segments=segments,
                block_size=block_size,
                rng=rng,
            )

            for scale, window_size in SCALES.items():
                summary = summarize_windows(
                    scale_starts[scale],
                    window_size,
                    synthetic_deltas,
                )

                for row in summary:
                    replicate_rows.append({
                        "block_size": block_size,
                        "replicate": replicate,
                        "scale": scale,
                        **metadata,
                        **row,
                    })

            if replicate % 10 == 0 or replicate == N_REPLICATES:
                print(
                    f"  Réplica {replicate}/{N_REPLICATES} "
                    f"| experimento {experiment_number}/{total_experiments}"
                )

    replicates = pd.DataFrame(replicate_rows)
    comparison_rows = []

    for _, observed_row in original.iterrows():
        scale = observed_row["scale"]
        metric = observed_row["metric"]

        for block_size in BLOCK_SIZES:
            simulated = replicates[
                (replicates["block_size"] == block_size)
                & (replicates["scale"] == scale)
                & (replicates["metric"] == metric)
            ]

            for statistic in ("mean", "median"):
                values = simulated[statistic].to_numpy(dtype=float)
                finite = values[np.isfinite(values)]
                observed = float(observed_row[statistic])

                comparison_rows.append({
                    "block_size": block_size,
                    "scale": scale,
                    "metric": metric,
                    "statistic": statistic,
                    "original": observed,
                    "null_mean": float(np.mean(finite)),
                    "null_std": float(np.std(finite, ddof=1)),
                    "null_q05": float(np.quantile(finite, 0.05)),
                    "null_q95": float(np.quantile(finite, 0.95)),
                    "empirical_percentile": float(
                        np.mean(finite <= observed) * 100
                    ),
                    "replicates": int(len(finite)),
                })

    comparison = pd.DataFrame(comparison_rows)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    replicates.to_csv(
        OUTPUT_REPLICATES, index=False, float_format="%.12f"
    )
    comparison.to_csv(
        OUTPUT_COMPARISON, index=False, float_format="%.12f"
    )

    print("\n" + "=" * 72)
    print("EXPERIMENTO CONCLUÍDO")
    print("=" * 72)
    print(f"Tamanhos de bloco: {BLOCK_SIZES}")
    print(f"Réplicas por tamanho: {N_REPLICATES}")
    print(f"Total de réplicas: {len(BLOCK_SIZES) * N_REPLICATES:,}")
    print(f"Escalas: {len(SCALES)}")
    print(f"Métricas: {len(METRICS)}")
    print(f"Linhas de réplicas: {len(replicates):,}")
    print(f"Linhas de comparação: {len(comparison):,}")
    print(f"Arquivo: {OUTPUT_REPLICATES}")
    print(f"Arquivo: {OUTPUT_COMPARISON}")


if __name__ == "__main__":
    main()
