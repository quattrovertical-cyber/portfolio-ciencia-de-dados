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

SOURCE_REPLICATES = OUTPUT_DIR / "block_shuffle_replicates.csv"
OUTPUT_COVERAGE = OUTPUT_DIR / "block_boundary_contamination_coverage.csv"
OUTPUT_METRICS = OUTPUT_DIR / "block_boundary_contamination_metrics.csv"

SCALES = {"M5": 5, "M15": 15, "M30": 30, "M60": 60, "M120": 120}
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
# MÉTRICAS (MESMAS DEFINIÇÕES DO MODELO C)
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

    positive = (signs > 0).sum(axis=1)
    negative = (signs < 0).sum(axis=1)
    zero = (signs == 0).sum(axis=1)
    nonzero = positive + negative

    path = np.abs(deltas).sum(axis=1)
    net = deltas.sum(axis=1)

    efficiency = np.divide(
        np.abs(net), path,
        out=np.zeros(len(deltas), dtype=float),
        where=path > 0,
    )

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
    opportunities = np.maximum(nonzero - 1, 0)

    alternation_rate = np.divide(
        alternations, opportunities,
        out=np.full(len(deltas), np.nan, dtype=float),
        where=opportunities > 0,
    )

    return {
        "positive_move_rate": positive / increments,
        "negative_move_rate": negative / increments,
        "zero_move_rate": zero / increments,
        "path_length_per_increment": path / increments,
        "directional_efficiency": efficiency,
        "alternation_rate": alternation_rate,
        "max_positive_run_ratio": calculate_max_run(signs, 1) / increments,
        "max_negative_run_ratio": calculate_max_run(signs, -1) / increments,
    }


# ============================================================
# DADOS E ÍNDICES
# ============================================================

def get_contiguous_segments(valid_mask: np.ndarray) -> list[np.ndarray]:
    valid_positions = np.flatnonzero(valid_mask)
    if len(valid_positions) == 0:
        raise ValueError("Nenhum incremento M1 temporalmente válido.")
    split_points = np.where(np.diff(valid_positions) > 1)[0] + 1
    return [
        segment for segment in np.split(valid_positions, split_points)
        if len(segment)
    ]


def load_scale_starts(common_starts: np.ndarray, valid_mask: np.ndarray):
    result = {}

    for scale, window_size in SCALES.items():
        index = pd.read_parquet(INDEX_DIR / f"{scale.lower()}.parquet")
        selected = index[index["start_index"].isin(common_starts)]
        starts = np.sort(selected["start_index"].to_numpy(dtype=int))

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
                    f"Janela {scale} atravessa gap ou incremento inválido."
                )

        result[scale] = starts

    reference = result["M5"]
    for scale, starts in result.items():
        if not np.array_equal(reference, starts):
            raise ValueError(
                f"Os start_index comuns não estão alinhados em {scale}."
            )

    return result


# ============================================================
# RECONSTRUÇÃO EXATA DAS FRONTEIRAS
# ============================================================

def permute_and_mark_boundaries(
    original_deltas: np.ndarray,
    segments: list[np.ndarray],
    block_size: int,
    rng: np.random.Generator,
):
    synthetic = np.zeros(len(original_deltas), dtype=float)
    artificial_boundary_positions = []
    total_blocks = 0
    artificial_joins = 0
    short_final_blocks = 0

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

        if len(order) > 1:
            artificial = np.diff(order) != 1
            artificial_joins += int(artificial.sum())

            offset = 0
            for block_index, is_artificial in zip(order[:-1], artificial):
                offset += len(blocks[block_index])
                if is_artificial:
                    artificial_boundary_positions.append(
                        int(segment_positions[offset])
                    )

        total_blocks += len(blocks)
        short_final_blocks += sum(len(block) < block_size for block in blocks)

        shuffled = np.concatenate([blocks[index] for index in order])
        if len(shuffled) != len(segment_positions):
            raise AssertionError("A permutação alterou o tamanho do segmento.")
        synthetic[segment_positions] = shuffled

    original_valid = original_deltas[np.concatenate(segments)]
    synthetic_valid = synthetic[np.concatenate(segments)]
    if not np.array_equal(
        np.sort(original_valid.view(np.uint64)),
        np.sort(synthetic_valid.view(np.uint64)),
    ):
        raise AssertionError("A permutação não preservou os incrementos.")

    metadata = {
        "segment_count": len(segments),
        "block_count": total_blocks,
        "artificial_joins": artificial_joins,
        "short_final_blocks": short_final_blocks,
    }

    return synthetic, np.sort(np.asarray(artificial_boundary_positions, dtype=int)), metadata


