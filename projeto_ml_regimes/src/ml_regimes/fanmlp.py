"""Small reexecutable six-head FanMLP used only by the synthetic WFA."""

from __future__ import annotations

import math
from typing import Any

from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler


HORIZONS = ("15m", "30m", "1h", "4h", "D1", "W1")
CONTINUOUS_TARGETS = ("signed_displacement", "amplitude", "upper_excursion", "lower_excursion", "directional_efficiency")
QUANTILES = (0.1, 0.5, 0.9)
SIGNED_QUANTILES = (0.05, 0.1, 0.25, 0.5, 0.75, 0.9, 0.95)
HEAD_WIDTH = 22
OUTPUT_COMPONENTS = len(HORIZONS) * HEAD_WIDTH


def frozen_prediction(samples: list[dict[str, Any]], origin_variants: dict[str, list[float]]) -> list[dict[str, Any]]:
    """Fit one 16-unit, 132-component MLP per fixed feature variant from IS only."""
    split = max(1, int(len(samples) * .8))
    fit_samples, calibration_samples = samples[:split], samples[split:]
    records: list[dict[str, Any]] = []
    for variant, origin in origin_variants.items():
        x_scaler = StandardScaler().fit([sample["features"][variant] for sample in fit_samples])
        y_scaler = StandardScaler().fit([sample["targets"] for sample in fit_samples])
        model = MLPRegressor(hidden_layer_sizes=(16,), max_iter=12, random_state=17, shuffle=False, batch_size=256, learning_rate_init=.001)
        model.fit(x_scaler.transform([sample["features"][variant] for sample in fit_samples]), y_scaler.transform([sample["targets"] for sample in fit_samples]))
        raw = y_scaler.inverse_transform(model.predict(x_scaler.transform([origin])))[0]
        records.extend(_records_from_output(variant, len(origin), raw, calibration_samples, x_scaler, y_scaler, model))
    return records


def target_vector(targets: dict[str, dict[str, Any]]) -> list[float]:
    """Encode six target heads as 3 direction + 7 displacement + 4x3 values."""
    values: list[float] = []
    for horizon in HORIZONS:
        target = targets[horizon]
        values.extend(float(target["direction"] == direction) for direction in (-1, 0, 1))
        values.extend(float(target["signed_displacement"]) for _ in SIGNED_QUANTILES)
        for name in ("amplitude", "directional_efficiency", "upper_excursion", "lower_excursion"):
            values.extend(float(target[name]) for _ in QUANTILES)
    return values


def _records_from_output(variant: str, width: int, output: Any, calibration: list[dict[str, Any]], x_scaler: StandardScaler, y_scaler: StandardScaler, model: MLPRegressor) -> list[dict[str, Any]]:
    """Decode each head into the established prediction record contract."""
    calibration_outputs = []
    if calibration:
        calibration_outputs = y_scaler.inverse_transform(model.predict(x_scaler.transform([sample["features"][variant] for sample in calibration])))
    records = []
    for head, horizon in enumerate(HORIZONS):
        start = head * HEAD_WIDTH
        direction = _softmax(output[start:start + 3])
        continuous = {"signed_displacement": _summary(output[start + 3:start + 10], SIGNED_QUANTILES)}
        cursor = start + 10
        for name in ("amplitude", "directional_efficiency", "upper_excursion", "lower_excursion"):
            continuous[name] = _summary(output[cursor:cursor + 3], QUANTILES)
            cursor += 3
        records.append({"model": "fanmlp", "feature_variant": variant, "feature_width": width, "output_component_count": OUTPUT_COMPONENTS, "horizon": horizon, "direction_probabilities": {str(value): probability for value, probability in zip((-1, 0, 1), direction)}, "continuous_targets": continuous, "calibration_sample_count": len(calibration)})
    return records


def _summary(values: Any, probabilities: tuple[float, ...]) -> dict[str, Any]:
    ordered = sorted(float(value) for value in values)
    quantiles = {str(probability): value for probability, value in zip(probabilities, ordered)}
    return {"point": quantiles["0.5"], "quantiles": quantiles}


def _softmax(values: Any) -> list[float]:
    maximum = max(float(value) for value in values)
    weights = [math.exp(float(value) - maximum) for value in values]
    total = sum(weights)
    return [weight / total for weight in weights]
