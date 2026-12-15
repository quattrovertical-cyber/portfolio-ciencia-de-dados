"""Independent SC-013 window metrics and paired summaries; no production CLI.

Inputs are aligned by common start index, not by marginal validity.
Batching bounds the temporary window matrix; local sums avoid prefix
cancellation. Historical comparison and coordinator are separate units.
"""
import numpy as np

METRICS = (
    "positive_move_rate", "negative_move_rate", "zero_move_rate",
    "path_length_per_increment", "directional_efficiency", "alternation_rate",
    "max_positive_run_ratio", "max_negative_run_ratio",
)
SCALES = (5, 15, 30, 60, 120)
INTERNAL_ATOL = 1e-12
ATOL = 1e-9
RTOL = 1e-12
DEFAULT_BATCH = 4096


def require(condition, message):
    if not condition:
        raise ValueError(message)


def window_metrics(windows):
    """Rows are windows of k increments, not w price observations."""
    x = np.asarray(windows)
    require(x.ndim == 2 and x.dtype == np.float64 and x.shape[1] > 0,
            "Expected float64 matrix with positive window width")
    require(np.isfinite(x).all(), "Nonfinite window increments")
    n, k = x.shape
    pos = np.count_nonzero(x > 0, axis=1)
    neg = np.count_nonzero(x < 0, axis=1)
    zero = k - pos - neg
    path = np.sum(np.abs(x), axis=1, dtype=np.float64)
    net = np.sum(x, axis=1, dtype=np.float64)
    require(np.isfinite(path).all() and np.isfinite(net).all(), "Nonfinite local sum")
    efficiency = np.divide(np.abs(net), path, out=np.zeros(n), where=path > 0)

    # Scan time columns while vectorizing over windows. Zeros terminate
    # contiguous runs, but do not erase the last nonzero sign.
    last = np.zeros(n, dtype=np.int8)
    changes = np.zeros(n, dtype=np.int64)
    run_pos = np.zeros(n, dtype=np.int64)
    run_neg = np.zeros(n, dtype=np.int64)
    max_pos = np.zeros(n, dtype=np.int64)
    max_neg = np.zeros(n, dtype=np.int64)
    for j in range(k):
        positive = x[:, j] > 0
        negative = x[:, j] < 0
        sign = positive.astype(np.int8) - negative.astype(np.int8)
        nonzero = sign != 0
        changes += nonzero & (last != 0) & (sign != last)
        last = np.where(nonzero, sign, last)
        run_pos = np.where(positive, run_pos + 1, 0)
        run_neg = np.where(negative, run_neg + 1, 0)
        np.maximum(max_pos, run_pos, out=max_pos)
        np.maximum(max_neg, run_neg, out=max_neg)
    opportunities = pos + neg - 1
    alternation = np.divide(changes, opportunities, out=np.full(n, np.nan),
                            where=opportunities > 0)
    result = np.column_stack((pos/k, neg/k, zero/k, path/k, efficiency,
                              alternation, max_pos/k, max_neg/k))
    require(np.all(np.abs(result[:, :3].sum(axis=1) - 1) <= INTERNAL_ATOL),
            "Sign-rate closure")
    require(np.array_equal(np.isnan(alternation), opportunities <= 0),
            "Alternation validity mismatch")
    require(not np.isinf(result).any(), "Infinite metric")
    require(np.isfinite(result[:, [0, 1, 2, 3, 4, 6, 7]]).all(),
            "Unexpected undefined metric")
    bounded = result[:, [0, 1, 2, 4, 5, 6, 7]]
    finite = bounded[np.isfinite(bounded)]
    require(((finite >= 0) & (finite <= 1 + INTERNAL_ATOL)).all(),
            "Bounded metric outside range")
    require((result[:, 3] >= 0).all() and (efficiency[path == 0] == 0).all(),
            "Invalid distance or zero-path efficiency")
    return result


def evaluate_windows(deltas, starts, w, valid, batch_size=DEFAULT_BATCH):
    """Return an (n, 8) matrix in the exact caller-supplied start order."""
    x = np.asarray(deltas)
    starts = np.asarray(starts)
    valid = np.asarray(valid)
    require(x.ndim == 1 and x.dtype == np.float64, "float64 increments required")
    require(valid.shape == x.shape and valid.dtype == np.bool_, "Invalid validity mask")
    require(starts.ndim == 1 and np.issubdtype(starts.dtype, np.integer),
            "Integer starts required")
    require(isinstance(w, int) and w >= 2, "Invalid price window size")
    require(isinstance(batch_size, int) and batch_size > 0, "Invalid batch size")
    k = w - 1
    require(((starts >= 0) & (starts <= len(x) - k)).all(), "Window outside increments")
    starts = starts.astype(np.int64, copy=False)
    require(len(np.unique(starts)) == len(starts), "Duplicate start")
    invalid = np.r_[0, np.cumsum(~valid, dtype=np.int64)]
    require((invalid[starts + k] == invalid[starts]).all(), "Window crosses gap")
    out = np.empty((len(starts), len(METRICS)), dtype=np.float64)
    offsets = np.arange(k, dtype=np.int64)
    for lo in range(0, len(starts), batch_size):
        hi = min(lo + batch_size, len(starts))
        out[lo:hi] = window_metrics(x[starts[lo:hi, None] + offsets])
    return out


