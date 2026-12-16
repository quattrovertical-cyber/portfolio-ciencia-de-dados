# Count walk-forward windows by observed trading dates

Walk-forward geometry counts UTC civil dates containing at least one input bar: five dates for a week, 21 for a month, and 21/42/63 for the anchored cycle. It does not reconstruct broker sessions or require a fixed intraday bar count, while individual feature and target supports still reject unavailable bars explicitly.
