# Título:       Statistical Candles M5 Determinísticos
# -----------------------------------------------------------------------------
# Objetivo:     Materializa as 28 features de ticks sobre a grade temporal M5
#               dos candles brutos, preservando auditoria de baixa atividade.
# Versão Atual: 1.0.0
# Revisão:      consultar o histórico Git do repositório.
# -----------------------------------------------------------------------------
# Histórico de Versões:
# - v1.0.0: Implementa o contrato A2 de Statistical Candles M5.
# -----------------------------------------------------------------------------

"""Materialize deterministic A2 Statistical Candles from Tickmill Parquet."""

from __future__ import annotations

from collections.abc import Iterator
from dataclasses import dataclass
from datetime import datetime, timedelta
import math
from pathlib import Path
from typing import Any

import pyarrow as pa
import pyarrow.parquet as pq

from ml_regimes.investigation import InputConfig, InvestigationError
from ml_regimes.tickmill_parquet import (
    RAW_M5_COLUMNS,
    TICK_COLUMNS,
    normalize_tickmill_timestamp,
    parquet_files,
    validate_schema,
)


FEATURE_COLUMNS = (
    "price_q05",
    "price_q25",
    "price_q50",
    "price_q75",
    "price_q95",
    "price_iqr",
    "price_bowley",
    "delta_q05",
    "delta_q25",
    "delta_q50",
    "delta_q75",
    "delta_q95",
    "delta_iqr",
    "delta_std",
    "amplitude",
    "body_signed",
    "close_position",
    "upper_wick",
    "lower_wick",
    "path_length",
    "directional_efficiency",
    "positive_fraction",
    "negative_fraction",
    "alternation_rate",
    "intensity_change",
    "abs_delta_std",
    "tick_intensity",
    "spread_median",
)
AUDIT_COLUMNS = (
    "interval_start",
    "tick_count",
    "valid_bid_count",
    "valid_spread_pair_count",
    "feature_valid",
    "feature_invalid_reason",
    "low_activity_case",
)
M5_DURATION = timedelta(minutes=5)


@dataclass(frozen=True)
class Tick:
    """One raw tick retaining optional Bid and Ask observations."""

    timestamp: datetime
    bid: float | None
    ask: float | None


def materialize_statistical_candles(
    ticks: InputConfig,
    raw_m5: InputConfig,
    output_root: Path,
) -> list[Path]:
    """Write one deterministic M5 Parquet partition for each observed month."""
    ensure_tickmill_sources(ticks, raw_m5)
    tick_iterator = iter_tick_records(ticks.path)
    current_tick = next(tick_iterator, None)
    partitions: dict[str, list[dict[str, Any]]] = {}

    for interval_start in iter_raw_m5_intervals(raw_m5.path):
        interval_end = interval_start + M5_DURATION
        interval_ticks: list[Tick] = []
        while (
            current_tick is not None
            and current_tick.timestamp < interval_start
        ):
            current_tick = next(tick_iterator, None)
        while (
            current_tick is not None
            and current_tick.timestamp < interval_end
        ):
            interval_ticks.append(current_tick)
            current_tick = next(tick_iterator, None)

        row = calculate_statistical_candle(interval_start, interval_ticks)
        partition = interval_start.strftime("%Y-%m")
        partitions.setdefault(partition, []).append(row)

    output_directory = output_root / "statistical-candles" / "m5"
    output_directory.mkdir(parents=True, exist_ok=True)
    paths: list[Path] = []
    for partition, rows in sorted(partitions.items()):
        path = output_directory / f"US500_statistical_m5_{partition}.parquet"
        pq.write_table(rows_to_table(rows), path, compression="zstd")
        paths.append(path)
    return paths


def ensure_tickmill_sources(ticks: InputConfig, raw_m5: InputConfig) -> None:
    """Reject an unsupported adapter before reading physical source columns."""
    if (
        ticks.adapter != "tickmill-parquet"
        or raw_m5.adapter != "tickmill-parquet"
    ):
        raise InvestigationError(
            "Statistical Candles require tickmill-parquet for both inputs"
        )


def iter_tick_records(path: Path) -> Iterator[Tick]:
    """Yield all ticks in source order, retaining ties and null quotes."""
    for file_path in parquet_files(path):
        parquet = pq.ParquetFile(file_path)
        validate_schema(parquet.schema_arrow, TICK_COLUMNS, "ticks", file_path)
        for batch in parquet.iter_batches(
            batch_size=65_536,
            columns=TICK_COLUMNS,
        ):
            dates = batch.column(0)
            times = batch.column(1)
            bids = batch.column(2)
            asks = batch.column(3)
            for date_value, time_value, bid_value, ask_value in zip(
                dates,
                times,
                bids,
                asks,
            ):
                yield Tick(
                    timestamp=normalize_tickmill_timestamp(
                        date_value.as_py(),
                        time_value.as_py(),
                    ),
                    bid=quote_value(bid_value.as_py()),
                    ask=quote_value(ask_value.as_py()),
                )


