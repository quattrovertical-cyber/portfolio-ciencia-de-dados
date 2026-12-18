# Preserve exact tick distributions and deterministic low activity

Statistical Candle quantiles are calculated from the complete tick distribution
within each M5 interval using exact empirical interpolation. The pipeline keeps
all M5 grid records, including N=0, N=1 and N=2 observations, and applies the
published feature-specific conventions instead of arbitrary minimum-activity
filters or epsilon. Audit fields identify coverage and conventional zeros
without becoming model features.

