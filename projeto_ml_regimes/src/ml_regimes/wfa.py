"""Run causal walk-forward reference forecasts on normalized synthetic market data."""

from __future__ import annotations

from collections import Counter
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import tomllib
from typing import Any

from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.preprocessing import StandardScaler

from ml_regimes.bootstrap import LOCAL_ARTIFACT_ROOT
from ml_regimes.ingestion import ingest_mt5_csv


HORIZONS = {
    "15m": timedelta(minutes=15),
    "30m": timedelta(minutes=30),
    "1h": timedelta(hours=1),
    "4h": timedelta(hours=4),
}
HORIZON_NAMES = (*HORIZONS, "D1", "W1")
ROLLING_IS_DATES = 21
OOS_DATES = 5
ANCHORED_IS_DATES = (21, 42, 63)
QUANTILES = (0.1, 0.5, 0.9)


class WfaError(ValueError):
    """Raised when a WFA configuration cannot produce causal folds."""


def run_wfa(config_path: Path) -> dict[str, Any]:
    """Emit frozen reference forecasts at deterministic WFA fold cutoffs."""
    config = _read_config(config_path)
    record = ingest_mt5_csv(config["input_path"], config["origin"])
    bars = record["market_data"]["bars"]
    dates = _trading_dates(bars)
    folds = _folds(dates, config["geometry"])
    if not folds:
        raise WfaError("input does not contain enough observed trading dates for one WFA fold")

    result_folds = [_run_fold(bars, dates, fold) for fold in folds]
    artifact = LOCAL_ARTIFACT_ROOT / "wfa" / f"{record['input_identity']['sha256']}-{config['geometry']}.json"
    result = {
        "status": "completed",
        "geometry": config["geometry"],
        "input_identity": record["input_identity"],
        "folds": result_folds,
        "artifact": {"record_path": str(artifact)},
    }
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def _read_config(config_path: Path) -> dict[str, Any]:
    """Read the small WFA declaration relative to its versioned TOML file."""
    path = config_path.resolve()
    try:
        content = tomllib.loads(path.read_text(encoding="utf-8"))
        run = content["run"]
        geometry = content["wfa"]["geometry"]
        input_path = (path.parent / run["input_path"]).resolve()
        origin = run["origin"]
    except (OSError, KeyError, TypeError, tomllib.TOMLDecodeError) as error:
        raise WfaError("configuration requires [run] input_path/origin and [wfa] geometry") from error
    if geometry not in {"rolling", "anchored"} or not isinstance(origin, str) or not origin:
        raise WfaError("geometry must be rolling or anchored and origin must be non-empty")
    return {"input_path": input_path, "origin": origin, "geometry": geometry}


def _trading_dates(bars: list[dict[str, Any]]) -> list[date]:
    """Return ordered UTC civil dates that actually contain market bars."""
    dates: list[date] = []
    for bar in bars:
        observed = datetime.fromisoformat(bar["timestamp"]).date()
        if not dates or observed != dates[-1]:
            dates.append(observed)
    return dates


def _folds(dates: list[date], geometry: str) -> list[dict[str, list[date]]]:
    """Produce non-overlapping OOS folds from observed trading dates only."""
    if geometry == "rolling":
        return [
            {"is": dates[start : start + ROLLING_IS_DATES], "oos": dates[start + ROLLING_IS_DATES : start + ROLLING_IS_DATES + OOS_DATES]}
            for start in range(0, len(dates) - ROLLING_IS_DATES - OOS_DATES + 1, OOS_DATES)
        ]

    folds: list[dict[str, list[date]]] = []
    cycle_start = 0
    while cycle_start < len(dates):
        for is_size in ANCHORED_IS_DATES:
            oos_start = cycle_start + is_size
            if oos_start + OOS_DATES > len(dates):
                return folds
            folds.append({"is": dates[cycle_start:oos_start], "oos": dates[oos_start : oos_start + OOS_DATES]})
        cycle_start += ANCHORED_IS_DATES[-1] + OOS_DATES
    return folds


