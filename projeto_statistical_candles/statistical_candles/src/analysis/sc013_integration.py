"""SC-013 deterministic replica integration and canonical lot planning.

No CLI, production confirmation, or implicit RNG initialization. The future
persistence coordinator owns the state chain and passes plans to this worker.
"""
from dataclasses import dataclass
import hashlib
import numpy as np
import pandas as pd

from sc013_permutation import (
    BLOCK_SIZES, boundary_counts, canonical_hash, clean_all_scales,
    initial_rng, make_plan, reconstruct, restore_rng, segments_from_mask,
    state_snapshot,
)
from sc013_metrics import (
    evaluate_windows, summarize_pair, coverage_row, all_scales_coverage,
    METRICS, DEFAULT_BATCH,
)
from sc013_compare import compare_tables, compare_metadata, META


def require(condition, message):
    if not condition:
        raise ValueError(message)


@dataclass(frozen=True)
class Lot:
    id: str
    block_size: int
    first: int
    last: int


MANIFEST = tuple(
    Lot(f"L{10*b+j+1:02d}", block, 10*j+1, 10*j+10)
    for b, block in enumerate(BLOCK_SIZES) for j in range(10)
)


def readonly(array):
    result = np.array(array, copy=True, order="C")
    result.flags.writeable = False
    return result


def digest_array(array, dtype):
    """Canonical numeric bytes: explicit little endian, C order, shape included."""
    a = np.ascontiguousarray(array, dtype=dtype)
    prefix = canonical_hash({"shape": list(a.shape), "dtype": a.dtype.str})
    return hashlib.sha256(prefix.encode("ascii") + a.tobytes()).hexdigest()


@dataclass(frozen=True)
class Prepared:
    deltas: np.ndarray
    valid: np.ndarray
    segments: tuple
    starts: np.ndarray
    originals: tuple
    batch_size: int


def prepare(deltas, valid, starts_by_scale, *, batch_size=DEFAULT_BATCH,
            expected_common):
    """Validate aligned starts and cache only replica-invariant original metrics."""
    x, mask = np.asarray(deltas), np.asarray(valid)
    require(x.ndim == 1 and x.dtype == np.float64 and np.isfinite(x).all(),
            "Invalid original increments")
    require(mask.shape == x.shape and mask.dtype == np.bool_, "Invalid validity mask")
    require(set(starts_by_scale) == set(BLOCK_SIZES), "Invalid scale universe")
    starts = np.asarray(starts_by_scale[BLOCK_SIZES[0]])
    require(starts.ndim == 1 and np.issubdtype(starts.dtype, np.integer)
            and len(starts) == expected_common and expected_common > 0,
            "Invalid common starts")
    require((starts >= 0).all() and (starts[1:] > starts[:-1]).all(),
            "Starts must be unique and ascending")
    for w in BLOCK_SIZES:
        a = np.asarray(starts_by_scale[w])
        require(np.issubdtype(a.dtype, np.integer) and np.array_equal(a, starts),
                f"Unaligned common starts M{w}")
    x, mask, starts = readonly(x), readonly(mask), readonly(starts.astype(np.int64))
    originals = tuple(readonly(evaluate_windows(x, starts, w, mask, batch_size))
                      for w in BLOCK_SIZES)
    return Prepared(x, mask, segments_from_mask(mask), starts, originals, batch_size)


def plan_lot(lot, segments, pre_state):
    """Pure planning from caller-verified predecessor state; no persistent advance.

    The persistence layer must establish predecessor identity for L02 onward.
    An isolated restored generator is discarded if the attempt fails.
    """
    require(lot in MANIFEST, "Lot outside frozen manifest")
    if lot == MANIFEST[0]:
        require(pre_state == state_snapshot(initial_rng()), "L01 initial state mismatch")
    rng = restore_rng(pre_state)
    plans = tuple((rep, make_plan(segments, lot.block_size, rng))
                  for rep in range(lot.first, lot.last+1))
    post = state_snapshot(rng)
    return plans, {
        "lot": lot.id, "block_size": lot.block_size, "first": lot.first, "last": lot.last,
        "pre_state": state_snapshot(restore_rng(pre_state)), "post_state": post,
        "pre_state_sha256": canonical_hash(pre_state), "post_state_sha256": canonical_hash(post),
        "plan_hashes": [{"replicate": rep, "sha256": plan.digest()} for rep, plan in plans],
    }


