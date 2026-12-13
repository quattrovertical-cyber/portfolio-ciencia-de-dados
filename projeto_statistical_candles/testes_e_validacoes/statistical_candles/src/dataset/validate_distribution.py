
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

FEATURE_DIR = ROOT_DIR / "data" / "features" / "distribution"

INDEX_DIR = ROOT_DIR / "data" / "processed" / "window_index"

SCALES = {
    "m5": 5,
    "m15": 15,
    "m30": 30,
    "m60": 60,
    "m120": 120,
}

CLOSE_COLUMNS = [
    "close_mean", "close_median", "close_std",
    "close_min", "close_max",
    "close_q05", "close_q25", "close_q50",
    "close_q75", "close_q95",
    "close_skewness", "close_excess_kurtosis",
]

DELTA_COLUMNS = [
    "delta_mean", "delta_median", "delta_std",
    "delta_min", "delta_max",
    "delta_q05", "delta_q25", "delta_q50",
    "delta_q75", "delta_q95",
    "delta_skewness", "delta_excess_kurtosis",
]

EXPECTED_COLUMNS = [
    "window_id", "scale", "window_start", "window_end",
    "observations", "delta_observations",
    *CLOSE_COLUMNS,
    *DELTA_COLUMNS,
]


def validate_scale(scale, window_size):

    feature_file = FEATURE_DIR / f"{scale}.parquet"
    index_file = INDEX_DIR / f"{scale}.parquet"

    print(f"\n{'=' * 55}")
    print(f"AUDITORIA {scale.upper()}")
    print("=" * 55)

    features = pd.read_parquet(feature_file)
    index = pd.read_parquet(index_file)

    errors = []

    # Estrutura

    missing = set(EXPECTED_COLUMNS) - set(features.columns)

    if missing:
        errors.append(f"Colunas ausentes: {sorted(missing)}")

    if len(features) != len(index):
        errors.append("Quantidade de registros diferente do índice.")

    if features["window_id"].duplicated().any():
        errors.append("Identificadores duplicados.")

    if not features["window_id"].equals(index["window_id"]):
        errors.append("Identificadores ou ordem divergentes do índice.")

    # Metadados

    if not (features["scale"] == scale.upper()).all():
        errors.append("Escala incorreta.")

    if not (features["observations"] == window_size).all():
        errors.append("Quantidade de observações incorreta.")

    if not (
        features["delta_observations"] == window_size - 1
    ).all():
        errors.append("Quantidade de variações incorreta.")

    if not features["window_start"].equals(index["window_start"]):
        errors.append("Horários iniciais divergentes.")

    if not features["window_end"].equals(index["window_end"]):
        errors.append("Horários finais divergentes.")

    # Valores ausentes e infinitos

    numeric = features.select_dtypes(include="number")

    missing_count = int(numeric.isna().sum().sum())

    infinite_count = int(
        np.isinf(numeric.to_numpy(dtype=float)).sum()
    )

    if infinite_count:
        errors.append(f"Valores infinitos: {infinite_count}")

    # Desvios-padrão

    negative_std = (
        (features["close_std"] < 0).sum()
        + (features["delta_std"] < 0).sum()
    )

    if negative_std:
        errors.append("Desvio-padrão negativo.")

    # Coerência dos quantis

    for prefix in ["close", "delta"]:

        quantile_columns = [
            f"{prefix}_q05",
            f"{prefix}_q25",
            f"{prefix}_q50",
            f"{prefix}_q75",
            f"{prefix}_q95",
        ]

        values = features[quantile_columns].to_numpy()

        invalid = np.any(
            np.diff(values, axis=1) < -1e-10,
            axis=1
        )

        if invalid.any():
            errors.append(
                f"{invalid.sum():,} janelas com quantis "
                f"inconsistentes em {prefix}."
            )

    # Relação entre mínimo, quantis e máximo

    for prefix in ["close", "delta"]:

        invalid = (
            (features[f"{prefix}_min"] > features[f"{prefix}_q05"])
            | (features[f"{prefix}_q95"] > features[f"{prefix}_max"])
        )

        if invalid.any():
            errors.append(
                f"{invalid.sum():,} janelas com extremos "
                f"inconsistentes em {prefix}."
            )

    # Resumo

    print(f"Janelas: {len(features):,}")
    print(f"Colunas: {len(features.columns)}")
    print(f"Valores ausentes numéricos: {missing_count:,}")
    print(f"Valores infinitos: {infinite_count:,}")

    print("\nMédia das características:")

    for col in [
        "close_std",
        "close_skewness",
        "close_excess_kurtosis",
        "delta_mean",
        "delta_std",
        "delta_skewness",
        "delta_excess_kurtosis",
    ]:
        print(f"{col:<27} {features[col].mean():.8f}")

    print("\nRESULTADO:", "REPROVADO" if errors else "APROVADO")

    for error in errors:
        print("-", error)

    return not errors


def main():

    print("AUDITORIA DAS CARACTERÍSTICAS DE DISTRIBUIÇÃO")

    results = {}

    for scale, window_size in SCALES.items():

        results[scale] = validate_scale(
            scale,
            window_size
        )

    print(f"\n{'=' * 55}")
    print("RESUMO")
    print("=" * 55)

    for scale, approved in results.items():
        print(
            f"{scale.upper():<8}"
            f"{'APROVADO' if approved else 'REPROVADO'}"
        )

    print(
        f"\nEscalas aprovadas: "
        f"{sum(results.values())}/{len(results)}"
    )

    if not all(results.values()):
        raise SystemExit("Auditoria encontrou problemas.")

    print("\nAuditoria concluída.")


if __name__ == "__main__":
    main()