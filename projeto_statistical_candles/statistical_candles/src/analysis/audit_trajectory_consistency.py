
from pathlib import Path

import numpy as np
import pandas as pd


# ============================================================
# CONFIGURAÇÃO
# ============================================================

ROOT = Path(__file__).resolve().parents[2]

M1_FILE = ROOT / "data" / "processed" / "m1.parquet"

FEATURES_FILE = (
    ROOT
    / "data"
    / "analysis"
    / "multiscale_features.parquet"
)

OUTPUT_DIR = ROOT / "data" / "analysis" / "audits"

OUTPUT_FILE = (
    OUTPUT_DIR / "trajectory_consistency_audit.csv"
)

SCALES = {
    "M5": 5,
    "M15": 15,
    "M30": 30,
    "M60": 60,
    "M120": 120,
}

BATCH_SIZE = 5000

METRICS = [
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


# ============================================================
# RECÁLCULO INDEPENDENTE
# ============================================================

def calculate_max_run(signs, target):
    mask = signs == target

    padded = np.pad(
        mask,
        ((0, 0), (1, 1)),
        constant_values=False,
    )

    changes = np.diff(
        padded.astype(np.int8),
        axis=1,
    )

    starts = np.where(changes == 1)
    ends = np.where(changes == -1)

    lengths = ends[1] - starts[1]

    result = np.zeros(
        signs.shape[0],
        dtype=np.int32,
    )

    if len(starts[0]) > 0:
        np.maximum.at(
            result,
            starts[0],
            lengths,
        )

    return result


def calculate_features(close_values):

    deltas = np.diff(close_values, axis=1)
    signs = np.sign(deltas)

    positive = deltas > 0
    negative = deltas < 0
    zero = deltas == 0

    net = close_values[:, -1] - close_values[:, 0]

    path = np.sum(np.abs(deltas), axis=1)

    efficiency = np.divide(
        np.abs(net),
        path,
        out=np.zeros_like(path, dtype=float),
        where=path > 0,
    )

    positive_moves = np.sum(positive, axis=1)
    negative_moves = np.sum(negative, axis=1)
    zero_moves = np.sum(zero, axis=1)

    # Alternâncias ignoram deslocamentos nulos.
    alternations = np.zeros(
        len(close_values),
        dtype=np.int32,
    )

    for i in range(len(close_values)):
        sequence = signs[i]
        sequence = sequence[sequence != 0]

        if len(sequence) > 1:
            alternations[i] = np.sum(
                sequence[1:] != sequence[:-1]
            )

    max_positive_move = np.max(
        np.where(positive, deltas, 0),
        axis=1,
    )

    max_negative_move = np.min(
        np.where(negative, deltas, 0),
        axis=1,
    )

    max_positive_run = calculate_max_run(signs, 1)
    max_negative_run = calculate_max_run(signs, -1)

    return {
        "net_displacement": net,
        "path_length": path,
        "directional_efficiency": efficiency,
        "positive_moves": positive_moves,
        "negative_moves": negative_moves,
        "zero_moves": zero_moves,
        "alternations": alternations,
        "max_positive_move": max_positive_move,
        "max_negative_move": max_negative_move,
        "max_positive_run": max_positive_run,
        "max_negative_run": max_negative_run,
    }


# ============================================================
# AUDITORIA
# ============================================================

def main():

    print("=" * 65)
    print("AUDITORIA INDEPENDENTE DAS MÉTRICAS DE TRAJETÓRIA")
    print("=" * 65)

    m1 = pd.read_parquet(M1_FILE)
    features = pd.read_parquet(FEATURES_FILE)

    close = m1["close"].to_numpy(dtype=float)

    print(f"Registros M1: {len(close):,}")
    print(f"Registros integrados: {len(features):,}")

    missing = set(METRICS) - set(features.columns)

    if missing:
        raise ValueError(
            f"Métricas ausentes na base integrada: {missing}"
        )

    reports = []

    for scale, window_size in SCALES.items():

        print(f"\nAuditando {scale}...")

        group = (
            features[features["scale"] == scale]
            .sort_values("start_index")
            .reset_index(drop=True)
        )

        starts = group["start_index"].to_numpy(dtype=int)

        if len(starts) == 0:
            raise ValueError(f"Escala sem registros: {scale}")

        scale_errors = {
            metric: {
                "mismatch_count": 0,
                "max_abs_error": 0.0,
            }
            for metric in METRICS
        }

        identity_errors = {
            "move_count_identity": 0,
            "net_path_inequality": 0,
            "efficiency_identity": 0,
            "alternation_bound": 0,
            "positive_run_bound": 0,
            "negative_run_bound": 0,
        }

        for batch_start in range(0, len(group), BATCH_SIZE):

            batch_end = min(
                batch_start + BATCH_SIZE,
                len(group),
            )

            batch = group.iloc[batch_start:batch_end]

            batch_starts = starts[batch_start:batch_end]

            positions = (
                batch_starts[:, None]
                + np.arange(window_size)
            )

            if positions.max() >= len(close):
                raise ValueError(
                    f"Índice fora dos dados M1 em {scale}."
                )

            close_values = close[positions]

            expected = calculate_features(close_values)

            for metric in METRICS:

                actual = batch[metric].to_numpy(dtype=float)
                calculated = np.asarray(expected[metric], dtype=float)

                matches = np.isclose(
                    actual,
                    calculated,
                    rtol=1e-9,
                    atol=1e-9,
                    equal_nan=True,
                )

                errors = np.abs(actual - calculated)

                scale_errors[metric]["mismatch_count"] += int(
                    np.sum(~matches)
                )

                finite_errors = errors[np.isfinite(errors)]

                if len(finite_errors):
                    scale_errors[metric]["max_abs_error"] = max(
                        scale_errors[metric]["max_abs_error"],
                        float(np.max(finite_errors)),
                    )

            # ------------------------------------------------
            # Identidades matemáticas
            # ------------------------------------------------

            positive = batch["positive_moves"].to_numpy(dtype=int)
            negative = batch["negative_moves"].to_numpy(dtype=int)
            zero = batch["zero_moves"].to_numpy(dtype=int)

            observations = batch["observations"].to_numpy(dtype=int)

            move_identity = (
                positive + negative + zero == observations - 1
            )

            identity_errors["move_count_identity"] += int(
                np.sum(~move_identity)
            )

            net = batch["net_displacement"].to_numpy(dtype=float)
            path = batch["path_length"].to_numpy(dtype=float)

            net_path = (
                np.abs(net) <= path + 1e-9
            )

            identity_errors["net_path_inequality"] += int(
                np.sum(~net_path)
            )

            efficiency = batch[
                "directional_efficiency"
            ].to_numpy(dtype=float)

            expected_efficiency = np.divide(
                np.abs(net),
                path,
                out=np.zeros_like(path),
                where=path > 0,
            )

            efficiency_identity = np.isclose(
                efficiency,
                expected_efficiency,
                rtol=1e-9,
                atol=1e-9,
            )

            identity_errors["efficiency_identity"] += int(
                np.sum(~efficiency_identity)
            )

            alternations = batch[
                "alternations"
            ].to_numpy(dtype=int)

            opportunities = positive + negative - 1

            alternation_bound = (
                (alternations >= 0)
                & (alternations <= np.maximum(opportunities, 0))
            )

            identity_errors["alternation_bound"] += int(
                np.sum(~alternation_bound)
            )

            positive_run = batch[
                "max_positive_run"
            ].to_numpy(dtype=int)

            negative_run = batch[
                "max_negative_run"
            ].to_numpy(dtype=int)

            positive_run_bound = (
                (positive_run >= 0)
                & (positive_run <= positive)
            )

            negative_run_bound = (
                (negative_run >= 0)
                & (negative_run <= negative)
            )

            identity_errors["positive_run_bound"] += int(
                np.sum(~positive_run_bound)
            )

            identity_errors["negative_run_bound"] += int(
                np.sum(~negative_run_bound)
            )

        # ----------------------------------------------------
        # Relatório por escala e métrica
        # ----------------------------------------------------

        for metric, values in scale_errors.items():

            reports.append({
                "scale": scale,
                "category": "recalculation",
                "test": metric,
                "mismatch_count": values["mismatch_count"],
                "max_abs_error": values["max_abs_error"],
                "records": len(group),
            })

        for test, errors in identity_errors.items():

            reports.append({
                "scale": scale,
                "category": "identity",
                "test": test,
                "mismatch_count": errors,
                "max_abs_error": np.nan,
                "records": len(group),
            })

        total_errors = (
            sum(v["mismatch_count"] for v in scale_errors.values())
            + sum(identity_errors.values())
        )

        print(f"  Registros: {len(group):,}")
        print(f"  Divergências: {total_errors:,}")

    # ========================================================
    # SALVAR RESULTADO
    # ========================================================

    report = pd.DataFrame(reports)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    report.to_csv(
        OUTPUT_FILE,
        index=False,
        float_format="%.12f",
    )

    total_mismatches = report["mismatch_count"].sum()

    print("\n" + "=" * 65)
    print("RESULTADO DA AUDITORIA")
    print("=" * 65)

    print(f"Testes executados: {len(report)}")
    print(f"Total de divergências: {total_mismatches:,}")

    print("\nDivergências por teste:")

    print(
        report[
            report["mismatch_count"] > 0
        ].to_string(index=False)
    )

    print(f"\nRelatório: {OUTPUT_FILE}")

    if total_mismatches == 0:
        print("\nAUDITORIA APROVADA.")
    else:
        print("\nAUDITORIA IDENTIFICOU DIVERGÊNCIAS.")


if __name__ == "__main__":
    main()
