"""Independent SC-013 permutation primitives. No production entry point.

Segments use half-open increment positions [lo, hi). Hash encoding v1:
UTF-8 ASCII-compatible compact sorted-key JSON, no trailing newline;
integers are exact decimal, order arrays are in segment traversal order.
The coordinator must persist the full PCG64 state and enforce the global
block/replicate order; workers call only deterministic reconstruction.
"""
from dataclasses import dataclass
import hashlib
import json
import numpy as np

SEED = 20261215
BLOCK_SIZES = (5, 15, 30, 60, 120)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def canonical_hash(value):
    encoded = json.dumps(value, sort_keys=True, separators=(",", ":"),
                         ensure_ascii=True, allow_nan=False).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()


def initial_rng():
    rng = np.random.default_rng(SEED)
    require(type(rng.bit_generator) is np.random.PCG64, "PCG64 required")
    return rng


def state_snapshot(rng):
    require(type(rng.bit_generator) is np.random.PCG64, "PCG64 required")
    return json.loads(json.dumps(rng.bit_generator.state, allow_nan=False))


def restore_rng(state):
    require(state["bit_generator"] == "PCG64", "PCG64 state required")
    rng = np.random.Generator(np.random.PCG64(0))
    rng.bit_generator.state = state
    require(state_snapshot(rng) == state, "RNG state round-trip mismatch")
    return rng


def segments_from_mask(valid):
    valid = np.asarray(valid)
    require(valid.ndim == 1 and valid.dtype == np.bool_, "Boolean vector required")
    segments = []
    lo = None
    for i, flag in enumerate(valid):
        if flag and lo is None:
            lo = i
        elif not flag and lo is not None:
            segments.append((lo, i))
            lo = None
    if lo is not None:
        segments.append((lo, len(valid)))
    require(bool(segments), "No valid increments")
    return tuple(segments)


@dataclass(frozen=True)
class Plan:
    block_size: int
    segments: tuple
    orders: tuple

    def digest(self):
        return canonical_hash({"encoding": 1, "block_size": self.block_size,
                               "segments": self.segments, "orders": self.orders})


def make_plan(segments, block_size, rng):
    """Call in canonical block/replicate order, once per replica, by coordinator."""
    require(type(rng.bit_generator) is np.random.PCG64, "PCG64 required")
    require(isinstance(block_size, int) and block_size > 0, "Invalid block size")
    segments = tuple((int(lo), int(hi)) for lo, hi in segments)
    require(bool(segments), "Empty segments")
    previous = -1
    orders = []
    for lo, hi in segments:
        require(0 <= lo < hi and lo > previous, "Unordered or nonmaximal segments")
        previous = hi
    for lo, hi in segments:
        n = (hi - lo + block_size - 1) // block_size
        # No random call for a one-block segment.
        orders.append(tuple(int(x) for x in rng.permutation(n)) if n > 1 else (0,))
    return Plan(block_size, segments, tuple(orders))


def reconstruct(deltas, valid, plan):
    """Deterministic worker: no RNG, reference metadata, or file writes."""
    deltas = np.asarray(deltas)
    valid = np.asarray(valid)
    require(deltas.ndim == 1 and deltas.dtype == np.float64, "float64 vector required")
    require(valid.shape == deltas.shape and valid.dtype == np.bool_, "Invalid mask")
    require(np.isfinite(deltas).all(), "Nonfinite increment")
    require(plan.segments == segments_from_mask(valid), "Segment/mask mismatch")
    require(len(plan.orders) == len(plan.segments), "Order count mismatch")
    b = plan.block_size
    require(isinstance(b, int) and b > 0, "Invalid block size")
    synthetic = np.zeros_like(deltas)
    boundaries = np.zeros(len(deltas), dtype=bool)
    blocks = joins = short = 0
    for (lo, hi), order in zip(plan.segments, plan.orders):
        n = (hi - lo + b - 1) // b
        require(len(order) == n and sorted(order) == list(range(n)), "Nonbijective order")
        blocks += n
        short += int((hi - lo) % b != 0)
        dest = lo
        previous = None
        for block in order:
            left = lo + block * b
            right = min(left + b, hi)
            length = right - left
            if previous is not None and block != previous + 1:
                require(lo < dest < hi and not boundaries[dest], "Invalid boundary")
                boundaries[dest] = True
                joins += 1
            synthetic[dest:dest + length] = deltas[left:right]
            dest += length
            previous = block
        require(dest == hi, "Segment length changed")
        before = np.sort(deltas[lo:hi].view(np.uint64))
        after = np.sort(synthetic[lo:hi].view(np.uint64))
        require(np.array_equal(before, after), "Segment multiset changed")
    require(not boundaries[~valid].any(), "Boundary in invalid increment")
    require(int(boundaries.sum()) == joins, "Boundary metadata mismatch")
    return synthetic, boundaries, {
        "segment_count": len(plan.segments), "block_count": blocks,
        "artificial_joins": joins, "short_final_blocks": short,
    }


def boundary_counts(boundaries, starts, k):
    """Count boundaries in (start, start+k-1], k = number of increments."""
    boundaries = np.asarray(boundaries)
    starts = np.asarray(starts)
    require(boundaries.ndim == 1 and boundaries.dtype == np.bool_, "Invalid boundaries")
    require(starts.ndim == 1 and np.issubdtype(starts.dtype, np.integer), "Integer starts required")
    require(isinstance(k, int) and 1 <= k <= len(boundaries), "Invalid window size")
    require(((starts >= 0) & (starts <= len(boundaries) - k)).all(), "Window outside array")
    starts = starts.astype(np.int64, copy=False)
    prefix = np.r_[0, np.cumsum(boundaries, dtype=np.int64)]
    counts = prefix[starts + k] - prefix[starts + 1]
    require(((counts >= 0) & (counts <= k - 1)).all(), "Invalid boundary count")
    return counts


def clean_all_scales(counts_by_scale):
    """Requires aligned common starts; caller verifies alignment before calling."""
    require(set(counts_by_scale) == set(BLOCK_SIZES), "Missing or extra scale")
    arrays = [np.asarray(counts_by_scale[w]) for w in BLOCK_SIZES]
    require(all(a.ndim == 1 and a.shape == arrays[0].shape for a in arrays), "Unaligned shapes")
    for w, a in zip(BLOCK_SIZES, arrays):
        require(np.issubdtype(a.dtype, np.integer) and ((a >= 0) & (a <= w - 2)).all(),
                "Invalid scale counts")
    result = np.logical_and.reduce([a == 0 for a in arrays])
    require(np.array_equal(result, arrays[-1] == 0), "ALL_SCALES differs from M120")
    return result
