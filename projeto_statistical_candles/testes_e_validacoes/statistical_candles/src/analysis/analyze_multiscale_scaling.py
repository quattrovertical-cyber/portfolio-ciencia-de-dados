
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
    / "scaling"
)

OUTPUT_SUMMARY_PARQUET = (
    OUTPUT_DIR / "multiscale_scaling_summary.parquet"
)

OUTPUT_SUMMARY_CSV = (
    OUTPUT_DIR / "multiscale_scaling_summary.csv"
)

OUTPUT_DIAGNOSTICS_PARQUET = (
    OUTPUT_DIR / "multiscale_scaling_diagnostics.parquet"
)

OUTPUT_DIAGNOSTICS_CSV = (
    OUTPUT_DIR / "multiscale_scaling_diagnostics.csv"
)

SCALES = ["M5", "M15", "M30", "M60", "M120"]

WINDOW_SIZES = {
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "M60": 60,
    "M120": 120,
}

EXPECTED_COMMON_STARTS = 91_313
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

def calculate_summary(values):
    """Estatísticas descritivas de uma métrica."""

    values = pd.Series(values).dropna()

    if values.empty:
        raise ValueError("Grupo sem valores válidos.")

    return {
        "count": len(values),
        "mean": values.mean(),
        "median": values.median(),
        "std": values.std(ddof=1),
        "min": values.min(),
        "q05": values.quantile(0.05),
        "q25": values.quantile(0.25),
        "q75": values.quantile(0.75),
        "q95": values.quantile(0.95),
        "max": values.max(),
    }


def calculate_log_scaling(values, sizes):
    """
    Ajusta:

        log(métrica) = intercepto + beta * log(janela)

    Só calcula quando todos os valores são positivos.

    O expoente é um diagnóstico descritivo,
    não uma prova de lei de potência.
    """

    values = np.asarray(values, dtype=float)
    sizes = np.asarray(sizes, dtype=float)

    if not np.isfinite(values).all():
        return np.nan, np.nan

    if np.any(values <= 0):
        return np.nan, np.nan

    x = np.log(sizes)
    y = np.log(values)

    beta, intercept = np.polyfit(x, y, 1)

    predicted = intercept + beta * x

    ss_res = np.sum((y - predicted) ** 2)
    ss_tot = np.sum((y - np.mean(y)) ** 2)

    if ss_tot == 0:
        r_squared = 1.0
    else:
        r_squared = 1 - ss_res / ss_tot

    return beta, r_squared


def add_normalized_metrics(df):
    """
    Cria métricas derivadas normalizadas.

    As métricas originais são preservadas.
    """

    result = df.copy()

    increments = (
        result["observations"].to_numpy(dtype=float) - 1
    )

    if np.any(increments <= 0):
        raise ValueError(
            "Quantidade inválida de deslocamentos por janela."
        )

    # Frequência de movimentos positivos, negativos e nulos.
    result["positive_move_rate"] = (
        result["positive_moves"] / increments
    )

    result["negative_move_rate"] = (
        result["negative_moves"] / increments
    )

    result["zero_move_rate"] = (
        result["zero_moves"] / increments
    )

    # Distância média percorrida por deslocamento M1.
    result["path_length_per_increment"] = (
        result["path_length"] / increments
    )

    # Alternâncias divididas pelas oportunidades efetivas.
    nonzero_moves = (
        result["positive_moves"]
        + result["negative_moves"]
    )

    alternation_opportunities = (
        nonzero_moves - 1
    ).clip(lower=0)

    result["alternation_rate"] = np.divide(
        result["alternations"].to_numpy(dtype=float),
        alternation_opportunities.to_numpy(dtype=float),
        out=np.full(len(result), np.nan, dtype=float),
        where=alternation_opportunities.to_numpy() > 0,
    )

    # Proporção da janela ocupada pela maior sequência.
    result["max_positive_run_ratio"] = (
        result["max_positive_run"] / increments
    )

    result["max_negative_run_ratio"] = (
        result["max_negative_run"] / increments
    )

    return result