def count_boundaries_per_window(
    starts: np.ndarray,
    increment_count: int,
    boundary_positions: np.ndarray,
) -> np.ndarray:
    # A janela usa deltas [start, ..., start + increment_count - 1].
    # Uma fronteira b é cruzada quando start < b <= último_delta.
    last_delta = starts + increment_count - 1
    right = np.searchsorted(boundary_positions, last_delta, side="right")
    left = np.searchsorted(boundary_positions, starts, side="right")
    return right - left


# ============================================================
# RESUMOS PAREADOS: MESMAS JANELAS, ORIGINAL VS. SINTÉTICO
# ============================================================

def summarize_group(
    starts: np.ndarray,
    contamination_counts: np.ndarray,
    group_mask: np.ndarray,
    window_size: int,
    original_deltas: np.ndarray,
    synthetic_deltas: np.ndarray,
    block_size: int,
    replicate: int,
    scale: str,
    group_name: str,
):
    selected_starts = starts[group_mask]
    increment_count = window_size - 1

    chunks = {
        metric: {"original": [], "synthetic": [], "difference": []}
        for metric in METRICS
    }

    for offset in range(0, len(selected_starts), BATCH_SIZE):
        batch = selected_starts[offset:offset + BATCH_SIZE]
        positions = batch[:, None] + np.arange(increment_count)

        original_values = calculate_metrics(original_deltas[positions])
        synthetic_values = calculate_metrics(synthetic_deltas[positions])

        for metric in METRICS:
            observed = original_values[metric]
            simulated = synthetic_values[metric]
            chunks[metric]["original"].append(observed)
            chunks[metric]["synthetic"].append(simulated)
            chunks[metric]["difference"].append(simulated - observed)

    rows = []
    for metric in METRICS:
        values = {}
        for kind, parts in chunks[metric].items():
            values[kind] = (
                np.concatenate(parts)
                if parts else np.array([], dtype=float)
            )

        def safe_mean(array):
            return float(np.nanmean(array)) if np.isfinite(array).any() else np.nan

        def safe_median(array):
            return float(np.nanmedian(array)) if np.isfinite(array).any() else np.nan

        rows.append({
            "block_size": block_size,
            "replicate": replicate,
            "scale": scale,
            "group": group_name,
            "metric": metric,
            "window_count": int(len(selected_starts)),
            "original_mean": safe_mean(values["original"]),
            "synthetic_mean": safe_mean(values["synthetic"]),
            "mean_difference": safe_mean(values["difference"]),
            "original_median": safe_median(values["original"]),
            "synthetic_median": safe_median(values["synthetic"]),
            "median_difference": safe_median(values["difference"]),
            "original_valid_count": int(np.isfinite(values["original"]).sum()),
            "synthetic_valid_count": int(np.isfinite(values["synthetic"]).sum()),
        })

    return rows


# ============================================================
# EXECUÇÃO
# ============================================================

