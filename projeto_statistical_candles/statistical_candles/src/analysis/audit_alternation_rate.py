
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURAÇÃO
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

INPUT_FILE = (
    ROOT
    / "data"
    / "analysis"
    / "multiscale_features.parquet"
)

OUTPUT_FILE = (
    ROOT
    / "data"
    / "analysis"
    / "audits"
    / "alternation_rate_audit.csv"
)


# ============================================================
# LEITURA
# ============================================================

print("=" * 65)
print("AUDITORIA DA TAXA DE ALTERNÂNCIA")
print("=" * 65)

df = pd.read_parquet(INPUT_FILE)

required_columns = [
    "scale",
    "positive_moves",
    "negative_moves",
    "alternations",
]

missing = [col for col in required_columns if col not in df.columns]

if missing:
    raise ValueError(f"Colunas ausentes no dataset: {missing}")

print(f"\nRegistros carregados: {len(df):,}")


# ============================================================
# CÁLCULOS
# ============================================================

df["nonzero_moves"] = (
    df["positive_moves"] + df["negative_moves"]
)

df["alternation_opportunities"] = (
    df["nonzero_moves"] - 1
).clip(lower=0)

# Casos com oportunidade válida
df["valid_rate"] = df["nonzero_moves"] > 1

# Taxa calculada com a definição corrigida
df["alternation_rate_corrected"] = np.where(
    df["valid_rate"],
    df["alternations"] / df["alternation_opportunities"],
    np.nan,
)

# Taxa anterior: zero quando não há oportunidade válida
df["alternation_rate_previous"] = np.where(
    df["valid_rate"],
    df["alternation_rate_corrected"],
    0.0,
)


# ============================================================
# VERIFICAÇÕES
# ============================================================

df["alternation_invariant_ok"] = (
    df["alternations"] <= df["alternation_opportunities"]
)

df["rate_bounds_ok"] = (
    df["alternation_rate_corrected"].isna()
    | (
        (df["alternation_rate_corrected"] >= 0)
        & (df["alternation_rate_corrected"] <= 1)
    )
)


# ============================================================
# RESUMO POR ESCALA
# ============================================================

results = []

for scale, group in df.groupby("scale", sort=False):

    total = len(group)
    invalid = int((~group["valid_rate"]).sum())
    valid = total - invalid

    invariant_errors = int(
        (~group["alternation_invariant_ok"]).sum()
    )

    bounds_errors = int(
        (~group["rate_bounds_ok"]).sum()
    )

    results.append({
        "scale": scale,
        "total_windows": total,
        "valid_windows": valid,
        "invalid_windows": invalid,
        "invalid_percentage": (
            invalid / total * 100 if total else np.nan
        ),
        "valid_percentage": (
            valid / total * 100 if total else np.nan
        ),
        "mean_alternation_rate": (
            group.loc[
                group["valid_rate"],
                "alternation_rate_corrected",
            ].mean()
        ),
        "median_alternation_rate": (
            group.loc[
                group["valid_rate"],
                "alternation_rate_corrected",
            ].median()
        ),
        "alternation_invariant_errors": invariant_errors,
        "rate_bounds_errors": bounds_errors,
    })


summary = pd.DataFrame(results)


# ============================================================
# EXPORTAÇÃO
# ============================================================

OUTPUT_FILE.parent.mkdir(
    parents=True,
    exist_ok=True,
)

summary.to_csv(
    OUTPUT_FILE,
    index=False,
)


# ============================================================
# RESULTADO
# ============================================================

print("\n" + "=" * 65)
print("RESULTADO POR ESCALA")
print("=" * 65)

print(
    summary.to_string(
        index=False,
        formatters={
            "invalid_percentage": "{:.6f}%".format,
            "valid_percentage": "{:.6f}%".format,
            "mean_alternation_rate": "{:.6f}".format,
            "median_alternation_rate": "{:.6f}".format,
        },
    )
)

print("\n" + "=" * 65)
print("RESULTADO GERAL")
print("=" * 65)

total = len(df)
invalid = int((~df["valid_rate"]).sum())

print(f"Total de janelas: {total:,}")
print(f"Janelas válidas: {total - invalid:,}")
print(f"Janelas inválidas: {invalid:,}")

if total:
    print(f"Percentual inválido: {invalid / total * 100:.6f}%")

print(
    "Violações da invariância: "
    f"{int((~df['alternation_invariant_ok']).sum())}"
)

print(
    "Taxas fora do intervalo [0, 1]: "
    f"{int((~df['rate_bounds_ok']).sum())}"
)

print(f"\nRelatório: {OUTPUT_FILE}")
print("\nAUDITORIA CONCLUÍDA.")
