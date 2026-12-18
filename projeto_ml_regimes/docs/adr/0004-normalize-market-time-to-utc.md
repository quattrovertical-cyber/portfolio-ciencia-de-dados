# Normalize market time to UTC

All tick and raw-M5 adapters normalize US500 timestamps to UTC and preserve their
chronological order with explicit observed boundaries. The raw M5 temporal grid
governs target construction and WFA dates. Natural market closures are not
capture gaps and are never filled; a genuine future capture gap requires a new
explicit recovery decision.