def main():
    print("=" * 72)
    print("AUDITORIA DE CONTAMINAÇÃO POR FRONTEIRAS ARTIFICIAIS")
    print("=" * 72)

    m1 = pd.read_parquet(M1_FILE)
    features = pd.read_parquet(FEATURE_FILE)
    source = pd.read_csv(SOURCE_REPLICATES)

    close = m1["close"].to_numpy(dtype=float)
    datetimes = pd.to_datetime(m1["datetime"])
    original_deltas = np.diff(close)

    valid_mask = (
        datetimes.diff().iloc[1:]
        .eq(pd.Timedelta(minutes=1))
        .to_numpy()
    )
    segments = get_contiguous_segments(valid_mask)

    common_counts = features.groupby("start_index")["scale"].nunique()
    common_starts = np.sort(
        common_counts[common_counts == len(SCALES)].index.to_numpy(dtype=int)
    )
    scale_starts = load_scale_starts(common_starts, valid_mask)

    source_meta = (
        source.groupby(["block_size", "replicate"])[
            ["segment_count", "block_count", "artificial_joins", "short_final_blocks"]
        ]
        .nunique()
    )
    if (source_meta > 1).any().any():
        raise ValueError("Metadados inconsistentes no CSV original do modelo C.")

    source_meta = source.drop_duplicates(
        ["block_size", "replicate"]
    ).set_index(["block_size", "replicate"])

    rng = np.random.default_rng(RANDOM_SEED)
    coverage_rows = []
    metric_rows = []

    for block_size in BLOCK_SIZES:
        print(f"\nTamanho do bloco: {block_size}")

        for replicate in range(1, N_REPLICATES + 1):
            synthetic, boundary_positions, metadata = permute_and_mark_boundaries(
                original_deltas, segments, block_size, rng
            )

            expected = source_meta.loc[(block_size, replicate)]
            for key, value in metadata.items():
                if int(expected[key]) != int(value):
                    raise AssertionError(
                        f"Reconstrução divergente: bloco={block_size}, "
                        f"réplica={replicate}, campo={key}, "
                        f"esperado={expected[key]}, obtido={value}."
                    )

            clean_all_scales = np.ones(len(common_starts), dtype=bool)

            for scale, window_size in SCALES.items():
                starts = scale_starts[scale]
                increment_count = window_size - 1
                boundary_counts = count_boundaries_per_window(
                    starts, increment_count, boundary_positions
                )
                clean = boundary_counts == 0
                contaminated = ~clean
                clean_all_scales &= clean

                window_count = len(starts)
                clean_count = int(clean.sum())
                contaminated_count = int(contaminated.sum())

                coverage_rows.append({
                    "block_size": block_size,
                    "replicate": replicate,
                    "scale": scale,
                    "window_count": window_count,
                    "boundary_count": int(len(boundary_positions)),
                    "clean_windows": clean_count,
                    "contaminated_windows": contaminated_count,
                    "clean_fraction": clean_count / window_count,
                    "contaminated_fraction": contaminated_count / window_count,
                    "zero_boundary_windows": int((boundary_counts == 0).sum()),
                    "one_boundary_windows": int((boundary_counts == 1).sum()),
                    "two_or_more_boundary_windows": int((boundary_counts >= 2).sum()),
                    "mean_boundaries_per_window": float(boundary_counts.mean()),
                    "max_boundaries_per_window": int(boundary_counts.max()),
                })

                metric_rows.extend(summarize_group(
                    starts, boundary_counts, clean, window_size,
                    original_deltas, synthetic, block_size, replicate,
                    scale, "clean",
                ))
                metric_rows.extend(summarize_group(
                    starts, boundary_counts, contaminated, window_size,
                    original_deltas, synthetic, block_size, replicate,
                    scale, "contaminated",
                ))

            all_clean_count = int(clean_all_scales.sum())
            coverage_rows.append({
                "block_size": block_size,
                "replicate": replicate,
                "scale": "ALL_SCALES",
                "window_count": len(common_starts),
                "boundary_count": int(len(boundary_positions)),
                "clean_windows": all_clean_count,
                "contaminated_windows": int(len(common_starts) - all_clean_count),
                "clean_fraction": all_clean_count / len(common_starts),
                "contaminated_fraction": 1 - all_clean_count / len(common_starts),
                "zero_boundary_windows": all_clean_count,
                "one_boundary_windows": np.nan,
                "two_or_more_boundary_windows": np.nan,
                "mean_boundaries_per_window": np.nan,
                "max_boundaries_per_window": np.nan,
            })

            if replicate % 10 == 0 or replicate == N_REPLICATES:
                print(f"  Réplica {replicate}/{N_REPLICATES}")

    coverage = pd.DataFrame(coverage_rows)
    metrics = pd.DataFrame(metric_rows)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    coverage.to_csv(OUTPUT_COVERAGE, index=False, float_format="%.12f")
    metrics.to_csv(OUTPUT_METRICS, index=False, float_format="%.12f")

    print("\n" + "=" * 72)
    print("AUDITORIA CONCLUÍDA")
    print("=" * 72)
    print(f"Janelas comuns: {len(common_starts):,}")
    print(f"Segmentos contínuos: {len(segments)}")
    print(f"Réplicas reconstruídas e verificadas: {len(BLOCK_SIZES) * N_REPLICATES:,}")
    print(f"Linhas de cobertura: {len(coverage):,}")
    print(f"Linhas de métricas pareadas: {len(metrics):,}")
    print(f"Arquivo: {OUTPUT_COVERAGE}")
    print(f"Arquivo: {OUTPUT_METRICS}")


if __name__ == "__main__":
    main()