def _run_fold(bars: list[dict[str, Any]], dates: list[date], fold: dict[str, list[date]]) -> dict[str, Any]:
    """Fit references only on realized IS labels and freeze one OOS forecast set."""
    cutoff_bar = next(bar for bar in reversed(bars) if _bar_date(bar) == fold["is"][-1])
    cutoff = datetime.fromisoformat(cutoff_bar["timestamp"])
    by_time = {bar["timestamp"]: bar for bar in bars}
    positions = {bar["timestamp"]: index for index, bar in enumerate(bars)}
    last_by_date = {_bar_date(bar): bar for bar in bars}
    training = {name: _training_samples(bars, by_time, positions, last_by_date, dates, fold["is"], cutoff, name) for name in HORIZON_NAMES}
    predictions: list[dict[str, Any]] = []
    supported_endpoints: dict[str, datetime] = {}
    rejections: list[dict[str, str]] = []
    for horizon, samples in training.items():
        if not samples:
            rejections.append({"horizon": horizon, "reason": "no_realized_is_targets"})
            continue
        endpoint = _supported_endpoint(cutoff, by_time, positions, last_by_date, dates, horizon)
        if endpoint is None:
            rejections.append({"horizon": horizon, "reason": "missing_or_gap_support"})
            continue
        if endpoint.date() > fold["oos"][-1]:
            rejections.append({"horizon": horizon, "reason": "outside_oos"})
            continue
        supported_endpoints[horizon] = endpoint
        predictions.extend(_frozen_predictions(horizon, cutoff, samples, endpoint, cutoff_bar["close"]))

    if not predictions:
        raise WfaError("fold has no supported horizon with realized IS targets and OOS support")
    associations = _associate_realized_targets(
        cutoff,
        cutoff_bar["close"],
        bars,
        by_time,
        positions,
        last_by_date,
        dates,
        supported_endpoints,
    )
    latest_target_end = max(sample["target_end"] for samples in training.values() for sample in samples)
    return {
        "cutoff": cutoff.isoformat(),
        "is": {"start": fold["is"][0].isoformat(), "end": fold["is"][-1].isoformat(), "trading_date_count": len(fold["is"])},
        "oos": {"start": fold["oos"][0].isoformat(), "end": fold["oos"][-1].isoformat(), "trading_date_count": len(fold["oos"])},
        "training": {"latest_target_end": latest_target_end, "sample_count_by_horizon": {name: len(samples) for name, samples in training.items()}},
        "predictions": predictions,
        "target_associations": associations,
        "rejections": rejections,
    }


def _training_samples(
    bars: list[dict[str, Any]],
    by_time: dict[str, dict[str, Any]],
    positions: dict[str, int],
    last_by_date: dict[date, dict[str, Any]],
    dates: list[date],
    is_dates: list[date],
    cutoff: datetime,
    horizon: str,
) -> list[dict[str, Any]]:
    """Return only historical origins whose complete target ends inside this fold's IS."""
    samples: list[dict[str, Any]] = []
    for bar in bars:
        origin = datetime.fromisoformat(bar["timestamp"])
        if _bar_date(bar) not in is_dates or origin >= cutoff:
            continue
        target = _target_from_origin(origin, bar["close"], bars, by_time, positions, last_by_date, dates, horizon)
        if target is not None and datetime.fromisoformat(target["target_end"]) <= cutoff:
            samples.append({"feature": bar["close"], **target})
    return samples


def _target_from_origin(
    origin: datetime,
    base: float,
    bars: list[dict[str, Any]],
    by_time: dict[str, dict[str, Any]],
    positions: dict[str, int],
    last_by_date: dict[date, dict[str, Any]],
    dates: list[date],
    horizon: str,
) -> dict[str, Any] | None:
    """Build one supported signed-displacement and direction target without crossing a gap."""
    end = _supported_endpoint(origin, by_time, positions, last_by_date, dates, horizon)
    if end is None:
        return None
    origin_index = positions[origin.isoformat()]
    end_index = positions[end.isoformat()]
    displacement = bars[end_index]["close"] - base
    return {"target_end": end.isoformat(), "direction": (displacement > 0) - (displacement < 0), "signed_displacement": displacement}


def _supported_endpoint(
    origin: datetime,
    by_time: dict[str, dict[str, Any]],
    positions: dict[str, int],
    last_by_date: dict[date, dict[str, Any]],
    dates: list[date],
    horizon: str,
) -> datetime | None:
    """Resolve endpoint support without reading the future target value."""
    if horizon in HORIZONS:
        candidate = origin + HORIZONS[horizon]
        end = candidate if candidate.isoformat() in by_time else None
    else:
        future_dates = [observed for observed in dates if observed > origin.date()]
        position = 0 if horizon == "D1" else 4
        end = datetime.fromisoformat(last_by_date[future_dates[position]]["timestamp"]) if len(future_dates) > position else None
    if end is None:
        return None
    expected_minutes = int((end - origin).total_seconds() / 60)
    return end if positions[end.isoformat()] - positions[origin.isoformat()] == expected_minutes else None


