

from pathlib import Path
import pandas as pd

# Diretório principal do projeto
ROOT_DIR = Path(__file__).resolve().parents[2]

# Arquivos de entrada e saída
RAW_FILE = ROOT_DIR / "artifacts" / "raw" / "US500_M1.csv"
OUTPUT_FILE = ROOT_DIR / "artifacts" / "processed" / "m1.parquet"


def load_market_data(file_path: Path) -> pd.DataFrame:

    if not file_path.exists():
        raise FileNotFoundError(
            f"Arquivo não encontrado: {file_path}"
        )

    # Exportação original do MetaTrader 5
    df = pd.read_csv(file_path, sep="\t")

    return normalize_market_data(df)


def normalize_market_data(df: pd.DataFrame) -> pd.DataFrame:
    """Same historical normalization, callable on a bounded monthly frame."""
    df = df.copy()

    # Padronização dos nomes das colunas
    df.columns = (
        df.columns
        .str.strip()
        .str.replace("<", "", regex=False)
        .str.replace(">", "", regex=False)
        .str.lower()
    )

    # Combinação de data e hora
    df["datetime"] = pd.to_datetime(
        df["date"] + " " + df["time"],
        format="%Y.%m.%d %H:%M:%S",
        errors="coerce"
    )

    # Renomeação das colunas
    df = df.rename(columns={
        "open": "open",
        "high": "high",
        "low": "low",
        "close": "close",
        "tickvol": "tick_volume",
        "vol": "real_volume",
        "spread": "spread"
    })

    # Colunas numéricas
    numeric_columns = [
        "open",
        "high",
        "low",
        "close",
        "tick_volume",
        "real_volume",
        "spread"
    ]

    for col in numeric_columns:
        df[col] = pd.to_numeric(df[col], errors="coerce")

    # Remoção de registros inválidos
    df = df.dropna(
        subset=["datetime"] + numeric_columns
    )

    # Ordenação cronológica
    df = df.sort_values("datetime")

    # Remoção de duplicatas
    df = df.drop_duplicates(
        subset="datetime",
        keep="last"
    )

    # Validação da estrutura OHLC
    invalid_ohlc = (
        (df["high"] < df["low"])
        | (df["high"] < df["open"])
        | (df["high"] < df["close"])
        | (df["low"] > df["open"])
        | (df["low"] > df["close"])
    )

    if invalid_ohlc.any():
        raise ValueError(
            f"Encontrados {invalid_ohlc.sum()} "
            "registros com OHLC inconsistente."
        )

    # Mantém somente as colunas necessárias
    df = df[
        [
            "datetime",
            "open",
            "high",
            "low",
            "close",
            "tick_volume",
            "real_volume",
            "spread"
        ]
    ]

    return df.reset_index(drop=True)


def main():

    print("Iniciando ingestão dos dados M1...")

    df = load_market_data(RAW_FILE)

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    # Armazenamento em Parquet
    df.to_parquet(
        OUTPUT_FILE,
        engine="pyarrow",
        index=False
    )

    print("\nIngestão concluída.")

    print(f"Registros: {len(df):,}")
    print(f"Início: {df['datetime'].min()}")
    print(f"Fim: {df['datetime'].max()}")

    print("\nColunas armazenadas:")
    print(df.columns.tolist())

    print(f"\nArquivo gerado: {OUTPUT_FILE}")

    print("\nPrimeiras observações:")
    print(df.head())

    print("\nÚltimas observações:")
    print(df.tail())


if __name__ == "__main__":
    main()