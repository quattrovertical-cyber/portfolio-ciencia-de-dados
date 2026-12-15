
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

M1_FILE = ROOT_DIR / "artifacts" / "processed" / "m1.parquet"
INDEX_DIR = ROOT_DIR / "artifacts" / "processed" / "window_index"
OUTPUT_DIR = ROOT_DIR / "artifacts" / "features" / "amplitude"

SCALES = {
    "m5": 5,
    "m15": 15,
    "m30": 30,
    "m60": 60,
    "m120": 120,
}

BATCH_SIZE = 5000


def calculate_amplitude(open_values, high_values, low_values, close_values):

    window_open = open_values[:, 0]
    window_close = close_values[:, -1]

    window_high = np.max(high_values, axis=1)
    window_low = np.min(low_values, axis=1)

    total_range = window_high - window_low

    positive_amplitude = window_high - window_open
    negative_amplitude = window_open - window_low

    body_signed = window_close - window_open
    body_absolute = np.abs(body_signed)

    upper_reference = np.maximum(window_open, window_close)
    lower_reference = np.minimum(window_open, window_close)

    upper_wick = window_high - upper_reference
    lower_wick = lower_reference - window_low

    close_position = np.divide(
        window_close - window_low,
        total_range,
        out=np.full_like(total_range, 0.5, dtype=float),
        where=total_range > 0,
    )

    body_range_ratio = np.divide(
        body_absolute,
        total_range,
        out=np.zeros_like(total_range, dtype=float),
        where=total_range > 0,
    )

    return {
        "amplitude_total": total_range,
        "amplitude_positive": positive_amplitude,
        "amplitude_negative": negative_amplitude,
        "body_signed": body_signed,
        "body_absolute": body_absolute,
        "close_position": close_position,
        "body_range_ratio": body_range_ratio,
        "upper_wick": upper_wick,
        "lower_wick": lower_wick,
    }


def process_scale(m1, scale, window_size):

    print(f"\nProcessando {scale.upper()}...")

    index_file = INDEX_DIR / f"{scale}.parquet"
    index = pd.read_parquet(index_file)

    m1_open = m1["open"].to_numpy(dtype=float)
    m1_high = m1["high"].to_numpy(dtype=float)
    m1_low = m1["low"].to_numpy(dtype=float)
    m1_close = m1["close"].to_numpy(dtype=float)

    results = []

    for batch_start in range(0, len(index), BATCH_SIZE):

        batch = index.iloc[
            batch_start:batch_start + BATCH_SIZE
        ]

        starts = batch["start_index"].to_numpy(dtype=int)

        positions = starts[:, None] + np.arange(window_size)

        open_values = m1_open[positions]
        high_values = m1_high[positions]
        low_values = m1_low[positions]
        close_values = m1_close[positions]

        features = calculate_amplitude(
            open_values,
            high_values,
            low_values,
            close_values,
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

        processed = min(batch_start + BATCH_SIZE, len(index))

        print(
            f"  Processadas: {processed:,}/{len(index):,}",
            end="\r",
        )

    result = pd.concat(results, ignore_index=True)

    OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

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

    print("CÁLCULO DAS CARACTERÍSTICAS DE AMPLITUDE")
    print("=" * 55)

    m1 = pd.read_parquet(M1_FILE)

    print(f"Registros M1 disponíveis: {len(m1):,}")

    for scale, window_size in SCALES.items():

        process_scale(
            m1=m1,
            scale=scale,
            window_size=window_size,
        )

    print("\n" + "=" * 55)
    print("PROCESSAMENTO CONCLUÍDO")
    print(f"Arquivos salvos em: {OUTPUT_DIR}")


if __name__ == "__main__":
    main()