def _frozen_predictions(
    horizon: str,
    cutoff: datetime,
    samples: list[dict[str, Any]],
    endpoint: datetime,
    feature: float,
) -> list[dict[str, Any]]:
    """Fit empirical and regularized-linear references on IS-only samples, then freeze forecasts."""
    split = max(1, int(len(samples) * 0.8))
    fit_samples = samples[:split]
    calibration_samples = samples[split:]
    empirical = _empirical_prediction(fit_samples)
    linear = _linear_prediction(
        fit_samples,
        calibration_samples,
        feature,
    )
    base = {"origin": cutoff.isoformat(), "horizon": horizon, "status": "frozen", "target_end": endpoint.isoformat()}
    calibration_end = calibration_samples[-1]["target_end"] if calibration_samples else fit_samples[-1]["target_end"]
    return [{**base, "model": "empirical", **empirical}, {**base, "model": "linear", "calibration_latest_target_end": calibration_end, **linear}]


def _associate_realized_targets(
    cutoff: datetime,
    base: float,
    bars: list[dict[str, Any]],
    by_time: dict[str, dict[str, Any]],
    positions: dict[str, int],
    last_by_date: dict[date, dict[str, Any]],
    dates: list[date],
    supported_endpoints: dict[str, datetime],
) -> list[dict[str, Any]]:
    """Associate OOS labels only after every forecast record has been frozen."""
    associations: list[dict[str, Any]] = []
    for horizon in supported_endpoints:
        target = _target_from_origin(cutoff, base, bars, by_time, positions, last_by_date, dates, horizon)
        if target is None:
            raise WfaError("supported OOS endpoint became unavailable before target association")
        associations.append(
            {
                "origin": cutoff.isoformat(),
                "horizon": horizon,
                "status": "realized_after_freeze",
                **target,
            }
        )
    return associations


def _empirical_prediction(samples: list[dict[str, Any]]) -> dict[str, Any]:
    """Emit IS-only direction frequencies and median displacement without features."""
    directions = Counter(sample["direction"] for sample in samples)
    total = len(samples)
    displacements = [sample["signed_displacement"] for sample in samples]
    quantiles = {str(quantile): _quantile(displacements, quantile) for quantile in QUANTILES}
    return {
        "direction_probabilities": {str(direction): directions[direction] / total for direction in (-1, 0, 1)},
        "signed_displacement": quantiles["0.5"],
        "signed_displacement_quantiles": quantiles,
        "calibration_sample_count": 0,
    }


def _linear_prediction(
    fit_samples: list[dict[str, Any]],
    calibration_samples: list[dict[str, Any]],
    feature: float,
) -> dict[str, Any]:
    """Fit L2 logistic/Ridge on earlier IS rows and calibrate the point forecast on later IS rows."""
    features = [[sample["feature"]] for sample in fit_samples]
    scaler = StandardScaler().fit(features)
    transformed = scaler.transform(features)
    directions = [sample["direction"] for sample in fit_samples]
    direction = LogisticRegression(C=1.0, max_iter=200).fit(transformed, directions) if len(set(directions)) > 1 else None
    displacement = Ridge(alpha=1.0).fit(transformed, [sample["signed_displacement"] for sample in fit_samples])
    transformed_origin = scaler.transform([[feature]])
    probabilities = {str(direction_class): 0.0 for direction_class in (-1, 0, 1)}
    if direction is None:
        probabilities[str(directions[0])] = 1.0
    else:
        probabilities.update({str(value): float(probability) for value, probability in zip(direction.classes_, direction.predict_proba(transformed_origin)[0])})
    residuals = [0.0]
    if calibration_samples:
        calibration_features = scaler.transform([[sample["feature"]] for sample in calibration_samples])
        residuals = [sample["signed_displacement"] - predicted for sample, predicted in zip(calibration_samples, displacement.predict(calibration_features))]
    point = float(displacement.predict(transformed_origin)[0])
    quantiles = {str(quantile): point + _quantile(residuals, quantile) for quantile in QUANTILES}
    return {
        "direction_probabilities": probabilities,
        "signed_displacement": quantiles["0.5"],
        "signed_displacement_quantiles": quantiles,
        "calibration_sample_count": len(calibration_samples),
    }


def _quantile(values: list[float], probability: float) -> float:
    """Return a deterministic linear-interpolated quantile for one IS-only sample."""
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return float(ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower))


def _bar_date(bar: dict[str, Any]) -> date:
    """Read the UTC civil date carried by a normalized market bar."""
    return datetime.fromisoformat(bar["timestamp"]).date()