def evaluate_replica(prepared, plan, replicate):
    """Worker: deterministic, no RNG or references used in computation."""
    require(plan.block_size in BLOCK_SIZES and 1 <= replicate <= 200, "Invalid replica key")
    synthetic, boundaries, metadata = reconstruct(prepared.deltas, prepared.valid, plan)
    require(np.array_equal(synthetic[~prepared.valid],
                           np.zeros_like(synthetic[~prepared.valid])), "Invalid position changed")
    key = {"block_size": plan.block_size, "replicate": replicate}
    coverage, metrics, counts_by_scale, masks = [], [], {}, []
    n = len(prepared.starts)
    total = int(boundaries.sum())
    for w, original in zip(BLOCK_SIZES, prepared.originals):
        counts = boundary_counts(boundaries, prepared.starts, w-1)
        counts_by_scale[w] = counts
        clean = counts == 0
        cov = coverage_row(counts, w, total)
        require(cov["window_count"] == n, "Coverage start count")
        simulated = evaluate_windows(synthetic, prepared.starts, w, prepared.valid,
                                     prepared.batch_size)
        scale_key = {**key, "scale": f"M{w}"}
        coverage.append({**scale_key, **cov})
        for group, mask, field in (("clean", clean, "clean_windows"),
                                   ("contaminated", ~clean, "contaminated_windows")):
            rows = summarize_pair(original, simulated, mask)
            require(tuple(row["metric"] for row in rows) == METRICS, "Metric order mismatch")
            require(all(row["window_count"] == cov[field] for row in rows), "Group/coverage mismatch")
            metrics.extend({**scale_key, "group": group, **row} for row in rows)
        masks.append({"scale": f"M{w}", "counts_sha256": digest_array(counts, "<i8"),
                      "clean_sha256": digest_array(clean, "|u1"),
                      "original_valid_sha256": digest_array(np.isfinite(original), "|u1"),
                      "synthetic_valid_sha256": digest_array(np.isfinite(simulated), "|u1")})
    for a, b in zip(BLOCK_SIZES[:-1], BLOCK_SIZES[1:]):
        require((counts_by_scale[a] <= counts_by_scale[b]).all(), "Non-nested counts")
    clean_all = clean_all_scales(counts_by_scale)
    all_cov = all_scales_coverage(clean_all, total)
    require(all_cov["clean_windows"] == coverage[-1]["clean_windows"], "ALL_SCALES mismatch")
    coverage.append({**key, "scale": "ALL_SCALES", **all_cov})
    require(len(coverage) == 6 and len(metrics) == 80, "Replica dimensions")
    return {**key, "plan_sha256": plan.digest(), "metadata": metadata,
            "boundaries_sha256": digest_array(boundaries, "|u1"),
            "synthetic_sha256": digest_array(synthetic, "<f8"),
            "all_clean_sha256": digest_array(clean_all, "|u1"),
            "masks": masks, "coverage": coverage, "metrics": metrics}


def compare_lot(lot, results, plan_manifest, source, coverage_reference,
                metrics_reference, *, version):
    """Consolidate by key, not completion order; return evidence, not confirmation."""
    require(lot in MANIFEST and plan_manifest["lot"] == lot.id, "Invalid lot")
    expected = set(range(lot.first, lot.last+1))
    by_rep = {r["replicate"]: r for r in results}
    require(len(by_rep) == len(results) and set(by_rep) == expected, "Replica key mismatch")
    hashes = {p["replicate"]: p["sha256"] for p in plan_manifest["plan_hashes"]}
    require(len(hashes) == len(plan_manifest["plan_hashes"]) and set(hashes) == expected,
            "Plan manifest mismatch")
    reports, cov, met, evidence = [], [], [], []
    for rep in sorted(expected):
        row = by_rep[rep]
        require(row["block_size"] == lot.block_size and row["plan_sha256"] == hashes[rep],
                "Worker plan mismatch")
        subset = source.loc[(source.block_size == lot.block_size) & (source.replicate == rep), list(META)]
        require(len(subset) == 40 and not subset.isna().any().any()
                and len(subset.drop_duplicates()) == 1, "Invalid reference metadata")
        reports.append(compare_metadata(row["metadata"], subset.iloc[0].to_dict(),
                       block_size=lot.block_size, replicate=rep, lot=lot.id, version=version))
        cov.extend(row["coverage"])
        met.extend(row["metrics"])
        evidence.append({k: v for k, v in row.items() if k not in ("coverage", "metrics")})
    cov, met = pd.DataFrame(cov), pd.DataFrame(met)
    require(len(cov) == 60 and len(met) == 800, "Lot dimensions")
    for kind, frame, reference in (("coverage", cov, coverage_reference),
                                    ("metrics", met, metrics_reference)):
        selected = reference.loc[(reference.block_size == lot.block_size)
                                 & reference.replicate.between(lot.first, lot.last)]
        reports.append(compare_tables(frame, selected, kind=kind, block_size=lot.block_size,
                       first=lot.first, last=lot.last, lot=lot.id, version=version))
    return {"status": "PASS" if all(r["status"] == "PASS" for r in reports) else "FAIL",
            "lot": lot.id, "reports": reports, "replica_evidence": evidence,
            "coverage": cov, "metrics": met}
