
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

M1_FILE = ROOT_DIR / "artifacts" / "processed" / "m1.parquet"

INDEX_DIR = ROOT_DIR / "artifacts" / "processed" / "window_index"

OUTPUT_DIR = ROOT_DIR / "artifacts" / "features" / "distribution"

SCALES = {
    "m5": 5,
    "m15": 15,
    "m30": 30,
    "m60": 60,
    "m120": 120,
}

BATCH_SIZE = 5000

QUANTILES = [0.05, 0.25, 0.50, 0.75, 0.95]


def calculate_statistics(values, prefix):
    """
    Calcula estatísticas de distribuição por linha.

    Cada linha representa uma janela.
    Cada coluna representa uma observação M1.
    """

    result = {}

    result[f"{prefix}_mean"] = np.mean(
        values, axis=1
    )

    result[f"{prefix}_median"] = np.median(
        values, axis=1
    )

    result[f"{prefix}_std"] = np.std(
        values, axis=1, ddof=1
    )

    result[f"{prefix}_min"] = np.min(
        values, axis=1
    )

    result[f"{prefix}_max"] = np.max(
        values, axis=1
    )

    for q in QUANTILES:

        quantile_name = int(q * 100)

        result[
            f"{prefix}_q{quantile_name:02d}"
        ] = np.quantile(
            values,
            q,
            axis=1
        )

    # Momentos centrais da distribuição.

    mean = np.mean(values, axis=1)

    centered = values - mean[:, None]

    m2 = np.mean(centered ** 2, axis=1)
    m3 = np.mean(centered ** 3, axis=1)
    m4 = np.mean(centered ** 4, axis=1)

    valid = m2 > 0

    skewness = np.full(len(values), np.nan)
    kurtosis = np.full(len(values), np.nan)

    skewness[valid] = (
        m3[valid] / m2[valid] ** 1.5
    )

    # Curtose excedente: curtose de Pearson - 3.

    kurtosis[valid] = (
        m4[valid] / m2[valid] ** 2
    ) - 3

    result[f"{prefix}_skewness"] = skewness

    result[f"{prefix}_excess_kurtosis"] = kurtosis

    return result


def process_scale(m1_close, index_df, scale_name, window_size):

    starts = index_df["start_index"].to_numpy(
        dtype=np.int64
    )

    ends = index_df["end_index"].to_numpy(
        dtype=np.int64
    )

    total_windows = len(index_df)

    results = []

    offsets = np.arange(window_size)

    print(f"Janelas para processar: {total_windows:,}")

    for batch_start in range(
        0,
        total_windows,
        BATCH_SIZE
    ):

        batch_end = min(
            batch_start + BATCH_SIZE,
            total_windows
        )

        batch_starts = starts[batch_start:batch_end]

        batch_ends = ends[batch_start:batch_end]

        # Recupera os preços M1 de cada janela.

        close_values = m1_close[
            batch_starts[:, None] + offsets
        ]

        # Calcula as variações entre fechamentos consecutivos.

        close_deltas = np.diff(
            close_values,
            axis=1
        )

        # Estatísticas da distribuição dos preços.

        close_stats = calculate_statistics(
            close_values,
            "close"
        )

        # Estatísticas da distribuição das variações.

        delta_stats = calculate_statistics(
            close_deltas,
            "delta"
        )

        batch_result = pd.DataFrame({

            "window_id": index_df["window_id"].iloc[
                batch_start:batch_end
            ].to_numpy(),

            "scale": scale_name.upper(),

            "window_start": index_df["window_start"].iloc[
                batch_start:batch_end
            ].to_numpy(),

            "window_end": index_df["window_end"].iloc[
                batch_start:batch_end
            ].to_numpy(),

            "observations": window_size,

            "delta_observations": window_size - 1,

            **close_stats,

            **delta_stats,

        })

        results.append(batch_result)

        print(
            f"Processadas: {batch_end:,}/{total_windows:,}"
        )

    return pd.concat(
        results,
        ignore_index=True
    )


def main():

    print("CARREGANDO DADOS M1")

    if not M1_FILE.exists():
        raise FileNotFoundError(M1_FILE)

    m1 = pd.read_parquet(M1_FILE)

    m1 = (
        m1.sort_values("datetime")
        .reset_index(drop=True)
    )

    m1_close = m1["close"].to_numpy(
        dtype=np.float64
    )

    print(f"Observações M1: {len(m1):,}")

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    for scale_name, window_size in SCALES.items():

        print("\n" + "=" * 60)
        print(f"PROCESSANDO {scale_name.upper()}")
        print("=" * 60)

        index_file = (
            INDEX_DIR / f"{scale_name}.parquet"
        )

        if not index_file.exists():
            raise FileNotFoundError(index_file)

        index_df = pd.read_parquet(index_file)

        if (
            index_df["end_index"].max()
            >= len(m1_close)
        ):
            raise ValueError(
                f"Índices inválidos em {scale_name}"
            )

        if not (
            index_df["end_index"]
            - index_df["start_index"]
            + 1
            == window_size
        ).all():
            raise ValueError(
                f"Tamanho de janela inválido em {scale_name}"
            )

        result = process_scale(
            m1_close,
            index_df,
            scale_name,
            window_size
        )

        output_file = (
            OUTPUT_DIR / f"{scale_name}.parquet"
        )

        result.to_parquet(
            output_file,
            engine="pyarrow",
            index=False
        )

        print(f"\nArquivo gerado: {output_file}")
        print(f"Registros: {len(result):,}")
        print(f"Colunas: {len(result.columns)}")

    print("\nEXTRAÇÃO DAS DISTRIBUIÇÕES CONCLUÍDA.")


if __name__ == "__main__":
    main()
