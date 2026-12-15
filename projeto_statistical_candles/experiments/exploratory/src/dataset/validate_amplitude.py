
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

FEATURE_DIR = ROOT_DIR / "data" / "features" / "amplitude"
INDEX_DIR = ROOT_DIR / "data" / "processed" / "window_index"

SCALES = ["m5", "m15", "m30", "m60", "m120"]

EXPECTED_COLUMNS = [
    "window_id",
    "scale",
    "window_start",
    "window_end",
    "observations",
    "amplitude_total",
    "amplitude_positive",
    "amplitude_negative",
    "body_signed",
    "body_absolute",
    "close_position",
    "body_range_ratio",
    "upper_wick",
    "lower_wick",
]

TOLERANCE = 1e-8


def validate_scale(scale):

    print(f"\n{'=' * 55}")
    print(f"AUDITORIA {scale.upper()}")
    print("=" * 55)

    features = pd.read_parquet(FEATURE_DIR / f"{scale}.parquet")
    index = pd.read_parquet(INDEX_DIR / f"{scale}.parquet")

    errors = []

    missing_columns = set(EXPECTED_COLUMNS) - set(features.columns)

    if missing_columns:
        errors.append(f"Colunas ausentes: {sorted(missing_columns)}")

    if len(features) != len(index):
        errors.append("Quantidade de registros divergente.")

    if features["window_id"].duplicated().any():
        errors.append("Identificadores duplicados.")

    if not features["window_id"].equals(index["window_id"]):
        errors.append("Identificadores ou ordem divergentes.")

    if not (features["scale"] == scale.upper()).all():
        errors.append("Identificação de escala incorreta.")

    if not (features["observations"] == index["observations"]).all():
        errors.append("Quantidade de observações divergente.")

    for col in ["window_start", "window_end"]:
        if not features[col].equals(index[col]):
            errors.append(f"Datas divergentes: {col}")

    numeric = features.select_dtypes(include="number")

    null_count = int(numeric.isna().sum().sum())
    infinite_count = int(
        np.isinf(numeric.to_numpy(dtype=float)).sum()
    )

    if null_count:
        errors.append(f"Valores ausentes: {null_count}")

    if infinite_count:
        errors.append(f"Valores infinitos: {infinite_count}")

    nonnegative_columns = [
        "amplitude_total",
        "amplitude_positive",
        "amplitude_negative",
        "body_absolute",
        "upper_wick",
        "lower_wick",
    ]

    for col in nonnegative_columns:
        invalid = (features[col] < -TOLERANCE).sum()

        if invalid:
            errors.append(
                f"{col}: {invalid:,} valores negativos."
            )

    for col in ["close_position", "body_range_ratio"]:
        invalid = (
            (features[col] < -TOLERANCE)
            | (features[col] > 1 + TOLERANCE)
        ).sum()

        if invalid:
            errors.append(
                f"{col}: {invalid:,} valores fora do intervalo [0, 1]."
            )

    # Relação 1: amplitude total = positiva + negativa
    residual_1 = (
        features["amplitude_total"]
        - features["amplitude_positive"]
        - features["amplitude_negative"]
    )

    # Relação 2: corpo absoluto = módulo do corpo assinado
    residual_2 = (
        features["body_absolute"]
        - features["body_signed"].abs()
    )

    # Relação 3: amplitude total = sombras + corpo absoluto
    residual_3 = (
        features["amplitude_total"]
        - features["upper_wick"]
        - features["body_absolute"]
        - features["lower_wick"]
    )

    # Relação 4: proporção do corpo
    expected_ratio = np.divide(
        features["body_absolute"],
        features["amplitude_total"],
        out=np.zeros(len(features)),
        where=features["amplitude_total"].to_numpy() > 0,
    )

    residual_4 = (
        features["body_range_ratio"].to_numpy()
        - expected_ratio
    )

    # Relação 5: posição do fechamento
    expected_position = np.divide(
        features["close_position"].to_numpy(),
        np.ones(len(features)),
    )

    invalid_geometry = (
        (residual_1.abs() > TOLERANCE).sum()
        + (residual_2.abs() > TOLERANCE).sum()
        + (residual_3.abs() > TOLERANCE).sum()
        + (np.abs(residual_4) > TOLERANCE).sum()
    )

    if invalid_geometry:
        errors.append(
            f"Inconsistências nas relações geométricas: "
            f"{invalid_geometry:,}"
        )

    print(f"Janelas: {len(features):,}")
    print(f"Colunas: {len(features.columns)}")
    print(f"Valores ausentes: {null_count:,}")
    print(f"Valores infinitos: {infinite_count:,}")

    print("\nMédias das características:")

    for col in [
        "amplitude_total",
        "amplitude_positive",
        "amplitude_negative",
        "body_absolute",
        "close_position",
        "body_range_ratio",
        "upper_wick",
        "lower_wick",
    ]:
        print(f"{col:<27} {features[col].mean():.8f}")

    print("\nRESULTADO:", "REPROVADO" if errors else "APROVADO")

    for error in errors:
        print("-", error)

    return not errors


def main():

    print("AUDITORIA DAS CARACTERÍSTICAS DE AMPLITUDE")

    results = {}

    for scale in SCALES:
        results[scale] = validate_scale(scale)

    print(f"\n{'=' * 55}")
    print("RESUMO")
    print("=" * 55)

    for scale, approved in results.items():
        print(
            f"{scale.upper():<8}"
            f"{'APROVADO' if approved else 'REPROVADO'}"
        )

    approved_count = sum(results.values())

    print(f"\nEscalas aprovadas: {approved_count}/{len(SCALES)}")

    if not all(results.values()):
        raise SystemExit("Auditoria encontrou problemas.")

    print("\nAuditoria concluída.")


if __name__ == "__main__":
    main()