def iter_raw_m5_intervals(path: Path) -> Iterator[datetime]:
    """Yield canonical raw-M5 keys; raw candles alone define the grid."""
    for file_path in parquet_files(path):
        parquet = pq.ParquetFile(file_path)
        validate_schema(
            parquet.schema_arrow,
            RAW_M5_COLUMNS,
            "raw_m5",
            file_path,
        )
        for batch in parquet.iter_batches(
            batch_size=65_536,
            columns=["<DATE>", "<TIME>"],
        ):
            for date_value, time_value in zip(
                batch.column(0),
                batch.column(1),
            ):
                yield normalize_tickmill_timestamp(
                    date_value.as_py(),
                    time_value.as_py(),
                )


def quote_value(value: Any) -> float | None:
    """Return one finite quote, preserving absent observations."""
    if value is None:
        return None
    quote = float(value)
    return quote if math.isfinite(quote) else None


def calculate_statistical_candle(
    interval_start: datetime,
    ticks: list[Tick],
) -> dict[str, Any]:
    """Calculate the fixed 28-feature contract for one raw M5 interval."""
    bids = [tick for tick in ticks if tick.bid is not None]
    tick_count = len(ticks)
    valid_bid_count = len(bids)
    if not bids:
        return zero_flow_row(interval_start, tick_count)

    opening = bids[0].bid
    if opening is None or opening == 0.0:
        return invalid_bid_row(interval_start, tick_count, valid_bid_count)

    prices = [10_000.0 * (tick.bid / opening - 1.0) for tick in bids]
    deltas = [later - earlier for earlier, later in zip(prices, prices[1:])]
    spread_values = [
        10_000.0 * (tick.ask - tick.bid) / opening
        for tick in ticks
        if tick.bid is not None and tick.ask is not None
    ]
    features = calculated_features(
        interval_start,
        tick_count,
        bids,
        prices,
        deltas,
        spread_values,
    )
    values = list(features.values())
    valid = all(math.isfinite(value) for value in values)
    return {
        "interval_start": interval_start.isoformat(),
        **features,
        "tick_count": tick_count,
        "valid_bid_count": valid_bid_count,
        "valid_spread_pair_count": len(spread_values),
        "feature_valid": valid,
        "feature_invalid_reason": None if valid else "non_finite_feature",
        "low_activity_case": low_activity_case(tick_count),
    }


def zero_flow_row(interval_start: datetime, tick_count: int) -> dict[str, Any]:
    """Represent absent Bid support while retaining observed tick intensity."""
    features = {column: 0.0 for column in FEATURE_COLUMNS}
    features["tick_intensity"] = math.log1p(tick_count / 300.0)
    return {
        "interval_start": interval_start.isoformat(),
        **features,
        "tick_count": tick_count,
        "valid_bid_count": 0,
        "valid_spread_pair_count": 0,
        "feature_valid": True,
        "feature_invalid_reason": None,
        "low_activity_case": low_activity_case(tick_count),
    }


def invalid_bid_row(
    interval_start: datetime,
    tick_count: int,
    valid_bid_count: int,
) -> dict[str, Any]:
    """Preserve a mathematically impossible price normalization for audit."""
    features = {column: 0.0 for column in FEATURE_COLUMNS}
    features["tick_intensity"] = math.log1p(tick_count / 300.0)
    return {
        "interval_start": interval_start.isoformat(),
        **features,
        "tick_count": tick_count,
        "valid_bid_count": valid_bid_count,
        "valid_spread_pair_count": 0,
        "feature_valid": False,
        "feature_invalid_reason": "zero_opening_bid",
        "low_activity_case": low_activity_case(tick_count),
    }


