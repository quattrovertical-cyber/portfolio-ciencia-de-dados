# Use independent contracts for ticks and raw M5 candles

The pipeline accepts two provider-independent local contracts for US500:
chronologically ordered ticks and ordered raw M5 OHLC candles. Ticks are the
authority for Statistical Candle features; raw M5 candles are the authority for
the temporal grid and predictive targets. Neither base reconstructs or
corrects the other. Provider naming and physical schemas are adapter concerns,
while identities, timestamps, ordering and coverage remain auditable.

