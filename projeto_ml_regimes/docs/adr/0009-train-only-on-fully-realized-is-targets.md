# Train only on targets fully realized in a fold's IS

For every historical training origin in a WFA fold, the end of each raw-M5
target horizon must be at or before the IS/OOS cutoff. Origins whose future
interval crosses the cutoff are ineligible for that fold's training dataset.
The single forecast emitted at the cutoff remains an OOS prediction and
receives its target only after that future interval is fully realized inside
OOS.

