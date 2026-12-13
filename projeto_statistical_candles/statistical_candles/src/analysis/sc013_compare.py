"""CP-034 comparison of unrounded candidate summaries against frozen references.

No RNG, mutation of inputs, file writes or production entry point.
Expected key universes are generated independently of either table.
"""
from itertools import product
import math
import numbers
import numpy as np
import pandas as pd

ATOL = 1e-9
RTOL = 1e-12
BLOCKS = (5, 15, 30, 60, 120)
SCALES = tuple(f"M{w}" for w in BLOCKS)
METRICS = ("positive_move_rate", "negative_move_rate", "zero_move_rate",
           "path_length_per_increment", "directional_efficiency", "alternation_rate",
           "max_positive_run_ratio", "max_negative_run_ratio")
COVERAGE_KEYS = ("block_size", "replicate", "scale")
METRIC_KEYS = COVERAGE_KEYS + ("group", "metric")
COVERAGE_INT = ("window_count", "boundary_count", "clean_windows",
                "contaminated_windows", "zero_boundary_windows",
                "one_boundary_windows", "two_or_more_boundary_windows",
                "max_boundaries_per_window")
COVERAGE_REAL = ("clean_fraction", "contaminated_fraction", "mean_boundaries_per_window")
METRIC_INT = ("window_count", "original_valid_count", "synthetic_valid_count")
METRIC_REAL = ("original_mean", "synthetic_mean", "mean_difference",
               "original_median", "synthetic_median", "median_difference")
META = ("segment_count", "block_count", "artificial_joins", "short_final_blocks")


def scalar(value):
    """JSON-compatible scalar; retain missingness as null, infinities as strings."""
    if isinstance(value, np.generic):
        value = value.item()
    if pd.isna(value):
        return None
    if isinstance(value, numbers.Real) and not math.isfinite(value):
        return str(value)
    return value


