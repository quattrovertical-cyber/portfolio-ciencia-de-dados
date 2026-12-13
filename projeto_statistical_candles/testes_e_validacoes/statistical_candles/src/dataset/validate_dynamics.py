
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

M1_FILE = ROOT_DIR / "data" / "processed" / "m1.parquet"
FEATURE_DIR = ROOT_DIR / "data" / "features" / "dynamics"
INDEX_DIR = ROOT_DIR / "data" / "processed" / "window_index"

SCALES = {
    "m5": 5,
    "m15": 15,
    "m30": 30,
    "m60": 60,
    "m120": 120,
}

BATCH_SIZE = 5000
TOLERANCE = 1e-8

METRIC_COLUMNS = [
    "mean_abs_acceleration",
    "std_acceleration",
    "max_acceleration",
    "min_acceleration",
    "intensity_change",
    "std_abs_delta",
]

EXPECTED_COLUMNS = [
    "window_id",
    "scale",
    "window_start",
    "window_end",
    "observations",
    *METRIC_COLUMNS,
]


def calculate_dynamics(close_values):

    deltas = np.diff(close_values, axis=1)

    acceleration = np.diff(deltas, axis=1)

    abs_deltas = np.abs(deltas)

    mid = deltas.shape[1] // 2

    first_half_intensity = np.mean(
        abs_deltas[:, :mid],
        axis=1,
    )

    second_half_intensity = np.mean(
        abs_deltas[:, mid:],
        axis=1,
    )

    return {
        "mean_abs_acceleration": np.mean(
            np.abs(acceleration),
            axis=1,
        ),
        "std_acceleration": np.std(
            acceleration,
            axis=1,
            ddof=1,
        ),
        "max_acceleration": np.max(
            acceleration,
            axis=1,
        ),
        "min_acceleration": np.min(
            acceleration,
            axis=1,
        ),
        "intensity_change": (
            second_half_intensity - first_half_intensity
        ),
        "std_abs_delta": np.std(
            abs_deltas,
            axis=1,
            ddof=1,
        ),
    }


def validate_scale(m1_close, scale, window_size):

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

    # 1. Estrutura das colunas

    missing_columns = (
        set(EXPECTED_COLUMNS) - set(features.columns)
    )

    extra_columns = (
        set(features.columns) - set(EXPECTED_COLUMNS)
    )

    if missing_columns:
        errors.append(
            f"Colunas ausentes: {sorted(missing_columns)}"
        )

    if extra_columns:
        errors.append(
            f"Colunas inesperadas: {sorted(extra_columns)}"
        )

    if list(features.columns) != EXPECTED_COLUMNS:
        errors.append("Ordem das colunas incorreta.")

    # Interrompe verificações que dependem das colunas.
    if missing_columns:
        print("RESULTADO: REPROVADO")
        for error in errors:
            print("-", error)
        return False

    # 2. Quantidade de registros

    if len(features) != len(index):
        errors.append("Quantidade de registros divergente.")

    if features["window_id"].duplicated().any():
        errors.append("Identificadores duplicados.")

    if not features["window_id"].equals(index["window_id"]):
        errors.append("Identificadores ou ordem divergentes.")

    # 3. Metadados

    if not (features["scale"] == scale.upper()).all():
        errors.append("Identificação de escala incorreta.")

    if not (features["observations"] == window_size).all():
        errors.append("Quantidade de observações incorreta.")

    for col in ["window_start", "window_end"]:
        if not features[col].equals(index[col]):
            errors.append(f"Datas divergentes: {col}")

    # 4. Valores ausentes e infinitos

    numeric = features.select_dtypes(include="number")

    null_count = int(numeric.isna().sum().sum())

    infinite_count = int(
        np.isinf(numeric.to_numpy(dtype=float)).sum()
    )

    if null_count:
        errors.append(f"Valores ausentes: {null_count}")

    if infinite_count:
        errors.append(f"Valores infinitos: {infinite_count}")

    # 5. Restrições matemáticas básicas

    if (features["mean_abs_acceleration"] < 0).any():
        errors.append("Aceleração absoluta média negativa.")

    if (features["std_acceleration"] < 0).any():
        errors.append("Desvio da aceleração negativo.")

    if (features["std_abs_delta"] < 0).any():
        errors.append("Desvio da intensidade negativo.")

    if (
        features["max_acceleration"]
        < features["min_acceleration"]
    ).any():
        errors.append("Máximo de aceleração menor que o mínimo.")

    # 6. Recalcular e comparar as métricas

    recalculation_errors = {
        col: 0 for col in METRIC_COLUMNS
    }

    max_residuals = {
        col: 0.0 for col in METRIC_COLUMNS
    }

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

        expected = calculate_dynamics(close_values)

        actual_batch = features.iloc[
            batch_start:batch_start + len(batch)
        ]

        for col in METRIC_COLUMNS:

            actual = actual_batch[col].to_numpy(dtype=float)
            expected_values = expected[col]

            residual = np.abs(actual - expected_values)

            invalid = ~np.isclose(
                actual,
                expected_values,
                rtol=1e-7,
                atol=TOLERANCE,
            )

            recalculation_errors[col] += int(
                invalid.sum()
            )

            max_residuals[col] = max(
                max_residuals[col],
                float(np.max(residual)),
            )

    for col, count in recalculation_errors.items():

        if count:
            errors.append(
                f"{col}: {count:,} divergências no recálculo."
            )

    # 7. Relatório

    print(f"Janelas: {len(features):,}")
    print(f"Colunas: {len(features.columns)}")
    print(f"Valores ausentes: {null_count:,}")
    print(f"Valores infinitos: {infinite_count:,}")

    print("\nMédias das características:")

    for col in METRIC_COLUMNS:
        print(
            f"{col:<27} "
            f"{features[col].mean():.8f}"
        )

    print("\nMaior resíduo do recálculo:")

    for col in METRIC_COLUMNS:
        print(
            f"{col:<27} "
            f"{max_residuals[col]:.12f}"
        )

    print("\nRESULTADO:", "REPROVADO" if errors else "APROVADO")

    for error in errors:
        print("-", error)

    return not errors


def main():

    print("AUDITORIA DAS CARACTERÍSTICAS DE DINÂMICA")

    m1 = pd.read_parquet(M1_FILE)

    m1_close = m1["close"].to_numpy(dtype=float)

    print(f"Registros M1 disponíveis: {len(m1_close):,}")

    results = {}

    for scale, window_size in SCALES.items():

        results[scale] = validate_scale(
            m1_close,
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