def calculated_features(
    interval_start: datetime,
    tick_count: int,
    bids: list[Tick],
    prices: list[float],
    deltas: list[float],
    spread_values: list[float],
) -> dict[str, float]:
    """Calculate supported statistics without epsilon or later correction."""
    price_quantiles = quantiles(prices)
    delta_quantiles = quantiles(deltas) if deltas else [0.0] * 5
    price_iqr = price_quantiles[3] - price_quantiles[1]
    delta_iqr = delta_quantiles[3] - delta_quantiles[1]
    maximum = max(prices)
    minimum = min(prices)
    close = prices[-1]
    amplitude = maximum - minimum
    path_length = sum(abs(delta) for delta in deltas)
    positive = sum(delta > 0.0 for delta in deltas)
    negative = sum(delta < 0.0 for delta in deltas)
    midpoint = interval_start + M5_DURATION / 2
    first_half = [
        abs(delta)
        for tick, delta in zip(bids[1:], deltas)
        if tick.timestamp < midpoint
    ]
    second_half = [
        abs(delta)
        for tick, delta in zip(bids[1:], deltas)
        if tick.timestamp >= midpoint
    ]
    intensity_change = (
        mean(second_half) - mean(first_half)
        if first_half and second_half
        else 0.0
    )
    return {
        "price_q05": price_quantiles[0],
        "price_q25": price_quantiles[1],
        "price_q50": price_quantiles[2],
        "price_q75": price_quantiles[3],
        "price_q95": price_quantiles[4],
        "price_iqr": price_iqr,
        "price_bowley": bowley(price_quantiles, price_iqr),
        "delta_q05": delta_quantiles[0],
        "delta_q25": delta_quantiles[1],
        "delta_q50": delta_quantiles[2],
        "delta_q75": delta_quantiles[3],
        "delta_q95": delta_quantiles[4],
        "delta_iqr": delta_iqr,
        "delta_std": population_std(deltas),
        "amplitude": amplitude,
        "body_signed": close,
        "close_position": (
            0.5 if amplitude == 0.0 else (close - minimum) / amplitude
        ),
        "upper_wick": maximum - max(0.0, close),
        "lower_wick": min(0.0, close) - minimum,
        "path_length": path_length,
        "directional_efficiency": (
            abs(close) / path_length if path_length > 0.0 else 0.0
        ),
        "positive_fraction": positive / len(deltas) if deltas else 0.0,
        "negative_fraction": negative / len(deltas) if deltas else 0.0,
        "alternation_rate": alternation_rate(deltas),
        "intensity_change": intensity_change,
        "abs_delta_std": population_std([abs(delta) for delta in deltas]),
        "tick_intensity": math.log1p(tick_count / 300.0),
        "spread_median": (
            quantile(spread_values, 0.5) if spread_values else 0.0
        ),
    }


def quantiles(values: list[float]) -> list[float]:
    """Return exact empirical quantiles using the published linear index."""
    probabilities = (0.05, 0.25, 0.5, 0.75, 0.95)
    return [quantile(values, probability) for probability in probabilities]


def quantile(values: list[float], probability: float) -> float:
    """Interpolate a finite sample at index ``(n - 1) * probability``."""
    ordered = sorted(values)
    if not ordered:
        return 0.0
    index = (len(ordered) - 1) * probability
    lower = math.floor(index)
    upper = math.ceil(index)
    if lower == upper:
        return ordered[lower]
    fraction = index - lower
    return ordered[lower] + fraction * (ordered[upper] - ordered[lower])


def bowley(quantile_values: list[float], interquartile_range: float) -> float:
    """Return Bowley skewness, conventionally zero for a zero IQR."""
    if interquartile_range == 0.0:
        return 0.0
    return (
        quantile_values[3] + quantile_values[1] - 2.0 * quantile_values[2]
    ) / interquartile_range


def population_std(values: list[float]) -> float:
    """Return population standard deviation or conventional zero."""
    if not values:
        return 0.0
    average = mean(values)
    return math.sqrt(mean([(value - average) ** 2 for value in values]))


def mean(values: list[float]) -> float:
    """Return a non-empty arithmetic mean used only by supported statistics."""
    return sum(values) / len(values)


def alternation_rate(deltas: list[float]) -> float:
    """Measure sign changes after excluding zero movements."""
    signs = [1 if delta > 0.0 else -1 for delta in deltas if delta != 0.0]
    if len(signs) < 2:
        return 0.0
    changes = sum(left != right for left, right in zip(signs, signs[1:]))
    return changes / (len(signs) - 1)


def low_activity_case(tick_count: int) -> str:
    """Expose contractual low-activity categories as audit information."""
    if tick_count in (0, 1, 2):
        return f"n{tick_count}"
    return "regular"


def rows_to_table(rows: list[dict[str, Any]]) -> pa.Table:
    """Build a stable Parquet schema separating features from audit fields."""
    schema = pa.schema(
        [pa.field("interval_start", pa.string())]
        + [pa.field(column, pa.float64()) for column in FEATURE_COLUMNS]
        + [
            pa.field("tick_count", pa.int64()),
            pa.field("valid_bid_count", pa.int64()),
            pa.field("valid_spread_pair_count", pa.int64()),
            pa.field("feature_valid", pa.bool_()),
            pa.field("feature_invalid_reason", pa.string()),
            pa.field("low_activity_case", pa.string()),
        ]
    )
    return pa.Table.from_pylist(rows, schema=schema)