def build_summary(df, metric_columns):
    """Calcula estatísticas por escala para cada métrica."""

    rows = []

    for metric in metric_columns:

        for scale in SCALES:

            values = df.loc[
                df["scale"] == scale,
                metric,
            ]

            stats = calculate_summary(values)

            rows.append({
                "metric": metric,
                "scale": scale,
                "window_size": WINDOW_SIZES[scale],
                **stats,
            })

    return pd.DataFrame(rows)


def build_diagnostics(summary):
    """
    Calcula expoentes de escala e razões entre extremos.

    Não atribui rótulos automáticos de invariância.
    """

    rows = []

    for metric in summary["metric"].unique():

        metric_data = (
            summary[
                summary["metric"] == metric
            ]
            .set_index("scale")
            .reindex(SCALES)
        )

        sizes = [
            WINDOW_SIZES[scale]
            for scale in SCALES
        ]

        medians = metric_data["median"].to_numpy(
            dtype=float
        )

        means = metric_data["mean"].to_numpy(
            dtype=float
        )

        beta_median, r2_median = calculate_log_scaling(
            medians,
            sizes,
        )

        beta_mean, r2_mean = calculate_log_scaling(
            means,
            sizes,
        )

        median_ratio = np.nan
        mean_ratio = np.nan

        if medians[0] != 0:
            median_ratio = medians[-1] / medians[0]

        if means[0] != 0:
            mean_ratio = means[-1] / means[0]

        rows.append({
            "metric": metric,
            "beta_median": beta_median,
            "r2_log_median": r2_median,
            "beta_mean": beta_mean,
            "r2_log_mean": r2_mean,
            "median_m5": medians[0],
            "median_m120": medians[-1],
            "median_ratio_m120_m5": median_ratio,
            "mean_m5": means[0],
            "mean_m120": means[-1],
            "mean_ratio_m120_m5": mean_ratio,
            "log_fit_valid_median": np.isfinite(beta_median),
            "log_fit_valid_mean": np.isfinite(beta_mean),
        })

    return pd.DataFrame(rows)


# ============================================================
# PROCESSAMENTO PRINCIPAL
# ============================================================

