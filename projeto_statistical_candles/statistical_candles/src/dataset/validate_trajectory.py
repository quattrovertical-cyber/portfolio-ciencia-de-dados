
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

FEATURE_DIR = ROOT_DIR / "data" / "features" / "trajectory"
INDEX_DIR = ROOT_DIR / "data" / "processed" / "window_index"

SCALES = {
    "m5": 5,
    "m15": 15,
    "m30": 30,
    "m60": 60,
    "m120": 120,
}

TOLERANCE = 1e-8

EXPECTED_COLUMNS = [
    "window_id",
    "scale",
    "window_start",
    "window_end",
    "observations",
    "net_displacement",
    "path_length",
    "directional_efficiency",
    "positive_moves",
    "negative_moves",
    "zero_moves",
    "alternations",
    "max_positive_move",
    "max_negative_move",
    "max_positive_run",
    "max_negative_run",
]


def validate_scale(scale, window_size):

    print(f"\n{'=' * 55}")
    print(f"AUDITORIA {scale.upper()}")
    print("=" * 55)

    features = pd.read_parquet(
        FEATURE_DIR / f"{scale}.parquet"
    )

    index = pd.read_parquet(
        INDEX_DIR / f"{scale}.parquet"
    )

    errors = []

    missing_columns = (
        set(EXPECTED_COLUMNS) - set(features.columns)
    )

    if missing_columns:
        errors.append(
            f"Colunas ausentes: {sorted(missing_columns)}"
        )

    if len(features) != len(index):
        errors.append("Quantidade de registros divergente.")

    if features["window_id"].duplicated().any():
        errors.append("Identificadores duplicados.")

    if not features["window_id"].equals(index["window_id"]):
        errors.append("Identificadores ou ordem divergentes.")

    if not (features["scale"] == scale.upper()).all():
        errors.append("Identificação de escala incorreta.")

    if not (features["observations"] == window_size).all():
        errors.append("Quantidade de observações incorreta.")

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

    # 1. Contagem dos movimentos
    total_moves = (
        features["positive_moves"]
        + features["negative_moves"]
        + features["zero_moves"]
    )

    invalid_counts = (
        total_moves != window_size - 1
    ).sum()

    if invalid_counts:
        errors.append(
            f"{invalid_counts:,} janelas com contagem "
            "incorreta de movimentos."
        )

    # 2. Distância percorrida >= deslocamento líquido absoluto
    invalid_path = (
        features["path_length"] + TOLERANCE
        < features["net_displacement"].abs()
    ).sum()

    if invalid_path:
        errors.append(
            f"{invalid_path:,} janelas com distância "
            "menor que o deslocamento líquido."
        )

    # 3. Eficiência direcional entre 0 e 1
    invalid_efficiency = (
        (features["directional_efficiency"] < -TOLERANCE)
        | (features["directional_efficiency"] > 1 + TOLERANCE)
    ).sum()

    if invalid_efficiency:
        errors.append(
            f"{invalid_efficiency:,} eficiências fora de [0, 1]."
        )

    # 4. Coerência da eficiência direcional
    expected_efficiency = np.divide(
        features["net_displacement"].abs(),
        features["path_length"],
        out=np.zeros(len(features), dtype=float),
        where=features["path_length"].to_numpy() > 0,
    )

    efficiency_residual = (
        features["directional_efficiency"].to_numpy()
        - expected_efficiency
    )

    if (np.abs(efficiency_residual) > TOLERANCE).any():
        errors.append("Eficiência direcional inconsistente.")

    # 5. Movimentos máximos
    if (features["max_positive_move"] < -TOLERANCE).any():
        errors.append("Maior movimento positivo negativo.")

    if (features["max_negative_move"] > TOLERANCE).any():
        errors.append("Menor movimento negativo positivo.")

    if (
        features["max_positive_move"]
        > features["path_length"] + TOLERANCE
    ).any():
        errors.append("Movimento positivo maior que a trajetória.")

    if (
        features["max_negative_move"].abs()
        > features["path_length"] + TOLERANCE
    ).any():
        errors.append("Movimento negativo maior que a trajetória.")

    # 6. Limites das sequências
    if (
        features["max_positive_run"] > window_size - 1
    ).any():
        errors.append("Sequência positiva acima do limite.")

    if (
        features["max_negative_run"] > window_size - 1
    ).any():
        errors.append("Sequência negativa acima do limite.")

    if (
        features["max_positive_run"] > features["positive_moves"]
    ).any():
        errors.append("Sequência positiva inconsistente.")

    if (
        features["max_negative_run"] > features["negative_moves"]
    ).any():
        errors.append("Sequência negativa inconsistente.")

    # 7. Limites das alternâncias
    if (
        features["alternations"] > window_size - 2
    ).any():
        errors.append("Alternâncias acima do limite.")

    if (
        features["alternations"]
        > features["positive_moves"] + features["negative_moves"] - 1
    ).any():
        errors.append("Quantidade de alternâncias inconsistente.")

    print(f"Janelas: {len(features):,}")
    print(f"Colunas: {len(features.columns)}")
    print(f"Valores ausentes: {null_count:,}")
    print(f"Valores infinitos: {infinite_count:,}")

    print("\nMédias das características:")

    for col in [
        "net_displacement",
        "path_length",
        "directional_efficiency",
        "positive_moves",
        "negative_moves",
        "zero_moves",
        "alternations",
        "max_positive_move",
        "max_negative_move",
        "max_positive_run",
        "max_negative_run",
    ]:
        print(f"{col:<27} {features[col].mean():.8f}")

    print("\nRESULTADO:", "REPROVADO" if errors else "APROVADO")

    for error in errors:
        print("-", error)

    return not errors


def main():

    print("AUDITORIA DAS CARACTERÍSTICAS DE TRAJETÓRIA")

    results = {}

    for scale, window_size in SCALES.items():
        results[scale] = validate_scale(
            scale,
            window_size,
        )

    print(f"\n{'=' * 55}")
    print("RESUMO")
    print("=" * 55)

    for scale, approved in results.items():
        print(
            f"{scale.upper():<8}"
            f"{'APROVADO' if approved else 'REPROVADO'}"
        )

    approved_count = sum(results.values())

    print(
        f"\nEscalas aprovadas: "
        f"{approved_count}/{len(SCALES)}"
    )

    if not all(results.values()):
        raise SystemExit("Auditoria encontrou problemas.")

    print("\nAuditoria concluída.")


if __name__ == "__main__":
    main()
