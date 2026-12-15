
from pathlib import Path

import numpy as np
import pandas as pd


ROOT_DIR = Path(__file__).resolve().parents[2]

INDEX_DIR = ROOT_DIR / "artifacts" / "processed" / "window_index"
FEATURE_DIR = ROOT_DIR / "artifacts" / "features"
OUTPUT_DIR = ROOT_DIR / "artifacts" / "analysis"

SCALES = ["m5", "m15", "m30", "m60", "m120"]

FEATURE_CLASSES = [
    "distribution",
    "amplitude",
    "trajectory",
    "dynamics",
]

INDEX_METADATA = [
    "window_id",
    "scale",
    "segment_id",
    "window_start",
    "window_end",
    "start_index",
    "end_index",
    "observations",
]

FEATURE_METADATA = [
    "window_id",
    "scale",
    "window_start",
    "window_end",
    "observations",
]


def validate_metadata(features, index, feature_class, scale):

    errors = []

    if len(features) != len(index):
        errors.append("Quantidade de registros divergente.")

    if features["window_id"].duplicated().any():
        errors.append("Identificadores duplicados.")

    if not np.array_equal(
        features["window_id"].to_numpy(),
        index["window_id"].to_numpy(),
    ):
        errors.append("Identificadores ou ordem divergentes.")

    if not (
        features["scale"].to_numpy()
        == scale.upper()
    ).all():
        errors.append("Escala incorreta.")

    if not (
        features["observations"].to_numpy()
        == index["observations"].to_numpy()
    ).all():
        errors.append("Quantidade de observações divergente.")

    for col in ["window_start", "window_end"]:

        feature_dates = pd.to_datetime(
            features[col]
        ).to_numpy()

        index_dates = pd.to_datetime(
            index[col]
        ).to_numpy()

        if not np.array_equal(feature_dates, index_dates):
            errors.append(f"Datas divergentes: {col}")

    if errors:

        details = "\n".join(
            f"  - {error}" for error in errors
        )

        raise ValueError(
            f"Falha na validação de {feature_class}/{scale}:\n"
            f"{details}"
        )


def load_scale(scale):

    print(f"\nIntegrando {scale.upper()}...")

    index_file = INDEX_DIR / f"{scale}.parquet"

    index = pd.read_parquet(index_file)

    missing_index_columns = (
        set(INDEX_METADATA) - set(index.columns)
    )

    if missing_index_columns:
        raise ValueError(
            f"Colunas ausentes no índice {scale}: "
            f"{sorted(missing_index_columns)}"
        )

    if index["window_id"].duplicated().any():
        raise ValueError(
            f"Identificadores duplicados no índice {scale}."
        )

    result = index[INDEX_METADATA].copy()

    feature_columns = []

    for feature_class in FEATURE_CLASSES:

        feature_file = (
            FEATURE_DIR
            / feature_class
            / f"{scale}.parquet"
        )

        features = pd.read_parquet(feature_file)

        missing_metadata = (
            set(FEATURE_METADATA) - set(features.columns)
        )

        if missing_metadata:
            raise ValueError(
                f"Metadados ausentes em "
                f"{feature_class}/{scale}: "
                f"{sorted(missing_metadata)}"
            )

        validate_metadata(
            features,
            index,
            feature_class,
            scale,
        )

        metrics = [
            col
            for col in features.columns
            if col not in FEATURE_METADATA
            and col != "delta_observations"
        ]

        duplicates = (
            set(metrics) & set(feature_columns)
        )

        if duplicates:
            raise ValueError(
                f"Métricas duplicadas em {scale}: "
                f"{sorted(duplicates)}"
            )

        result = result.merge(
            features[["window_id", *metrics]],
            on="window_id",
            how="left",
            validate="one_to_one",
            sort=False,
        )

        feature_columns.extend(metrics)

        print(
            f"  {feature_class:<15}"
            f"{len(metrics):>4} métricas"
        )

    # Confere a integridade da integração.
    if len(result) != len(index):
        raise ValueError(
            f"Quantidade de registros alterada em {scale}."
        )

    if result[feature_columns].isna().any().any():
        raise ValueError(
            f"Valores ausentes após integração em {scale}."
        )

    numeric = result[feature_columns].select_dtypes(
        include="number"
    )

    if np.isinf(numeric.to_numpy(dtype=float)).any():
        raise ValueError(
            f"Valores infinitos após integração em {scale}."
        )

    result["scale"] = scale.upper()

    print(f"  Janelas integradas: {len(result):,}")
    print(f"  Métricas: {len(feature_columns)}")

    return result


def main():

    print("INTEGRAÇÃO DAS CARACTERÍSTICAS MULTIESCALA")
    print("=" * 60)

    datasets = []

    common_starts = None

    for scale in SCALES:

        result = load_scale(scale)

        current_starts = set(
            result["start_index"].to_numpy()
        )

        if common_starts is None:
            common_starts = current_starts
        else:
            common_starts &= current_starts

        datasets.append(result)

    # Junta todas as escalas em formato longo.
    integrated = pd.concat(
        datasets,
        ignore_index=True,
    )

    integrated = integrated.sort_values(
        ["start_index", "scale"],
        key=lambda col: (
            col.map({
                "M5": 5,
                "M15": 15,
                "M30": 30,
                "M60": 60,
                "M120": 120,
            })
            if col.name == "scale"
            else col
        ),
    ).reset_index(drop=True)

    OUTPUT_DIR.mkdir(
        parents=True,
        exist_ok=True,
    )

    output_file = (
        OUTPUT_DIR / "multiscale_features.parquet"
    )

    integrated.to_parquet(
        output_file,
        index=False,
        compression="zstd",
    )

    print("\n" + "=" * 60)
    print("RESULTADO DA INTEGRAÇÃO")
    print("=" * 60)

    print(f"Total de registros: {len(integrated):,}")
    print(f"Total de colunas: {len(integrated.columns)}")
    print(f"Inícios comuns às cinco escalas: {len(common_starts):,}")

    print("\nRegistros por escala:")

    for scale in SCALES:

        count = (
            integrated["scale"] == scale.upper()
        ).sum()

        print(f"{scale.upper():<8}{count:>12,}")

    print(f"\nArquivo salvo: {output_file}")
    print("\nINTEGRAÇÃO CONCLUÍDA.")


if __name__ == "__main__":
    main()