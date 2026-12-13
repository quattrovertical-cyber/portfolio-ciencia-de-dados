
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT_DIR
    / "data"
    / "analysis"
    / "multiscale_features.parquet"
)

SCALES = ["M5", "M15", "M30", "M60", "M120"]

EXPECTED_COUNTS = {
    "M5": 99_708,
    "M15": 98_978,
    "M30": 97_883,
    "M60": 95_693,
    "M120": 91_313,
}


def main():

    print("AUDITORIA DO DATASET MULTIESCALA")
    print("=" * 60)

    df = pd.read_parquet(INPUT_FILE)

    errors = []

    # 1. Estrutura geral
    print("\n1. ESTRUTURA")

    print(f"Registros: {len(df):,}")
    print(f"Colunas: {len(df.columns)}")

    if len(df.columns) != 58:
        errors.append("Quantidade de colunas diferente de 58.")

    if df["scale"].isna().any():
        errors.append("Existem escalas ausentes.")

    if set(df["scale"].unique()) != set(SCALES):
        errors.append("Conjunto de escalas incorreto.")

    # 2. Quantidade de janelas por escala
    print("\n2. REGISTROS POR ESCALA")

    for scale in SCALES:

        count = int((df["scale"] == scale).sum())

        print(f"{scale:<8}{count:>12,}")

        if count != EXPECTED_COUNTS[scale]:
            errors.append(
                f"Quantidade incorreta de registros em {scale}."
            )

    # 3. Identificadores
    print("\n3. IDENTIFICADORES")

    if df.duplicated(["scale", "window_id"]).any():
        errors.append("Existem window_id duplicados dentro de uma escala.")

    if df.duplicated(["scale", "start_index"]).any():
        errors.append("Existem start_index duplicados dentro de uma escala.")

    print("Identificadores verificados.")

    # 4. Integridade numérica
    print("\n4. VALORES AUSENTES E INFINITOS")

    numeric = df.select_dtypes(include="number")

    null_count = int(numeric.isna().sum().sum())

    infinite_count = int(
        np.isinf(numeric.to_numpy(dtype=float)).sum()
    )

    print(f"Valores ausentes: {null_count:,}")
    print(f"Valores infinitos: {infinite_count:,}")

    if null_count > 0:
        errors.append("Existem valores numéricos ausentes.")

    if infinite_count > 0:
        errors.append("Existem valores infinitos.")

    # 5. Alinhamento entre escalas
    print("\n5. ALINHAMENTO MULTIESCALA")

    starts_by_scale = {
        scale: set(
            df.loc[
                df["scale"] == scale,
                "start_index"
            ].to_numpy()
        )
        for scale in SCALES
    }

    common_starts = set.intersection(
        *starts_by_scale.values()
    )

    m120_starts = starts_by_scale["M120"]

    print(f"Inícios comuns: {len(common_starts):,}")
    print(f"Inícios M120:   {len(m120_starts):,}")

    if common_starts != m120_starts:
        errors.append(
            "Os inícios comuns não correspondem aos inícios M120."
        )

    # Cada início comum deve possuir exatamente cinco registros.
    common_rows = df[
        df["start_index"].isin(common_starts)
    ]

    scale_counts = (
        common_rows
        .groupby("start_index")["scale"]
        .nunique()
    )

    if not (scale_counts == 5).all():
        errors.append(
            "Existem inícios comuns sem as cinco escalas."
        )

    # A mesma origem deve representar o mesmo instante M1.
    date_counts = (
        common_rows
        .groupby("start_index")["window_start"]
        .nunique()
    )

    if not (date_counts == 1).all():
        errors.append(
            "Datas iniciais divergentes para o mesmo start_index."
        )

    # A mesma origem deve pertencer ao mesmo segmento contínuo.
    segment_counts = (
        common_rows
        .groupby("start_index")["segment_id"]
        .nunique()
    )

    if not (segment_counts == 1).all():
        errors.append(
            "Segmentos divergentes para o mesmo start_index."
        )

    print("Correspondência entre escalas verificada.")
    print("Datas iniciais verificadas.")
    print("Segmentos verificados.")

    # 6. Resultado
    print("\n" + "=" * 60)

    if errors:

        print("AUDITORIA REPROVADA")

        for error in errors:
            print(f" - {error}")

        raise ValueError(
            "O dataset integrado apresentou inconsistências."
        )

    print("AUDITORIA APROVADA")
    print("=" * 60)

    print("\nDataset pronto para a análise multiescala.")


if __name__ == "__main__":
    main()
