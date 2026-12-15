
from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = ROOT_DIR / "artifacts" / "processed" / "m1.parquet"
OUTPUT_DIR = ROOT_DIR / "artifacts" / "processed" / "windows"

SCALES = {
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "M60": 60,
    "M120": 120,
}


def load_data():
    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {INPUT_FILE}"
        )

    df = pd.read_parquet(INPUT_FILE)

    df["datetime"] = pd.to_datetime(df["datetime"])

    df = df.sort_values("datetime").reset_index(drop=True)

    return df


def build_windows(df, scale_name, window_size):

    windows = []

    # Identifica sequências de minutos consecutivos.
    time_diff = df["datetime"].diff()

    segment_id = (time_diff != pd.Timedelta(minutes=1)).cumsum()

    df = df.copy()
    df["segment_id"] = segment_id

    for segment, group in df.groupby("segment_id"):

        group = group.reset_index(drop=True)

        if len(group) < window_size:
            continue

        for start in range(len(group) - window_size + 1):

            window = group.iloc[
                start:start + window_size
            ]

            windows.append({
                "scale": scale_name,
                "window_start": window["datetime"].iloc[0],
                "window_end": window["datetime"].iloc[-1],
                "observations": window_size,
                "open": window["open"].iloc[0],
                "high": window["high"].max(),
                "low": window["low"].min(),
                "close": window["close"].iloc[-1],
                "tick_volume": window["tick_volume"].sum(),
                "real_volume": window["real_volume"].sum(),
                "spread_mean": window["spread"].mean(),
            })

    return pd.DataFrame(windows)


def main():

    print("Carregando dados M1...")

    df = load_data()

    print(f"Registros M1: {len(df):,}")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for scale_name, window_size in SCALES.items():

        print(f"\nConstruindo {scale_name}...")

        result = build_windows(
            df,
            scale_name,
            window_size
        )

        output_file = (
            OUTPUT_DIR / f"{scale_name.lower()}.parquet"
        )

        result.to_parquet(
            output_file,
            engine="pyarrow",
            index=False
        )

        print(f"Janelas válidas: {len(result):,}")
        print(f"Arquivo: {output_file}")

    print("\nConstrução multiescala concluída.")


if __name__ == "__main__":
    main()