def summarize_pair(original, synthetic, group_mask):
    """One row per metric; additional paired count is kept for new evidence."""
    a = np.asarray(original)
    b = np.asarray(synthetic)
    mask = np.asarray(group_mask)
    require(a.ndim == 2 and a.shape == b.shape and a.shape[1] == len(METRICS),
            "Unaligned metric matrices")
    require(a.dtype == b.dtype == np.float64, "float64 metric matrices required")
    require(mask.shape == (len(a),) and mask.dtype == np.bool_, "Invalid group mask")
    require(not np.isinf(a).any() and not np.isinf(b).any(), "Infinite metric")
    n = int(mask.sum())
    rows = []
    for j, name in enumerate(METRICS):
        x, y = a[mask, j], b[mask, j]
        vx, vy = np.isfinite(x), np.isfinite(y)
        paired = vx & vy
        nx, ny, npair = int(vx.sum()), int(vy.sum()), int(paired.sum())
        require(max(0, nx + ny - n) <= npair <= min(nx, ny), "Invalid pair count")
        if name != "alternation_rate":
            require(nx == ny == npair == n, f"Unexpected missingness: {name}")
        xvalid, yvalid = x[vx], y[vy]
        differences = y[paired] - x[paired]
        require(np.isfinite(differences).all(), "Nonfinite difference")

        def stats(values):
            if not len(values):
                return float("nan"), float("nan")
            mean = float(np.mean(values, dtype=np.float64))
            median = float(np.median(values))
            require(np.isfinite(mean) and np.isfinite(median), "Nonfinite summary")
            return mean, median

        om, od = stats(xvalid)
        sm, sd = stats(yvalid)
        dm, dd = stats(differences)
        if npair and nx == ny == npair:
            expected = sm - om
            require(abs(dm - expected) <= ATOL + RTOL * abs(expected), "Mean difference closure")
        rows.append({
            "metric": name, "window_count": n,
            "original_mean": om, "synthetic_mean": sm, "mean_difference": dm,
            "original_median": od, "synthetic_median": sd, "median_difference": dd,
            "original_valid_count": nx, "synthetic_valid_count": ny,
            "paired_valid_count": npair,
        })
    return rows


def coverage_row(counts, w, boundary_count):
    """Coverage for a single scale; exact counts and absent fields preserved."""
    c = np.asarray(counts)
    require(w in SCALES and c.ndim == 1 and np.issubdtype(c.dtype, np.integer),
            "Invalid coverage vector")
    require(len(c) > 0 and ((c >= 0) & (c <= w - 2)).all(), "Invalid window count")
    require(isinstance(boundary_count, (int, np.integer)) and boundary_count >= 0,
            "Invalid global boundary count")
    require(int(c.max()) <= boundary_count, "Window exceeds global boundaries")
    n = len(c)
    clean = int(np.count_nonzero(c == 0))
    one = int(np.count_nonzero(c == 1))
    many = int(np.count_nonzero(c >= 2))
    require(clean + one + many == n, "Coverage closure")
    mean = float(c.mean())
    require((one + 2 * many)/n - INTERNAL_ATOL <= mean <= (one + (w-2)*many)/n + INTERNAL_ATOL,
            "Coverage mean bounds")
    return {
        "window_count": n, "boundary_count": int(boundary_count),
        "clean_windows": clean, "contaminated_windows": n-clean,
        "clean_fraction": clean/n, "contaminated_fraction": (n-clean)/n,
        "zero_boundary_windows": clean, "one_boundary_windows": one,
        "two_or_more_boundary_windows": many, "mean_boundaries_per_window": mean,
        "max_boundaries_per_window": int(c.max()),
    }


def all_scales_coverage(clean_mask, boundary_count):
    """ALL_SCALES uses intersection, not a sum of boundary counts."""
    clean = np.asarray(clean_mask)
    require(clean.ndim == 1 and clean.dtype == np.bool_ and len(clean) > 0,
            "Invalid ALL_SCALES mask")
    require(isinstance(boundary_count, (int, np.integer)) and boundary_count >= 0,
            "Invalid global boundary count")
    n = len(clean)
    count = int(clean.sum())
    return {
        "window_count": n, "boundary_count": int(boundary_count),
        "clean_windows": count, "contaminated_windows": n-count,
        "clean_fraction": count/n, "contaminated_fraction": (n-count)/n,
        "zero_boundary_windows": count,
        "one_boundary_windows": float("nan"),
        "two_or_more_boundary_windows": float("nan"),
        "mean_boundaries_per_window": float("nan"),
        "max_boundaries_per_window": float("nan"),
    }
