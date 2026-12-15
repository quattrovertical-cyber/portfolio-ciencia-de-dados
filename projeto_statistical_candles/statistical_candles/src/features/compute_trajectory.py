
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

M1_FILE = ROOT_DIR / "artifacts" / "processed" / "m1.parquet"
INDEX_DIR = ROOT_DIR / "artifacts" / "processed" / "window_index"
OUTPUT_DIR = ROOT_DIR / "artifacts" / "features" / "trajectory"

SCALES = {
    "m5": 5,
    "m15": 15,
    "m30": 30,
    "m60": 60,
    "m120": 120,
}

BATCH_SIZE = 5000


def calculate_max_run(signs, target):

    mask = signs == target

    padded = np.pad(
        mask,
        ((0, 0), (1, 1)),
        constant_values=False,
    )

    changes = np.diff(padded.astype(np.int8), axis=1)

    starts = np.where(changes == 1)
    ends = np.where(changes == -1)

    lengths = ends[1] - starts[1]

    result = np.zeros(signs.shape[0], dtype=np.int32)

    if len(starts[0]) > 0:
        np.maximum.at(
            result,
            starts[0],
            lengths,
        )

    return result


def calculate_trajectory(close_values):

    deltas = np.diff(close_values, axis=1)

    signs = np.sign(deltas)

    positive_mask = deltas > 0
    negative_mask = deltas < 0
    zero_mask = deltas == 0

    net_displacement = (
        close_values[:, -1] - close_values[:, 0]
    )

    path_length = np.sum(
        np.abs(deltas),
        axis=1,
    )

    directional_efficiency = np.divide(
        np.abs(net_displacement),
        path_length,
        out=np.zeros_like(path_length, dtype=float),
        where=path_length > 0,
    )

    positive_moves = np.sum(
        positive_mask,
        axis=1,
    )

    negative_moves = np.sum(
        negative_mask,
        axis=1,
    )

    zero_moves = np.sum(
        zero_mask,
        axis=1,
    )

    # Remove movimentos nulos antes de contar alternâncias.
    # Assim, um movimento neutro não cria uma nova alternância.
    nonzero_signs = np.where(
        signs != 0,
        signs,
        np.nan,
    )

    alternations = np.zeros(
        len(close_values),
        dtype=np.int32,
    )

    for i in range(len(close_values)):

        sequence = nonzero_signs[i]
        sequence = sequence[~np.isnan(sequence)]

        if len(sequence) > 1:
            alternations[i] = np.sum(
                sequence[1:] != sequence[:-1]
            )

    max_positive_move = np.max(
        np.where(positive_mask, deltas, 0),
        axis=1,
    )

    max_negative_move = np.min(
        np.where(negative_mask, deltas, 0),
        axis=1,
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
        "net_displacement": net_displacement,
        "path_length": path_length,
        "directional_efficiency": directional_efficiency,
        "positive_moves": positive_moves,
        "negative_moves": negative_moves,
        "zero_moves": zero_moves,
        "alternations": alternations,
        "max_positive_move": max_positive_move,
        "max_negative_move": max_negative_move,
        "max_positive_run": max_positive_run,
        "max_negative_run": max_negative_run,
    }


def process_scale(m1_close, scale, window_size):

    print(f"\nProcessando {scale.upper()}...")

    index_file = INDEX_DIR / f"{scale}.parquet"

    index = pd.read_parquet(index_file)

    results = []

    for batch_start in range(0, len(index), BATCH_SIZE):

        batch = index.iloc[
            batch_start:batch_start + BATCH_SIZE
        ]

        starts = batch["start_index"].to_numpy(dtype=int)

        positions = (
            starts[:, None]
            + np.arange(window_size)
        )

        close_values = m1_close[positions]

        features = calculate_trajectory(
            close_values
        )

        output = batch[
            [
                "window_id",
                "scale",
                "window_start",
                "window_end",
                "observations",
            ]
        ].copy()

        for name, values in features.items():
            output[name] = values

        results.append(output)

        processed = min(
            batch_start + BATCH_SIZE,
            len(index),
        )

        print(
            f"  Processadas: {processed:,}/{len(index):,}",
            end="\r",
        )

    result = pd.concat(
        results,
        ignore_index=True,
    )

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = OUTPUT_DIR / f"{scale}.parquet"

    result.to_parquet(
        output_file,
        index=False,
        compression="zstd",
    )

    print(f"\n  Arquivo salvo: {output_file}")
    print(f"  Registros: {len(result):,}")
    print(f"  Colunas: {len(result.columns)}")


def main():

    print("CÁLCULO DAS CARACTERÍSTICAS DE TRAJETÓRIA")
    print("=" * 55)

    m1 = pd.read_parquet(M1_FILE)

    m1_close = m1["close"].to_numpy(dtype=float)

    print(f"Registros M1 disponíveis: {len(m1_close):,}")

    for scale, window_size in SCALES.items():

        process_scale(
            m1_close=m1_close,
            scale=scale,
            window_size=window_size,
        )

    print("\n" + "=" * 55)
    print("PROCESSAMENTO CONCLUÍDO")
    print(f"Arquivos salvos em: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
