"""Run causal walk-forward reference forecasts on the synthetic market fixture."""

from __future__ import annotations

from collections import Counter
from dataclasses import dataclass
from datetime import date, datetime, timedelta
import json
from pathlib import Path
import tomllib
from typing import Any

from sklearn.linear_model import LogisticRegression, Ridge
from sklearn.ensemble import HistGradientBoostingClassifier, HistGradientBoostingRegressor
from sklearn.preprocessing import StandardScaler

from ml_regimes.bootstrap import LOCAL_ARTIFACT_ROOT
from ml_regimes.fanmlp import HORIZONS as FANMLP_HORIZONS, frozen_prediction as fanmlp_frozen_prediction, target_vector
from ml_regimes.features import feature_variants
from ml_regimes.ingestion import ingest_mt5_csv


HORIZONS = {"15m": timedelta(minutes=15), "30m": timedelta(minutes=30), "1h": timedelta(hours=1), "4h": timedelta(hours=4)}
HORIZON_NAMES = (*HORIZONS, "D1", "W1")
CONTINUOUS_TARGETS = ("signed_displacement", "amplitude", "upper_excursion", "lower_excursion", "directional_efficiency")
QUANTILES = (0.1, 0.5, 0.9)
ROLLING_IS_DATES = 21
OOS_DATES = 5
ANCHORED_IS_DATES = (21, 42, 63)


class WfaError(ValueError):
    """Raised when a synthetic WFA declaration cannot produce causal folds."""


@dataclass(frozen=True)
class MarketSeries:
    """Indexed normalized bars supporting causal target calculations in constant time."""

    bars: list[dict[str, Any]]
    dates: list[date]
    positions: dict[str, int]
    by_time: dict[str, dict[str, Any]]
    last_by_date: dict[date, dict[str, Any]]
    prefix_variation: list[float]
    maximums: list[list[float]]
    minimums: list[list[float]]
    logarithms: list[int]
    gaps: list[dict[str, str]]

    def endpoint(self, origin: datetime, horizon: str) -> datetime | None:
        """Return a supported endpoint only when every M1 point is present."""
        if horizon in HORIZONS:
            end = origin + HORIZONS[horizon]
            if end.isoformat() not in self.by_time:
                return None
        else:
            future_dates = [observed for observed in self.dates if observed > origin.date()]
            position = 0 if horizon == "D1" else 4
            if len(future_dates) <= position:
                return None
            end = datetime.fromisoformat(self.last_by_date[future_dates[position]]["timestamp"])
        expected_minutes = int((end - origin).total_seconds() / 60)
        return end if self.positions[end.isoformat()] - self.positions[origin.isoformat()] == expected_minutes else None

    def forecast_endpoint(self, cutoff: datetime, oos_dates: list[date], horizon: str) -> datetime:
        """Schedule an OOS endpoint without reading any future target value."""
        if horizon in HORIZONS:
            return cutoff + HORIZONS[horizon]
        selected = oos_dates[0] if horizon == "D1" else oos_dates[-1]
        return datetime.fromisoformat(self.last_by_date[selected]["timestamp"])

    def target(self, origin: datetime, base: float, horizon: str) -> dict[str, float | int | str] | None:
        """Build a complete target only after its endpoint is supported and realized."""
        end = self.endpoint(origin, horizon)
        if end is None:
            return None
        start_index = self.positions[origin.isoformat()]
        end_index = self.positions[end.isoformat()]
        displacement = self.bars[end_index]["close"] - base
        upper = self._range_maximum(start_index + 1, end_index + 1)
        lower = self._range_minimum(start_index + 1, end_index + 1)
        variation = self.prefix_variation[end_index] - self.prefix_variation[start_index]
        return {
            "target_end": end.isoformat(),
            "direction": (displacement > 0) - (displacement < 0),
            "signed_displacement": displacement,
            "amplitude": max(base, upper) - min(base, lower),
            "upper_excursion": upper - base,
            "lower_excursion": lower - base,
            "directional_efficiency": 0.0 if variation == 0 else abs(displacement) / variation,
        }

    def _range_maximum(self, start: int, end: int) -> float:
        length = end - start
        level = self.logarithms[length]
        width = 1 << level
        return max(self.maximums[level][start], self.maximums[level][end - width])

    def _range_minimum(self, start: int, end: int) -> float:
        length = end - start
        level = self.logarithms[length]
        width = 1 << level
        return min(self.minimums[level][start], self.minimums[level][end - width])


