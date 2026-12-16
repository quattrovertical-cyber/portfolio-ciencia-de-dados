# Normalize the market-data contract to UTC

All data adapters normalize US500 M1 timestamps to UTC and enforce strictly ordered bars with explicit gaps. Observation windows, predictive targets, and walk-forward folds may not cross a gap, giving every supported provider the same temporal semantics.
