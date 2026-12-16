# Predictive Market Modeling

This context rebuilds a reproducible pipeline for multihorizon prediction of US500 market behavior. It retains the technical problem of the legacy project without reusing its results or artifacts.

## Language

**Multihorizon predictive problem**:
The prediction of defined future US500 behavior across multiple horizons from information available at a WFA fold cutoff.
_Avoid_: regime classification, trading strategy

**Deterministic dataset generation**:
The production of a dataset whose relevant outputs are identical when its input data and configuration are identical.
_Avoid_: best-effort generation

**Reexecutable training**:
Model training that can be run again from the same declared inputs and configuration, even when its numeric outputs cannot practically be guaranteed identical across environments.
_Avoid_: deterministic training

**WFA fold cutoff**:
The boundary between a fold's in-sample training history and its future out-of-sample evaluation period.
_Avoid_: observation window

**Forecast horizon**:
One future interval measured from a **WFA fold cutoff**: 15m, 30m, 1h, 4h, D1, or W1.
_Avoid_: holding period, feature lookback

**Predictive target**:
One defined future behavior of US500 at a **forecast horizon**: direction, signed displacement, total amplitude, upper excursion, lower excursion, or directional efficiency.
_Avoid_: trading signal, profit target

**Training-target eligibility**:
A historical sample is eligible for a fold's IS training set only when its complete target interval is realized at or before that fold's **WFA fold cutoff**. An origin whose target crosses the cutoff is not a training sample for that fold.
_Avoid_: training on partially realized target, target leakage

**Reference model**:
A deliberately simple model trained and evaluated on the same fold as the FanMLP, used to contextualize predictive quality without reusing prior results.
_Avoid_: historical benchmark result

**Walk-forward analysis**:
Chronological validation performed after functional model training, which re-fits each model only on the past portion of a fold and collects predictions for its later out-of-sample portion.
_Avoid_: random split, static test set

**Feature-valid observation**:
An input derived exclusively from a fold's IS history for which every defined feature is finite and usable by a model, with any generation failure made explicit at its origin.
_Avoid_: model-filtered row

**Investigation run**:
A configured execution that produces observable metrics and compact evidence answering a defined predictive question.
_Avoid_: scientific campaign

**Input identity**:
The recorded origin, adapter, interval, schema, row count, and hash that identify the local raw market input of an **investigation run**.
_Avoid_: unversioned data download

**Market-data contract**:
The provider-independent requirements for US500 M1 input: UTC timestamps, ordered OHLC bars, and explicit gap boundaries. Volume and spread may be retained as non-model metadata.
_Avoid_: provider format

**US500**:
The project’s canonical identifier for the market instrument under prediction; each data provider maps it to its own symbol in the adapter configuration.
_Avoid_: provider symbol

**Investigation interval**:
The explicitly configured start and end of raw US500 data included in an **investigation run**.
_Avoid_: hard-coded study period

**Trading date**:
A UTC civil date containing at least one US500 input bar. Walk-forward windows count **trading dates**, not calendar weekends, session hours, or expected intraday bar counts.
_Avoid_: broker session

**Temporal context block**:
Six UTC cyclical features encoding the observation's minute of day, day of week, and month, each as sine and cosine values.
_Avoid_: absolute date, time index

**Relative tick-volume feature**:
A logarithmically scaled tick-volume feature derived exclusively from a fold's IS history. Its scale is learned only by the model transformation fitted in-sample.
_Avoid_: multi-day volume reference, raw tick volume