def run_wfa(config_path: Path) -> dict[str, Any]:
    """Emit and then associate causal WFA reference forecasts from synthetic input only."""
    config = _read_config(config_path)
    record = ingest_mt5_csv(config["input_path"], config["origin"])
    market = _market_series(record["market_data"]["bars"], record["market_data"]["gaps"])
    folds = _folds(market.dates, config["geometry"])
    if not folds:
        raise WfaError("input does not contain enough observed trading dates for one WFA fold")
    result_folds = [_rejected_fold(fold) if _fold_crosses_gap(market, fold) else _run_fold(market, fold) for fold in folds]
    artifact = LOCAL_ARTIFACT_ROOT / "wfa" / f"{record['input_identity']['sha256']}-{config['geometry']}.json"
    result = {"status": "completed", "geometry": config["geometry"], "input_identity": record["input_identity"], "folds": result_folds, "artifact": {"record_path": str(artifact)}}
    artifact.parent.mkdir(parents=True, exist_ok=True)
    artifact.write_text(json.dumps(result, indent=2, sort_keys=True) + "\n", encoding="utf-8")
    return result


def _read_config(config_path: Path) -> dict[str, Any]:
    """Read the Issue #5 synthetic-fixture declaration relative to its TOML file."""
    path = config_path.resolve()
    try:
        content = tomllib.loads(path.read_text(encoding="utf-8"))
        run = content["run"]
        geometry = content["wfa"]["geometry"]
        input_path = (path.parent / run["input_path"]).resolve()
        origin = run["origin"]
        fixture = run["fixture"]
    except (OSError, KeyError, TypeError, tomllib.TOMLDecodeError) as error:
        raise WfaError("configuration requires [run] fixture/input_path/origin and [wfa] geometry") from error
    if geometry not in {"rolling", "anchored"} or fixture != "synthetic-wfa/v1" or origin != "synthetic WFA fixture":
        raise WfaError("Issue #5 accepts only the declared synthetic WFA fixture and rolling or anchored geometry")
    return {"input_path": input_path, "origin": origin, "geometry": geometry}