def main():

    print("=" * 65)
    print("ANÁLISE DE INVARIÂNCIA E ESCALONAMENTO")
    print("=" * 65)

    # --------------------------------------------------------
    # 1. Carregar base integrada
    # --------------------------------------------------------

    if not INPUT_FILE.exists():
        raise FileNotFoundError(INPUT_FILE)

    df = pd.read_parquet(INPUT_FILE)

    print(f"\nRegistros carregados: {len(df):,}")

    # --------------------------------------------------------
    # 2. Validar escalas e métricas
    # --------------------------------------------------------

    found_scales = set(df["scale"].dropna().unique())

    if found_scales != set(SCALES):
        raise ValueError(
            f"Escalas inesperadas: {found_scales}"
        )

    metric_columns = [
        col
        for col in df.columns
        if col not in METADATA_COLUMNS
        and pd.api.types.is_numeric_dtype(df[col])
    ]

    if len(metric_columns) != EXPECTED_METRICS:
        raise ValueError(
            f"Esperadas {EXPECTED_METRICS} métricas; "
            f"encontradas {len(metric_columns)}."
        )

    print(f"Métricas originais: {len(metric_columns)}")

    # --------------------------------------------------------
    # 3. Validar unicidade por início e escala
    # --------------------------------------------------------

    if df.duplicated(["start_index", "scale"]).any():
        raise ValueError(
            "Existem combinações duplicadas de início e escala."
        )

    # --------------------------------------------------------
    # 4. Selecionar inícios comuns às cinco escalas
    # --------------------------------------------------------

    scale_counts = (
        df.groupby("start_index")["scale"]
        .nunique()
    )

    common_starts = scale_counts[
        scale_counts == len(SCALES)
    ].index

    if len(common_starts) != EXPECTED_COMMON_STARTS:
        raise ValueError(
            f"Inícios comuns encontrados: {len(common_starts):,}. "
            f"Esperados: {EXPECTED_COMMON_STARTS:,}."
        )

    matched = df[
        df["start_index"].isin(common_starts)
    ].copy()

    expected_rows = (
        EXPECTED_COMMON_STARTS * len(SCALES)
    )

    if len(matched) != expected_rows:
        raise ValueError(
            f"Registros pareados incorretos: {len(matched):,}. "
            f"Esperados: {expected_rows:,}."
        )

    print(
        f"Inícios comuns às cinco escalas: "
        f"{len(common_starts):,}"
    )

    print(
        f"Registros pareados: {len(matched):,}"
    )

    # --------------------------------------------------------
    # 5. Validar valores originais
    # --------------------------------------------------------

    for metric in metric_columns:

        values = matched[metric].to_numpy(dtype=float)

        if not np.isfinite(values).all():
            raise ValueError(
                f"Valores ausentes ou infinitos: {metric}"
            )

    # --------------------------------------------------------
    # 6. Criar métricas normalizadas
    # --------------------------------------------------------

    matched = add_normalized_metrics(matched)

    normalized_metrics = [
        "positive_move_rate",
        "negative_move_rate",
        "zero_move_rate",
        "path_length_per_increment",
        "alternation_rate",
        "max_positive_run_ratio",
        "max_negative_run_ratio",
    ]

    all_metrics = metric_columns + normalized_metrics

    print(
        f"Métricas derivadas normalizadas: "
        f"{len(normalized_metrics)}"
    )

    print(
        f"Total de métricas analisadas: "
        f"{len(all_metrics)}"
    )

    # --------------------------------------------------------
    # 7. Estatísticas por escala
    # --------------------------------------------------------

    print("\nCalculando estatísticas por escala...")

    summary = build_summary(
        matched,
        all_metrics,
    )

    expected_summary_rows = (
        len(all_metrics) * len(SCALES)
    )

    if len(summary) != expected_summary_rows:
        raise ValueError(
            "Quantidade incorreta de resultados descritivos."
        )

    # --------------------------------------------------------
    # 8. Diagnóstico de escalonamento
    # --------------------------------------------------------

    print("Calculando expoentes de escala...")

    diagnostics = build_diagnostics(summary)

    if diagnostics["metric"].duplicated().any():
        raise ValueError(
            "Métricas duplicadas no diagnóstico."
        )

    # --------------------------------------------------------
    # 9. Salvar resultados
    # --------------------------------------------------------

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    summary.to_parquet(
        OUTPUT_SUMMARY_PARQUET,
        index=False,
    )

    summary.to_csv(
        OUTPUT_SUMMARY_CSV,
        index=False,
        float_format="%.10f",
    )

    diagnostics.to_parquet(
        OUTPUT_DIAGNOSTICS_PARQUET,
        index=False,
    )

    diagnostics.to_csv(
        OUTPUT_DIAGNOSTICS_CSV,
        index=False,
        float_format="%.10f",
    )

    # --------------------------------------------------------
    # 10. Relatório
    # --------------------------------------------------------

    print("\n" + "=" * 65)
    print("RESULTADO")
    print("=" * 65)

    print(f"Inícios comuns: {len(common_starts):,}")
    print(f"Registros pareados: {len(matched):,}")
    print(f"Métricas originais: {len(metric_columns)}")
    print(f"Métricas normalizadas: {len(normalized_metrics)}")
    print(f"Total de métricas: {len(all_metrics)}")

    print("\nAmostra dos diagnósticos:")

    print(
        diagnostics[
            [
                "metric",
                "beta_median",
                "r2_log_median",
                "median_ratio_m120_m5",
            ]
        ].head(20).to_string(index=False)
    )

    print("\nArquivos gerados:")
    print(OUTPUT_SUMMARY_PARQUET)
    print(OUTPUT_SUMMARY_CSV)
    print(OUTPUT_DIAGNOSTICS_PARQUET)
    print(OUTPUT_DIAGNOSTICS_CSV)

    print("\nANÁLISE DE ESCALONAMENTO CONCLUÍDA.")


if __name__ == "__main__":
    main()
