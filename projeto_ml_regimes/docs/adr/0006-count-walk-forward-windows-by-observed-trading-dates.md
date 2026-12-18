# Count walk-forward windows by observed trading dates

Walk-forward geometry counts UTC civil dates containing at least one raw M5
candle: five dates for a week, 21 for a month, and 21/42/63 for the anchored
cycle. It neither reconstructs broker sessions nor requires a fixed intraday
bar count. Raw M5 intervals govern target availability; Statistical Candle
feature validity remains independently explicit.

