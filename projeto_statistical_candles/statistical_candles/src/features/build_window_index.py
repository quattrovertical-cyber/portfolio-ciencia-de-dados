
from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = ROOT_DIR / "artifacts" / "processed" / "m1.parquet"

OUTPUT_DIR = ROOT_DIR / "artifacts" / "processed" / "window_index"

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

    df = (
        df.sort_values("datetime")
        .reset_index(drop=True)
    )

    return df


def build_window_index(df, scale_name, window_size):

    windows = []

    time_diff = df["datetime"].diff()

    segment_id = (
        time_diff != pd.Timedelta(minutes=1)
    ).cumsum()

    df = df.copy()

    df["segment_id"] = segment_id

    for segment, group in df.groupby("segment_id"):

        group = group.sort_index()

        if len(group) < window_size:
            continue

        for start in range(
            len(group) - window_size + 1
        ):

            end = start + window_size - 1

            first_row = group.iloc[start]
            last_row = group.iloc[end]

            start_index = int(group.index[start])
            end_index = int(group.index[end])

            windows.append({

                "window_id": (
                    f"{scale_name}_{start_index:09d}"
                ),

                "scale": scale_name,

                "segment_id": int(segment),

                "window_start": first_row["datetime"],

                "window_end": last_row["datetime"],

                "start_index": start_index,

                "end_index": end_index,

                "observations": window_size,

            })

    return pd.DataFrame(windows)


def main():

    print("CARREGANDO DADOS M1")

    df = load_data()

    print(f"Registros M1: {len(df):,}")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for scale_name, window_size in SCALES.items():

        print(f"\nGERANDO ÍNDICE {scale_name}")

        result = build_window_index(
            df,
            scale_name,
            window_size
        )

        output_file = (
            OUTPUT_DIR /
            f"{scale_name.lower()}.parquet"
        )

        result.to_parquet(
            output_file,
            engine="pyarrow",
            index=False
        )

        print(
            f"Janelas indexadas: {len(result):,}"
        )

        print(f"Arquivo: {output_file}")

    print("\nÍNDICE MULTIESCALA CONCLUÍDO.")


if __name__ == "__main__":
    main()
