
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

M1_FILE = ROOT_DIR / "data" / "processed" / "m1.parquet"

INDEX_DIR = ROOT_DIR / "data" / "processed" / "window_index"

SCALES = {
    "m5": 5,
    "m15": 15,
    "m30": 30,
    "m60": 60,
    "m120": 120,
}

REQUIRED_COLUMNS = [
    "window_id",
    "scale",
    "segment_id",
    "window_start",
    "window_end",
    "start_index",
    "end_index",
    "observations",
]


def validate_file(m1, m1_datetimes, scale_name, window_size):

    file_path = INDEX_DIR / f"{scale_name}.parquet"

    print("\n" + "=" * 60)
    print(f"VALIDANDO {scale_name.upper()}")
    print("=" * 60)

    if not file_path.exists():
        print(f"ERRO: arquivo não encontrado: {file_path}")
        return False

    windows = pd.read_parquet(file_path)

    errors = []

    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in windows.columns
    ]

    if missing_columns:
        print(f"Colunas ausentes: {missing_columns}")
        return False

    if windows.empty:
        print("ERRO: arquivo sem janelas.")
        return False

    windows["window_start"] = pd.to_datetime(
        windows["window_start"]
    )

    windows["window_end"] = pd.to_datetime(
        windows["window_end"]
    )

    starts = windows["start_index"].to_numpy(dtype=np.int64)
    ends = windows["end_index"].to_numpy(dtype=np.int64)

    observations = windows["observations"].to_numpy()

    # 1. Verifica os limites dos índices.

    valid_bounds = (
        (starts >= 0)
        & (ends < len(m1))
        & (ends >= starts)
    )

    if not valid_bounds.all():
        errors.append(
            f"{(~valid_bounds).sum():,} janelas "
            "com índices fora dos limites."
        )

    # 2. Verifica a quantidade de observações.

    expected_observations = ends - starts + 1

    invalid_size = (
        (observations != window_size)
        | (expected_observations != window_size)
    )

    if invalid_size.any():
        errors.append(
            f"{invalid_size.sum():,} janelas "
            "com quantidade incorreta de observações."
        )

    # 3. Verifica se os horários correspondem aos índices M1.

    if valid_bounds.all():

        expected_starts = m1_datetimes[starts]
        expected_ends = m1_datetimes[ends]

        actual_starts = windows["window_start"].to_numpy()
        actual_ends = windows["window_end"].to_numpy()

        invalid_start = expected_starts != actual_starts
        invalid_end = expected_ends != actual_ends

        if invalid_start.any():
            errors.append(
                f"{invalid_start.sum():,} horários iniciais "
                "não correspondem aos índices M1."
            )

        if invalid_end.any():
            errors.append(
                f"{invalid_end.sum():,} horários finais "
                "não correspondem aos índices M1."
            )

    # 4. Verifica a duração temporal das janelas.

    expected_duration = pd.Timedelta(
        minutes=window_size - 1
    )

    actual_duration = (
        windows["window_end"] - windows["window_start"]
    )

    invalid_duration = actual_duration != expected_duration

    if invalid_duration.any():
        errors.append(
            f"{invalid_duration.sum():,} janelas "
            "com duração temporal incorreta."
        )

    # 5. Verifica a identificação da escala.

    invalid_scale = windows["scale"] != scale_name.upper()

    if invalid_scale.any():
        errors.append(
            f"{invalid_scale.sum():,} registros "
            "com escala incorreta."
        )

    # 6. Verifica identificadores duplicados.

    duplicated_ids = windows["window_id"].duplicated()

    if duplicated_ids.any():
        errors.append(
            f"{duplicated_ids.sum():,} identificadores duplicados."
        )

    # 7. Verifica valores ausentes.

    missing_values = windows[REQUIRED_COLUMNS].isna().sum()
    missing_values = missing_values[missing_values > 0]

    if not missing_values.empty:
        errors.append(
            f"Valores ausentes: {missing_values.to_dict()}"
        )

    print(f"Arquivo: {file_path.name}")
    print(f"Janelas: {len(windows):,}")
    print(f"Observações por janela: {window_size}")

    print(
        f"Primeira janela: "
        f"{windows['window_start'].min()}"
    )

    print(
        f"Última janela: "
        f"{windows['window_start'].max()}"
    )

    print(
        f"Índices M1 dentro dos limites: "
        f"{valid_bounds.sum():,}/{len(windows):,}"
    )

    print(
        f"Janelas com duração correta: "
        f"{(~invalid_duration).sum():,}/{len(windows):,}"
    )

    if errors:

        print("\nRESULTADO: FALHA")

        for error in errors:
            print(f"- {error}")

        return False

    print("\nRESULTADO: APROVADO")

    return True


def main():

    print("AUDITORIA DOS ÍNDICES MULTIESCALA")

    if not M1_FILE.exists():
        raise FileNotFoundError(
            f"Arquivo M1 não encontrado: {M1_FILE}"
        )

    m1 = pd.read_parquet(M1_FILE)

    m1["datetime"] = pd.to_datetime(m1["datetime"])

    m1 = (
        m1.sort_values("datetime")
        .reset_index(drop=True)
    )

    m1_datetimes = m1["datetime"].to_numpy()

    print(f"Registros M1 disponíveis: {len(m1):,}")

    results = {}

    for scale_name, window_size in SCALES.items():

        results[scale_name] = validate_file(
            m1,
            m1_datetimes,
            scale_name,
            window_size
        )

    print("\n" + "=" * 60)
    print("RESUMO DA AUDITORIA")
    print("=" * 60)

    for scale_name, approved in results.items():

        status = "APROVADO" if approved else "REPROVADO"

        print(f"{scale_name.upper():<8} {status}")

    approved_count = sum(results.values())

    print(
        f"\nEscalas aprovadas: "
        f"{approved_count}/{len(SCALES)}"
    )

    if approved_count != len(SCALES):
        raise SystemExit(
            "\nAuditoria encontrou problemas."
        )

    print("\nTodos os índices foram validados.")


if __name__ == "__main__":
    main()
