
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURAÇÃO
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    PROJECT_ROOT
    / "data"
    / "analysis"
    / "multiscale_features.parquet"
)

OUTPUT_DIR = (
    PROJECT_ROOT
    / "data"
    / "analysis"
    / "descriptive"
)

OUTPUT_PARQUET = OUTPUT_DIR / "multiscale_descriptive.parquet"
OUTPUT_CSV = OUTPUT_DIR / "multiscale_descriptive.csv"

EXPECTED_SCALES = ["M5", "M15", "M30", "M60", "M120"]
EXPECTED_METRICS = 50

METADATA_COLUMNS = {
    "window_id",
    "scale",
    "segment_id",
    "window_start",
    "window_end",
    "start_index",
    "end_index",
    "observations",
}


# ============================================================
# FUNÇÕES
# ============================================================

def calculate_statistics(series: pd.Series) -> dict:
    """
    Calcula estatísticas descritivas de uma métrica
    dentro de uma escala.
    """

    values = series.dropna()

    if values.empty:
        raise ValueError(
            f"Métrica sem observações válidas: {series.name}"
        )

    mean = values.mean()
    std = values.std(ddof=1)

    minimum = values.min()

    # CV somente para variáveis não negativas
    # com média positiva.
    if minimum >= 0 and mean > 0:
        cv = std / mean
    else:
        cv = np.nan

    return {
        "count": len(values),
        "mean": mean,
        "median": values.median(),
        "std": std,
        "min": minimum,
        "q05": values.quantile(0.05),
        "q25": values.quantile(0.25),
        "q50": values.quantile(0.50),
        "q75": values.quantile(0.75),
        "q95": values.quantile(0.95),
        "max": values.max(),
        "skewness": values.skew(),
        "kurtosis": values.kurt(),
        "coefficient_of_variation": cv,
    }


# ============================================================
# PROCESSAMENTO PRINCIPAL
# ============================================================

def main():

    print("=" * 65)
    print("ANÁLISE DESCRITIVA MULTIESCALA")
    print("=" * 65)

    # --------------------------------------------------------
    # 1. Carregar dataset integrado
    # --------------------------------------------------------

    if not INPUT_FILE.exists():
        raise FileNotFoundError(
            f"Dataset não encontrado:\n{INPUT_FILE}"
        )

    df = pd.read_parquet(INPUT_FILE)

    print(f"\nRegistros carregados: {len(df):,}")

    # --------------------------------------------------------
    # 2. Validar escalas
    # --------------------------------------------------------

    scales = sorted(
        df["scale"].dropna().unique(),
        key=lambda x: EXPECTED_SCALES.index(x)
        if x in EXPECTED_SCALES else 999
    )

    if scales != EXPECTED_SCALES:
        raise ValueError(
            f"Escalas inesperadas.\n"
            f"Esperadas: {EXPECTED_SCALES}\n"
            f"Encontradas: {scales}"
        )

    # --------------------------------------------------------
    # 3. Identificar métricas
    # --------------------------------------------------------

    metric_columns = [
        col
        for col in df.columns
        if col not in METADATA_COLUMNS
        and col != "scale"
        and pd.api.types.is_numeric_dtype(df[col])
    ]

    if len(metric_columns) != EXPECTED_METRICS:
        raise ValueError(
            f"Esperadas {EXPECTED_METRICS} métricas, "
            f"encontradas {len(metric_columns)}.\n"
            f"Métricas identificadas: {metric_columns}"
        )

    print(f"Métricas identificadas: {len(metric_columns)}")

    # --------------------------------------------------------
    # 4. Validar valores
    # --------------------------------------------------------

    for metric in metric_columns:

        values = df[metric].to_numpy(dtype=float)

        if not np.isfinite(values).all():
            raise ValueError(
                f"Valores nulos ou infinitos encontrados: {metric}"
            )

    # --------------------------------------------------------
    # 5. Calcular estatísticas por escala
    # --------------------------------------------------------

    results = []

    for scale in EXPECTED_SCALES:

        print(f"\nProcessando {scale}...")

        df_scale = df[df["scale"] == scale]

        print(
            f"  Janelas: {len(df_scale):,}"
        )

        for metric in metric_columns:

            stats = calculate_statistics(
                df_scale[metric]
            )

            results.append({
                "scale": scale,
                "metric": metric,
                **stats,
            })

    # --------------------------------------------------------
    # 6. Construir tabela final
    # --------------------------------------------------------

    result = pd.DataFrame(results)

    result = result.sort_values(
        ["metric", "scale"],
        key=lambda col: (
            col.map({
                scale: i
                for i, scale in enumerate(EXPECTED_SCALES)
            })
            if col.name == "scale"
            else col
        )
    ).reset_index(drop=True)

    # --------------------------------------------------------
    # 7. Validar resultado
    # --------------------------------------------------------

    expected_rows = len(EXPECTED_SCALES) * EXPECTED_METRICS

    if len(result) != expected_rows:
        raise ValueError(
            f"Quantidade incorreta de linhas: {len(result)}. "
            f"Esperado: {expected_rows}"
        )

    if result.duplicated(["scale", "metric"]).any():
        raise ValueError(
            "Existem combinações duplicadas de escala e métrica."
        )

    if result.isna().all(axis=0).any():
        raise ValueError(
            "Uma ou mais colunas ficaram inteiramente vazias."
        )

    # --------------------------------------------------------
    # 8. Salvar resultados
    # --------------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True
    )

    result.to_parquet(
        OUTPUT_PARQUET,
        index=False
    )

    result.to_csv(
        OUTPUT_CSV,
        index=False,
        float_format="%.10f"
    )

    # --------------------------------------------------------
    # 9. Relatório
    # --------------------------------------------------------

    print("\n" + "=" * 65)
    print("RESULTADO DA ANÁLISE")
    print("=" * 65)

    print(f"\nEscalas: {len(EXPECTED_SCALES)}")
    print(f"Métricas: {len(metric_columns)}")
    print(f"Registros estatísticos: {len(result):,}")

    print("\nArquivos gerados:")
    print(f"Parquet: {OUTPUT_PARQUET}")
    print(f"CSV:     {OUTPUT_CSV}")

    print("\nAmostra do resultado:")
    print(
        result[
            [
                "scale",
                "metric",
                "mean",
                "median",
                "std",
                "q05",
                "q95",
                "skewness",
                "kurtosis",
            ]
        ].head(15).to_string(index=False)
    )

    print("\nANÁLISE DESCRITIVA CONCLUÍDA.")


if __name__ == "__main__":
    main()
