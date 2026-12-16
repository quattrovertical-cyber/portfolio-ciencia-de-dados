# Evaluate new feature blocks by walk-forward ablation

Temporal context and tick-volume features are evaluated as four fixed input variants—50, 56, 51, and 57 features—on identical walk-forward folds and fold-cutoff forecasts. Baselines and FanMLP are retrained for every variant; only MLP input width changes, so an observed difference is attributable to the feature block rather than tuning or legacy results.
