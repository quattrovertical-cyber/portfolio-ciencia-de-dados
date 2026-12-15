
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

M1_FILE = ROOT_DIR / "artifacts" / "processed" / "m1.parquet"
INDEX_DIR = ROOT_DIR / "artifacts" / "processed" / "window_index"
OUTPUT_DIR = ROOT_DIR / "artifacts" / "features" / "dynamics"

SCALES = {
    "m5": 5,
    "m15": 15,
    "m30": 30,
    "m60": 60,
    "m120": 120,
}

BATCH_SIZE = 5000


def calculate_dynamics(close_values):

    # Deslocamentos entre fechamentos consecutivos.
    deltas = np.diff(close_values, axis=1)

    # Segundas diferenças: variação dos deslocamentos.
    acceleration = np.diff(deltas, axis=1)

    # Intensidade dos deslocamentos.
    abs_deltas = np.abs(deltas)

    # Estatísticas das segundas diferenças.
    mean_abs_acceleration = np.mean(
        np.abs(acceleration),
        axis=1,
    )

    std_acceleration = np.std(
        acceleration,
        axis=1,
        ddof=1,
    )

    max_acceleration = np.max(
        acceleration,
        axis=1,
    )

    min_acceleration = np.min(
        acceleration,
        axis=1,
    )

    # Comparação da intensidade entre as duas metades.
    mid = deltas.shape[1] // 2

    first_half_intensity = np.mean(
        abs_deltas[:, :mid],
        axis=1,
    )

    second_half_intensity = np.mean(
        abs_deltas[:, mid:],
        axis=1,
    )

    intensity_change = (
        second_half_intensity - first_half_intensity
    )

    # Variabilidade da intensidade dos deslocamentos.
    std_abs_delta = np.std(
        abs_deltas,
        axis=1,
        ddof=1,
    )

    return {
        "mean_abs_acceleration": mean_abs_acceleration,
        "std_acceleration": std_acceleration,
        "max_acceleration": max_acceleration,
        "min_acceleration": min_acceleration,
        "intensity_change": intensity_change,
        "std_abs_delta": std_abs_delta,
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

        features = calculate_dynamics(close_values)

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

    print("CÁLCULO DAS CARACTERÍSTICAS DE DINÂMICA")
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