def _market_series(bars: list[dict[str, Any]], gaps: list[dict[str, str]]) -> MarketSeries:
    """Index ordered UTC bars once so all target paths share the same contract."""
    dates: list[date] = []
    last_by_date: dict[date, dict[str, Any]] = {}
    for bar in bars:
        observed = datetime.fromisoformat(bar["timestamp"]).date()
        if not dates or observed != dates[-1]:
            dates.append(observed)
        last_by_date[observed] = bar
    closes = [bar["close"] for bar in bars]
    variation = [0.0]
    for previous, current in zip(closes, closes[1:]):
        variation.append(variation[-1] + abs(current - previous))
    highs = [bar["high"] for bar in bars]
    lows = [bar["low"] for bar in bars]
    maximums, minimums = [highs], [lows]
    width = 1
    while width * 2 <= len(bars):
        maximums.append([max(left, right) for left, right in zip(maximums[-1], maximums[-1][width:])])
        minimums.append([min(left, right) for left, right in zip(minimums[-1], minimums[-1][width:])])
        width *= 2
    logarithms = [0] * (len(bars) + 1)
    for value in range(2, len(logarithms)):
        logarithms[value] = logarithms[value // 2] + 1
    return MarketSeries(bars, dates, {bar["timestamp"]: index for index, bar in enumerate(bars)}, {bar["timestamp"]: bar for bar in bars}, last_by_date, variation, maximums, minimums, logarithms, gaps)


def _fold_crosses_gap(market: MarketSeries, fold: dict[str, list[date]]) -> bool:
    """Reject a fold when its declared IS/OOS interval contains an input gap."""
    first = next(bar for bar in market.bars if datetime.fromisoformat(bar["timestamp"]).date() == fold["is"][0])
    last = market.last_by_date[fold["oos"][-1]]
    start = datetime.fromisoformat(first["timestamp"])
    end = datetime.fromisoformat(last["timestamp"])
    return any(start < datetime.fromisoformat(gap["before"]) <= end for gap in market.gaps)


def _rejected_fold(fold: dict[str, list[date]]) -> dict[str, Any]:
    """Expose a known gap as a fold-level rejection without fitting a model."""
    return {"status": "rejected", "is": {"start": fold["is"][0].isoformat(), "end": fold["is"][-1].isoformat(), "trading_date_count": len(fold["is"])}, "oos": {"start": fold["oos"][0].isoformat(), "end": fold["oos"][-1].isoformat(), "trading_date_count": len(fold["oos"])}, "predictions": [], "target_associations": [], "rejections": [{"reason": "gap_in_fold"}]}


def _folds(dates: list[date], geometry: str) -> list[dict[str, list[date]]]:
    """Construct folds solely by UTC dates observed in the synthetic market."""
    if geometry == "rolling":
        return [{"is": dates[start:start + ROLLING_IS_DATES], "oos": dates[start + ROLLING_IS_DATES:start + ROLLING_IS_DATES + OOS_DATES]} for start in range(0, len(dates) - ROLLING_IS_DATES - OOS_DATES + 1, OOS_DATES)]
    folds: list[dict[str, list[date]]] = []
    cycle_start = 0
    while cycle_start < len(dates):
        for size in ANCHORED_IS_DATES:
            oos_start = cycle_start + size
            if oos_start + OOS_DATES > len(dates):
                return folds
            folds.append({"is": dates[cycle_start:oos_start], "oos": dates[oos_start:oos_start + OOS_DATES]})
        cycle_start += ANCHORED_IS_DATES[-1] + OOS_DATES
    return folds


def _run_fold(market: MarketSeries, fold: dict[str, list[date]]) -> dict[str, Any]:
    """Fit on realized IS, freeze all forecasts, then collect realized OOS targets."""
    cutoff_bar = market.last_by_date[fold["is"][-1]]
    cutoff = datetime.fromisoformat(cutoff_bar["timestamp"])
    training = {horizon: _training_samples(market, fold["is"], cutoff, horizon) for horizon in HORIZON_NAMES}
    predictions: list[dict[str, Any]] = []
    endpoints: dict[str, datetime] = {}
    rejections: list[dict[str, str]] = []
    for horizon, samples in training.items():
        if not samples:
            rejections.append({"horizon": horizon, "reason": "no_realized_is_targets"})
            continue
        endpoint = market.forecast_endpoint(cutoff, fold["oos"], horizon)
        endpoints[horizon] = endpoint
        predictions.extend(_frozen_predictions(horizon, cutoff, endpoint, cutoff_bar["close"], samples))
    fanmlp_samples = _fanmlp_training_samples(market, fold["is"], cutoff)
    origin_index = market.positions[cutoff.isoformat()]
    origin_variants = feature_variants(market.bars, origin_index)
    if fanmlp_samples and origin_variants:
        split = max(1, int(len(fanmlp_samples) * 0.8))
        calibration_end = fanmlp_samples[split:][-1]["latest_target_end"] if fanmlp_samples[split:] else fanmlp_samples[:split][-1]["latest_target_end"]
        for record in fanmlp_frozen_prediction(fanmlp_samples, origin_variants):
            horizon = record["horizon"]
            predictions.append({**record, "origin": cutoff.isoformat(), "target_end": endpoints[horizon].isoformat(), "status": "frozen", "calibration_latest_target_end": calibration_end})
    else:
        rejections.append({"model": "fanmlp", "reason": "no_feature_valid_realized_is_targets"})
    associations = _associate_targets(market, cutoff, cutoff_bar["close"], endpoints, rejections)
    latest = max(sample["target_end"] for samples in training.values() for sample in samples)
    return {"cutoff": cutoff.isoformat(), "is": {"start": fold["is"][0].isoformat(), "end": fold["is"][-1].isoformat(), "trading_date_count": len(fold["is"])}, "oos": {"start": fold["oos"][0].isoformat(), "end": fold["oos"][-1].isoformat(), "trading_date_count": len(fold["oos"])}, "training": {"latest_target_end": latest, "sample_count_by_horizon": {horizon: len(samples) for horizon, samples in training.items()}}, "predictions": predictions, "target_associations": associations, "rejections": rejections}


def _training_samples(market: MarketSeries, is_dates: list[date], cutoff: datetime, horizon: str) -> list[dict[str, Any]]:
    """Keep every IS origin whose complete target interval ends no later than cutoff."""
    samples = []
    for bar in market.bars:
        origin = datetime.fromisoformat(bar["timestamp"])
        if origin.date() not in is_dates or origin >= cutoff:
            continue
        target = market.target(origin, bar["close"], horizon)
        if target is not None and datetime.fromisoformat(str(target["target_end"])) <= cutoff:
            samples.append({"feature": bar["close"], **target})
    return samples


def _fanmlp_training_samples(market: MarketSeries, is_dates: list[date], cutoff: datetime) -> list[dict[str, Any]]:
    """Build only feature-valid IS rows whose six multitask targets are realized."""
    samples: list[dict[str, Any]] = []
    for index, bar in enumerate(market.bars):
        origin = datetime.fromisoformat(bar["timestamp"])
        if origin.date() not in is_dates or origin >= cutoff:
            continue
        targets = {horizon: market.target(origin, bar["close"], horizon) for horizon in FANMLP_HORIZONS}
        if any(target is None or datetime.fromisoformat(str(target["target_end"])) > cutoff for target in targets.values()):
            continue
        variants = feature_variants(market.bars, index)
        if variants is None:
            continue
        completed = {horizon: target for horizon, target in targets.items() if target is not None}
        samples.append({"features": variants, "targets": target_vector(completed), "latest_target_end": max(str(target["target_end"]) for target in completed.values())})
    return samples


def _frozen_predictions(horizon: str, cutoff: datetime, endpoint: datetime, feature: float, samples: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Freeze empirical, linear and boosting forecasts before OOS target collection."""
    split = max(1, int(len(samples) * 0.8))
    fit_samples, calibration_samples = samples[:split], samples[split:]
    base = {"origin": cutoff.isoformat(), "horizon": horizon, "target_end": endpoint.isoformat(), "status": "frozen"}
    calibration_end = calibration_samples[-1]["target_end"] if calibration_samples else fit_samples[-1]["target_end"]
    return [
        {**base, "model": "empirical", **_empirical_prediction(samples)},
        {**base, "model": "linear", "calibration_latest_target_end": calibration_end, **_linear_prediction(fit_samples, calibration_samples, feature)},
        {**base, "model": "boosting", "calibration_latest_target_end": calibration_end, **_boosting_prediction(fit_samples, calibration_samples, feature)},
    ]


def _empirical_prediction(samples: list[dict[str, Any]]) -> dict[str, Any]:
    """Use all eligible IS targets for unconditional probabilities and quantiles."""
    directions = Counter(sample["direction"] for sample in samples)
    return {"direction_probabilities": {str(value): directions[value] / len(samples) for value in (-1, 0, 1)}, "continuous_targets": _empirical_continuous(samples), "calibration_sample_count": 0}


def _empirical_continuous(samples: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """Summarize each continuous predictive target from the entire IS sample."""
    return {name: _target_summary([float(sample[name]) for sample in samples]) for name in CONTINUOUS_TARGETS}


def _linear_prediction(fit_samples: list[dict[str, Any]], calibration_samples: list[dict[str, Any]], feature: float) -> dict[str, Any]:
    """Fit L2 models on earlier IS and calibrate probabilities/residuals on later IS."""
    scaler = StandardScaler().fit([[sample["feature"]] for sample in fit_samples])
    fit_features = scaler.transform([[sample["feature"]] for sample in fit_samples])
    origin_feature = scaler.transform([[feature]])
    directions = [sample["direction"] for sample in fit_samples]
    probabilities = _calibrated_probabilities(directions, fit_features, calibration_samples, scaler, origin_feature)
    ridge = Ridge(alpha=1.0).fit(fit_features, [[sample[name] for name in CONTINUOUS_TARGETS] for sample in fit_samples])
    point = ridge.predict(origin_feature)[0]
    residuals = {name: [0.0] for name in CONTINUOUS_TARGETS}
    if calibration_samples:
        calibration_features = scaler.transform([[sample["feature"]] for sample in calibration_samples])
        for sample, predicted in zip(calibration_samples, ridge.predict(calibration_features)):
            for index, name in enumerate(CONTINUOUS_TARGETS):
                residuals[name].append(float(sample[name]) - float(predicted[index]))
    continuous = {name: _target_summary([float(point[index]) + residual for residual in residuals[name]]) for index, name in enumerate(CONTINUOUS_TARGETS)}
    return {"direction_probabilities": probabilities, "continuous_targets": continuous, "calibration_sample_count": len(calibration_samples)}


def _boosting_prediction(fit_samples: list[dict[str, Any]], calibration_samples: list[dict[str, Any]], feature: float) -> dict[str, Any]:
    """Fit bounded histogram boosting and calibrate each continuous target by past residuals."""
    features = [[sample["feature"]] for sample in fit_samples]
    directions = [sample["direction"] for sample in fit_samples]
    probabilities = {str(value): 0.0 for value in (-1, 0, 1)}
    if len(set(directions)) == 1:
        probabilities[str(directions[0])] = 1.0
    else:
        classifier = HistGradientBoostingClassifier(max_iter=40, max_leaf_nodes=8, l2_regularization=1.0).fit(features, directions)
        probabilities.update({str(value): float(probability) for value, probability in zip(classifier.classes_, classifier.predict_proba([[feature]])[0])})
    continuous: dict[str, dict[str, Any]] = {}
    for name in CONTINUOUS_TARGETS:
        regressor = HistGradientBoostingRegressor(max_iter=40, max_leaf_nodes=8, l2_regularization=1.0).fit(features, [sample[name] for sample in fit_samples])
        point = float(regressor.predict([[feature]])[0])
        residuals = [0.0]
        if calibration_samples:
            calibration_features = [[sample["feature"]] for sample in calibration_samples]
            residuals += [float(sample[name]) - float(predicted) for sample, predicted in zip(calibration_samples, regressor.predict(calibration_features))]
        continuous[name] = _target_summary([point + residual for residual in residuals])
    return {"direction_probabilities": probabilities, "continuous_targets": continuous, "calibration_sample_count": len(calibration_samples)}


def _calibrated_probabilities(directions: list[int], features: Any, calibration: list[dict[str, Any]], scaler: StandardScaler, origin_feature: Any) -> dict[str, float]:
    """Apply a chronological frequency correction to L2 logistic probabilities."""
    probabilities = {str(value): 0.0 for value in (-1, 0, 1)}
    if len(set(directions)) == 1:
        probabilities[str(directions[0])] = 1.0
        return probabilities
    classifier = LogisticRegression(C=1.0, max_iter=200).fit(features, directions)
    raw_origin = {value: float(probability) for value, probability in zip(classifier.classes_, classifier.predict_proba(origin_feature)[0])}
    if not calibration:
        probabilities.update({str(value): raw_origin.get(value, 0.0) for value in (-1, 0, 1)})
        return probabilities
    calibration_features = scaler.transform([[sample["feature"]] for sample in calibration])
    raw_calibration = classifier.predict_proba(calibration_features)
    weights: dict[int, float] = {}
    for index, value in enumerate(classifier.classes_):
        observed = sum(sample["direction"] == value for sample in calibration) / len(calibration)
        expected = sum(row[index] for row in raw_calibration) / len(calibration)
        weights[int(value)] = observed / expected if expected else 0.0
    adjusted = {value: raw_origin.get(value, 0.0) * weights.get(value, 0.0) for value in (-1, 0, 1)}
    total = sum(adjusted.values())
    probabilities.update({str(value): adjusted[value] / total if total else raw_origin.get(value, 0.0) for value in (-1, 0, 1)})
    return probabilities


def _associate_targets(market: MarketSeries, cutoff: datetime, base: float, endpoints: dict[str, datetime], rejections: list[dict[str, str]]) -> list[dict[str, Any]]:
    """Collect realized targets only after all forecast records have been frozen."""
    associations = []
    for horizon, endpoint in endpoints.items():
        target = market.target(cutoff, base, horizon)
        if target is None or target["target_end"] != endpoint.isoformat():
            rejections.append({"horizon": horizon, "reason": "missing_or_gap_support"})
            continue
        associations.append({"origin": cutoff.isoformat(), "horizon": horizon, "status": "realized_after_freeze", **target})
    return associations


def _target_summary(values: list[float]) -> dict[str, Any]:
    """Return median point forecast and deterministic quantiles for one target."""
    quantiles = {str(probability): _quantile(values, probability) for probability in QUANTILES}
    return {"point": quantiles["0.5"], "quantiles": quantiles}


def _quantile(values: list[float], probability: float) -> float:
    """Calculate a deterministic linearly interpolated quantile."""
    ordered = sorted(values)
    position = (len(ordered) - 1) * probability
    lower = int(position)
    upper = min(lower + 1, len(ordered) - 1)
    return float(ordered[lower] + (ordered[upper] - ordered[lower]) * (position - lower))
