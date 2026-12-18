# Train FanMLP probabilistically without output repair

FanMLP has the fixed 34→16→132 contract. Direction uses Softmax and
Cross-Entropy; continuous targets use individual Pinball losses. Thirty-six
IS-only uncertainty weights use exp(-s)L+s, while checkpoint selection uses
the unweighted mean of normalized chronological-validation losses. Training
executes a fixed full epoch budget with no early stopping. Quantile crossings,
domain violations and calibration are measured OOS and are never corrected.

