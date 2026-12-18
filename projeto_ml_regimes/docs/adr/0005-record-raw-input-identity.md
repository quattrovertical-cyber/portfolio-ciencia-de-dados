# Record the identity of every raw input

Each investigation records, independently, the local tick input and raw-M5
candle input: origin, adapter, interval, schema, row count and hash. This
permits a run to be identified and repeated despite provider changes, without
committing local market data or creating a general-purpose manifest system.

