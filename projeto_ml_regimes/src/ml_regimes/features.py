"""Causal 50-feature US500 M1 representation and approved ablations."""

from __future__ import annotations

from datetime import datetime
import math
from statistics import fmean, median
from typing import Any


BASE_FEATURE_NAMES = tuple(
    f"{series}_{statistic}"
    for series in ("close", "delta")
    for statistic in ("mean", "median", "std", "min", "max", "q05", "q25", "q50", "q75", "q95", "skewness", "excess_kurtosis")
) + (
    "amplitude_total", "amplitude_positive", "amplitude_negative", "body_signed", "body_absolute", "close_position", "body_range_ratio", "upper_wick", "lower_wick", "net_displacement", "path_length", "directional_efficiency", "positive_moves", "negative_moves", "zero_moves", "alternations", "max_positive_move", "max_negative_move", "max_positive_run", "max_negative_run", "mean_abs_acceleration", "std_acceleration", "max_acceleration", "min_acceleration", "intensity_change", "std_abs_delta",
)
LOOKBACK_BARS = 15


def feature_variants(bars: list[dict[str, Any]], index: int) -> dict[str, list[float]] | None:
    """Return the four fixed causal variants for an origin, or None without M15 support."""
    base = base_features(bars, index)
    if base is None:
        return None
    timestamp = datetime.fromisoformat(bars[index]["timestamp"])
    temporal = _temporal_context(timestamp)
    volume = math.log1p(float(bars[index]["tick_volume"]))
    return {
        "base_50": base,
        "volume_51": [*base, volume],
        "temporal_56": [*base, *temporal],
        "temporal_volume_57": [*base, *temporal, volume],
    }


def base_features(bars: list[dict[str, Any]], index: int) -> list[float] | None:
    """Calculate the preserved 50 M15 features using only bars ending at the origin.

    Close and delta boxplot fields use deterministic linearly interpolated
    5/25/50/75/95 percentiles. No forward bar participates in the window.
    """
    start = index - LOOKBACK_BARS + 1
    if start < 0:
        return None
    window = bars[start:index + 1]
    times = [datetime.fromisoformat(bar["timestamp"]) for bar in window]
    if any((later - earlier).total_seconds() != 60 for earlier, later in zip(times, times[1:])):
        return None
    closes = [float(bar["close"]) for bar in window]
    deltas = [later - earlier for earlier, later in zip(closes, closes[1:])]
    if not deltas:
        return None
    values = [*_distribution(closes), *_distribution(deltas)]
    high = max(float(bar["high"]) for bar in window)
    low = min(float(bar["low"]) for bar in window)
    total_range = high - low
    first, last = closes[0], closes[-1]
    last_bar = window[-1]
    body_signed = float(last_bar["close"]) - float(last_bar["open"])
    body_absolute = abs(body_signed)
    positive = [value for value in deltas if value > 0]
    negative = [value for value in deltas if value < 0]
    accelerations = [later - earlier for earlier, later in zip(deltas, deltas[1:])]
    path_length = sum(abs(value) for value in deltas)
    values.extend((
        total_range,
        sum(positive),
        abs(sum(negative)),
        body_signed,
        body_absolute,
        0.0 if total_range == 0 else (last - low) / total_range,
        0.0 if total_range == 0 else body_absolute / total_range,
        high - max(float(last_bar["open"]), float(last_bar["close"])),
        min(float(last_bar["open"]), float(last_bar["close"])) - low,
        last - first,
        path_length,
        0.0 if path_length == 0 else abs(last - first) / path_length,
        float(len(positive)),
        float(len(negative)),
        float(sum(value == 0 for value in deltas)),
        float(sum((earlier > 0) != (later > 0) for earlier, later in zip(deltas, deltas[1:]) if earlier != 0 and later != 0)),
        max(positive, default=0.0),
        min(negative, default=0.0),
        float(_longest_run(deltas, positive=True)),
        float(_longest_run(deltas, positive=False)),
        fmean(abs(value) for value in accelerations) if accelerations else 0.0,
        _standard_deviation(accelerations),
        max(accelerations, default=0.0),
        min(accelerations, default=0.0),
        abs(deltas[-1]) - abs(deltas[0]),
        _standard_deviation([abs(value) for value in deltas]),
    ))
    return values if len(values) == len(BASE_FEATURE_NAMES) and all(math.isfinite(value) for value in values) else None


def _distribution(values: list[float]) -> list[float]:
    """Return the 12 preserved descriptive fields, including boxplot quantiles."""
    average = fmean(values)
    deviation = _standard_deviation(values)
    if deviation == 0:
        skewness = excess_kurtosis = 0.0
    else:
        skewness = fmean((value - average) ** 3 for value in values) / deviation ** 3
        excess_kurtosis = fmean((value - average) ** 4 for value in values) / deviation ** 4 - 3.0
    return [average, median(values), deviation, min(values), max(values), *(_quantile(values, q) for q in (.05, .25, .5, .75, .95)), skewness, excess_kurtosis]


def _quantile(values: list[float], probability: float) -> float:
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower)


def _standard_deviation(values: list[float]) -> float:
    return math.sqrt(fmean((value - fmean(values)) ** 2 for value in values)) if values else 0.0


def _longest_run(values: list[float], *, positive: bool) -> int:
    best = current = 0
    for value in values:
        if (value > 0) == positive and value != 0:
            current += 1
            best = max(best, current)
        else:
            current = 0
    return best


def _temporal_context(timestamp: datetime) -> list[float]:
    minute = timestamp.hour * 60 + timestamp.minute
    return [math.sin(2 * math.pi * minute / 1440), math.cos(2 * math.pi * minute / 1440), math.sin(2 * math.pi * timestamp.weekday() / 7), math.cos(2 * math.pi * timestamp.weekday() / 7), math.sin(2 * math.pi * (timestamp.month - 1) / 12), math.cos(2 * math.pi * (timestamp.month - 1) / 12)]
