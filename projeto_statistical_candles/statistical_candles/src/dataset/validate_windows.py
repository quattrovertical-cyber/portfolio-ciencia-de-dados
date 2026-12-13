
from pathlib import Path

import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

WINDOWS_DIR = ROOT_DIR / "data" / "processed" / "windows"

SCALES = {
    "m5": 5,
    "m15": 15,
    "m30": 30,
    "m60": 60,
    "m120": 120,
}

REQUIRED_COLUMNS = [
    "scale",
    "window_start",
    "window_end",
    "observations",
    "open",
    "high",
    "low",
    "close",
    "tick_volume",
    "real_volume",
    "spread_mean",
]


def validate_file(scale_name, window_size):

    file_path = WINDOWS_DIR / f"{scale_name}.parquet"

    print("\n" + "=" * 60)
    print(f"VALIDANDO {scale_name.upper()}")
    print("=" * 60)

    if not file_path.exists():
        print(f"ERRO: arquivo não encontrado: {file_path}")
        return False

    df = pd.read_parquet(file_path)

    errors = []

    # 1. Verificação das colunas
    missing_columns = [
        col for col in REQUIRED_COLUMNS
        if col not in df.columns
    ]

    if missing_columns:
        errors.append(f"Colunas ausentes: {missing_columns}")

    if missing_columns:
        print(f"Registros encontrados: {len(df):,}")
        print("RESULTADO: FALHA")
        for error in errors:
            print(f"- {error}")
        return False

    # 2. Conversão e ordenação temporal
    df["window_start"] = pd.to_datetime(df["window_start"])
    df["window_end"] = pd.to_datetime(df["window_end"])

    df = df.sort_values("window_start").reset_index(drop=True)

    # 3. Quantidade de observações por janela
    invalid_observations = (
        df["observations"] != window_size
    )

    if invalid_observations.any():
        errors.append(
            f"{invalid_observations.sum():,} janelas "
            "com quantidade incorreta de observações."
        )

    # 4. Duração temporal da janela
    expected_duration = pd.Timedelta(
        minutes=window_size - 1
    )

    actual_duration = df["window_end"] - df["window_start"]

    invalid_duration = actual_duration != expected_duration

    if invalid_duration.any():
        errors.append(
            f"{invalid_duration.sum():,} janelas "
            "com duração temporal incorreta."
        )

    # 5. Verificação de duplicatas
    duplicates = df.duplicated(
        subset=["window_start"],
        keep=False
    )

    if duplicates.any():
        errors.append(
            f"{duplicates.sum():,} registros duplicados "
            "pelo horário inicial."
        )

    # 6. Consistência OHLC
    invalid_ohlc = (
        (df["high"] < df["low"])
        | (df["high"] < df["open"])
        | (df["high"] < df["close"])
        | (df["low"] > df["open"])
        | (df["low"] > df["close"])
    )

    if invalid_ohlc.any():
        errors.append(
            f"{invalid_ohlc.sum():,} janelas "
            "com OHLC inconsistente."
        )

    # 7. Verificação de valores negativos
    numeric_columns = [
        "open",
        "high",
        "low",
        "close",
        "tick_volume",
        "real_volume",
        "spread_mean",
    ]

    negative_values = (
        df[numeric_columns] < 0
    ).any(axis=1)

    if negative_values.any():
        errors.append(
            f"{negative_values.sum():,} janelas "
            "com valores numéricos negativos."
        )

    # 8. Valores ausentes
    missing_values = df[REQUIRED_COLUMNS].isna().sum()

    missing_values = missing_values[
        missing_values > 0
    ]

    if not missing_values.empty:
        errors.append(
            f"Valores ausentes: {missing_values.to_dict()}"
        )

    # 9. Intervalos entre inícios das janelas
    start_diffs = df["window_start"].diff()

    consecutive_windows = (
        start_diffs == pd.Timedelta(minutes=1)
    ).sum()

    gaps = (
        start_diffs > pd.Timedelta(minutes=1)
    ).sum()

    unexpected_intervals = (
        (start_diffs < pd.Timedelta(minutes=1))
    ).sum()

    if unexpected_intervals:
        errors.append(
            f"{unexpected_intervals:,} intervalos "
            "menores que um minuto."
        )

    # 10. Relatório
    print(f"Arquivo: {file_path.name}")
    print(f"Registros: {len(df):,}")

    if not df.empty:
        print(f"Primeira janela: {df['window_start'].min()}")
        print(f"Última janela: {df['window_start'].max()}")

    print(f"Observações esperadas por janela: {window_size}")
    print(f"Janelas consecutivas: {consecutive_windows:,}")
    print(f"Intervalos maiores que um minuto: {gaps:,}")

    print("\nTipos de dados:")
    print(df.dtypes.to_string())

    if errors:
        print("\nRESULTADO: FALHA")

        for error in errors:
            print(f"- {error}")

        return False

    print("\nRESULTADO: APROVADO")

    return True


def main():

    print("AUDITORIA DOS DADOS MULTIESCALA")

    if not WINDOWS_DIR.exists():
        raise FileNotFoundError(
            f"Diretório não encontrado: {WINDOWS_DIR}"
        )

    results = {}

    for scale_name, window_size in SCALES.items():

        results[scale_name] = validate_file(
            scale_name,
            window_size
        )

    print("\n" + "=" * 60)
    print("RESUMO DA AUDITORIA")
    print("=" * 60)

    for scale_name, approved in results.items():

        status = (
            "APROVADO"
            if approved
            else "REPROVADO"
        )

        print(f"{scale_name.upper():<8} {status}")

    approved_count = sum(results.values())

    print(
        f"\nEscalas aprovadas: "
        f"{approved_count}/{len(SCALES)}"
    )

    if approved_count != len(SCALES):
        raise SystemExit(
            "\nAuditoria encontrou problemas. "
            "Verifique os resultados acima."
        )

    print("\nTodas as escalas passaram na auditoria.")


if __name__ == "__main__":
    main()