def compare_tables(candidate, reference, *, kind, block_size, first, last, lot, version):
    if block_size not in BLOCKS or not (1 <= first <= last <= 200):
        raise ValueError("Invalid frozen replica interval")
    if kind == "coverage":
        keys, ints, reals = COVERAGE_KEYS, COVERAGE_INT, COVERAGE_REAL
        universe = set(product((block_size,), range(first, last+1), (*SCALES, "ALL_SCALES")))
        extras = set()
    elif kind == "metrics":
        keys, ints, reals = METRIC_KEYS, METRIC_INT, METRIC_REAL
        universe = set(product((block_size,), range(first, last+1), SCALES,
                               ("clean", "contaminated"), METRICS))
        extras = {"paired_valid_count"}
    else:
        raise ValueError("Unknown table kind")
    required = set(keys + ints + reals)
    issues = []
    maxima = {}

    def issue(key, field, expected, obtained, diagnosis, residual=None):
        issues.append({"lot": lot, "version": version, "table": kind,
                       "key": list(key) if key is not None else None,
                       "field": field, "expected": scalar(expected),
                       "obtained": scalar(obtained), "residual": scalar(residual),
                       "diagnosis": diagnosis})

    def prepare(frame, label, allowed):
        if not frame.columns.is_unique:
            issue(None, "columns", "unique", "duplicates", label)
            return None
        missing = required - set(frame.columns)
        extra = set(frame.columns) - allowed
        for field in sorted(missing):
            issue(None, field, "present", "absent", label)
        for field in sorted(extra):
            issue(None, field, "absent", "present", label)
        if missing:
            return None
        rows = {}
        for row in frame.to_dict("records"):
            key = tuple(scalar(row[k]) for k in keys)
            if any(isinstance(v, bool) or not isinstance(v, numbers.Integral) for v in key[:2]):
                issue(key, "key", "integer block/replicate", "invalid type", label)
            if key in rows:
                issue(key, "key", "unique", "duplicate", label)
                continue
            rows[key] = row
        for key in sorted(universe - rows.keys(), key=repr):
            issue(key, "key", "present", "absent", label)
        for key in sorted(rows.keys() - universe, key=repr):
            issue(key, "key", "absent", "present", label)
        return rows

    new = prepare(candidate, "candidate schema/key mismatch", required | extras)
    old = prepare(reference, "reference schema/key mismatch", required)
    if kind == "metrics" and "paired_valid_count" not in candidate.columns:
        issue(None, "paired_valid_count", "present", "absent", "new evidence missing")

    def finite_number(value):
        return isinstance(value, numbers.Real) and not isinstance(value, (bool, np.bool_)) and math.isfinite(value)

    def integer(value):
        return finite_number(value) and value == int(value)

    def validate_row(key, row, label):
        for field in ints:
            value = row[field]
            nullable = kind == "coverage" and key[2] == "ALL_SCALES" and field in (
                "one_boundary_windows", "two_or_more_boundary_windows", "max_boundaries_per_window")
            if nullable:
                if not pd.isna(value):
                    issue(key, field, None, value, label + ": undefined ALL_SCALES field")
            elif not integer(value) or value < 0:
                issue(key, field, "nonnegative integer", value, label + ": invalid count")
        for field in reals:
            value = row[field]
            if not pd.isna(value) and not finite_number(value):
                issue(key, field, "finite or undefined", value, label + ": invalid real")
        if kind == "coverage" and key[2] == "ALL_SCALES":
            if not pd.isna(row["mean_boundaries_per_window"]):
                issue(key, "mean_boundaries_per_window", None, row["mean_boundaries_per_window"],
                      label + ": undefined ALL_SCALES field")
        if kind == "metrics" and label == "candidate":
            n, a, b = (row[f] for f in METRIC_INT)
            q = row.get("paired_valid_count")
            if not all(integer(x) for x in (n, a, b, q)):
                issue(key, "paired_valid_count", "integer", q, "invalid marginal/paired counts")
            elif not (0 <= a <= n and 0 <= b <= n and max(0,a+b-n) <= q <= min(a,b)):
                issue(key, "paired_valid_count", "intersection bounds", q, "invalid paired count")
            elif key[-1] != "alternation_rate" and not a == b == q == n:
                issue(key, "paired_valid_count", n, q, "unexpected undefined non-alternation")
            else:
                for prefix, count in (("original", a), ("synthetic", b)):
                    for field in (prefix+"_mean", prefix+"_median"):
                        if bool(pd.isna(row[field])) != (count == 0):
                            issue(key, field, "undefined iff count=0", row[field], "invalid summary mask")
                for field in ("mean_difference", "median_difference"):
                    if bool(pd.isna(row[field])) != (q == 0):
                        issue(key, field, "undefined iff paired count=0", row[field], "invalid paired mask")

    for label, table in (("candidate", new), ("reference", old)):
        if table is not None:
            for key in sorted(universe & table.keys()):
                validate_row(key, table[key], label)
    if new is not None and old is not None:
        for key in sorted(universe & new.keys() & old.keys()):
            for field in ints + reals:
                x, y = new[key][field], old[key][field]
                nx, ny = bool(pd.isna(x)), bool(pd.isna(y))
                group = key[-1] if kind == "metrics" else key[2]
                stat = maxima.setdefault((group,field), {"group":group,"field":field,
                    "compared":0,"both_undefined":0,"mask_mismatches":0,
                    "out_of_tolerance":0,"max_absolute_error":0.0,"max_normalized_error":0.0})
                if nx != ny:
                    stat["mask_mismatches"] += 1
                    issue(key,field,y,x,"missingness mismatch")
                elif nx:
                    stat["both_undefined"] += 1
                elif not finite_number(x) or not finite_number(y):
                    stat["out_of_tolerance"] += 1
                    issue(key,field,y,x,"nonfinite or nonnumeric value")
                else:
                    stat["compared"] += 1
                    residual = x-y
                    error = abs(residual)
                    tolerance = ATOL + RTOL*abs(y) if field in reals else 0
                    normalized = error/tolerance if tolerance else (0 if error == 0 else None)
                    stat["max_absolute_error"] = max(stat["max_absolute_error"],float(error))
                    if normalized is not None and stat["max_normalized_error"] is not None:
                        stat["max_normalized_error"] = max(stat["max_normalized_error"],float(normalized))
                    else:
                        stat["max_normalized_error"] = None
                    if error > tolerance or (field in ints and not (integer(x) and integer(y))):
                        stat["out_of_tolerance"] += 1
                        issue(key,field,y,x,"exact integer mismatch" if field in ints else
                              "real tolerance exceeded",residual)
    # No candidate rounding is applied. Paired counts are validated but not
    # compared against a nonexistent historical field.
    return {"status":"PASS" if not issues else "FAIL","lot":lot,"version":version,
            "table":kind,"expected_rows":len(universe),"candidate_rows":len(candidate),
            "reference_rows":len(reference),"discrepancies":issues,
            "statistics":list(maxima.values())}


def compare_metadata(obtained, expected, *, block_size, replicate, lot, version):
    """Compare four metadata fields; caller selects the reference by replica key."""
    issues = []
    for field in META:
        x, y = obtained.get(field), expected.get(field)
        valid = all(isinstance(v, numbers.Real) and not isinstance(v, (bool,np.bool_))
                    and math.isfinite(v) and v == int(v) and v >= 0 for v in (x,y))
        if not valid or x != y:
            issues.append({"lot":lot,"version":version,"table":"source_metadata",
                           "key":[block_size,replicate],"field":field,
                           "expected":scalar(y),"obtained":scalar(x),
                           "residual":scalar(x-y) if valid else None,
                           "diagnosis":"exact metadata mismatch"})
    return {"status":"FAIL" if issues else "PASS","discrepancies":issues}
