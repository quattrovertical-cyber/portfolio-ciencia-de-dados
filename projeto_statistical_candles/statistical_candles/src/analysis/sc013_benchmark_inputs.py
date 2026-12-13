"""G0 benchmark preparation only. No production driver or benchmark execution."""
from dataclasses import dataclass
from pathlib import Path
from importlib.metadata import version
import hashlib
import platform
import sys
import numpy as np
import pandas as pd
from validate_sc013_inputs import ROOT, MANIFEST, validate, verify_manifest
from sc013_integration import MANIFEST as LOTS, prepare, plan_lot, digest_array
from sc013_permutation import initial_rng, state_snapshot, canonical_hash, make_plan

LOCK_SHA256 = "1cd5064383180178e680d2fee0eca32587a18b842c42f1749534082199f7c9e6"
# All five block sizes, one complete ten-replica lot each, fixed before timing.
SAMPLE_IDS = ("L01", "L21", "L41", "L61", "L81")
BATCHES = (4096, 2048)
WORKER_CANDIDATES = (1, 2, 4)
MEASURED_REPEATS = 3
WARMUPS = 1


def require(condition, message):
    if not condition:
        raise ValueError(message)


def environment():
    lock = ROOT.parents[1] / "uv.lock"
    require(Path(sys.prefix).resolve() == (ROOT.parents[1]/".venv").resolve(),
            "Wrong environment")
    require(sys.version_info[:3] == (3,13,18), "Python version mismatch")
    require(platform.system() == "Windows" and platform.machine().upper() == "AMD64",
            "Platform mismatch")
    require(platform.release() == "11", "Windows release mismatch")
    versions = {name: version(name) for name in ("numpy", "pandas", "pyarrow")}
    require(versions == {"numpy":"2.5.5","pandas":"3.1.2","pyarrow":"26.0.1"},
            "Library version mismatch")
    lock_hash = hashlib.sha256(lock.read_bytes()).hexdigest()
    require(lock_hash == LOCK_SHA256, "Lock mismatch")
    return {"python":sys.version, "executable":sys.executable, "prefix":sys.prefix,
            "platform":platform.platform(), "machine":platform.machine(),
            "versions":versions, "lock_sha256":lock_hash}


@dataclass(frozen=True)
class Inputs:
    deltas: np.ndarray
    valid: np.ndarray
    starts: np.ndarray
    source: pd.DataFrame
    coverage: pd.DataFrame
    metrics: pd.DataFrame
    provenance: dict


def load():
    """Revalidate frozen files, independently load arrays, check again after reads."""
    env = environment()
    preflight = validate()
    require(preflight["status"] == "PASS", "Preflight failed")
    m1 = pd.read_parquet(ROOT/"data/processed/m1.parquet", columns=["datetime","close"])
    dates = m1.datetime
    close = m1.close.to_numpy(dtype=np.float64)
    deltas = np.diff(close)
    valid = dates.diff().iloc[1:].eq(pd.Timedelta(minutes=1)).to_numpy(dtype=bool)
    require(len(close)==100000 and np.isfinite(deltas).all()
            and int(valid.sum())==99927, "Unexpected M1/validity")
    require(dates.is_unique and dates.is_monotonic_increasing and not dates.isna().any(),
            "Invalid M1 time order")
    starts = None
    expected_counts = {5:99708,15:98978,30:97883,60:95693,120:91313}
    for w,n in expected_counts.items():
        idx = pd.read_parquet(ROOT/f"data/processed/window_index/m{w}.parquet")
        require(len(idx)==n and set(idx.scale)=={f"M{w}"}, "Index dimensions")
        s = idx.start_index.to_numpy(dtype=np.int64)
        require(np.unique(s).size==n and ((s>=0)&(s+w<=len(m1))).all(), "Index starts")
        require(np.array_equal(idx.end_index.to_numpy(),s+w-1), "Index endpoints")
        require(np.array_equal(idx.window_start.to_numpy(),dates.iloc[s].to_numpy())
                and np.array_equal(idx.window_end.to_numpy(),dates.iloc[s+w-1].to_numpy()),
                "Index timestamps disagree with M1")
        starts = np.sort(s) if starts is None else np.intersect1d(starts,s,assume_unique=True)
    require(len(starts)==91313,"Common starts mismatch")
    folder=ROOT/"data/analysis/null_models"
    source=pd.read_csv(folder/"block_shuffle_replicates.csv",float_precision="round_trip")
    cov=pd.read_csv(folder/"block_boundary_contamination_coverage.csv",float_precision="round_trip")
    met=pd.read_csv(folder/"block_boundary_contamination_metrics.csv",float_precision="round_trip")
    require((len(source),len(cov),len(met))==(40000,6000,80000),"Reference dimensions")
    require(verify_manifest()==preflight["blob_modes"],"Input identity changed during load")
    code_names=("validate_sc013_inputs.py","sc013_permutation.py","sc013_metrics.py",
                "sc013_compare.py","sc013_integration.py","sc013_persistence.py",
                "sc013_benchmark_inputs.py","sc013_synthetic_tests.py")
    provenance={"environment":env,"cp030_blobs":dict(MANIFEST),
                "blob_modes":preflight["blob_modes"],
                "code_sha256":{name:hashlib.sha256(Path(__file__).with_name(name).read_bytes()).hexdigest()
                               for name in code_names},
                "deltas_sha256":digest_array(deltas,"<f8"),
                "valid_sha256":digest_array(valid,"|u1"),
                "starts_sha256":digest_array(starts,"<i8")}
    for a in (deltas,valid,starts):
        a.flags.writeable=False
    return Inputs(deltas,valid,starts,source,cov,met,provenance)


def prepare_batch(inputs,batch):
    require(batch in BATCHES,"Batch not prefixed")
    return prepare(inputs.deltas,inputs.valid,{w:inputs.starts for w in (5,15,30,60,120)},
                   expected_common=91313,batch_size=batch)


def sample_plans(prepared):
    """Advance an isolated RNG through skipped plans, never evaluating skipped replicas.

    Return exact historical stream positions, not re-seeded block samples.
    No production state or confirmations are written.
    """
    rng=initial_rng()
    samples=[]
    for lot in LOTS:
        if lot.id in SAMPLE_IDS:
            plans, record=plan_lot(lot,prepared.segments,state_snapshot(rng))
            rng.bit_generator.state=record["post_state"]
            samples.append((lot,plans,record))
        else:
            for _ in range(lot.first,lot.last+1):
                make_plan(prepared.segments,lot.block_size,rng)
        if lot.id==SAMPLE_IDS[-1]:
            break
    require(tuple(l.id for l,_,_ in samples)==SAMPLE_IDS,"Sample identity")
    return tuple(samples)


def design():
    return {"schema_version":1,"scope":"G0 benchmark only","sample_lots":list(SAMPLE_IDS),
            "replicas_per_sample_lot":10,"all_common_starts":91313,
            "worker_candidates":list(WORKER_CANDIDATES),"batches":list(BATCHES),
            "warmups_per_configuration":WARMUPS,"measured_repeats":MEASURED_REPEATS,
            "baseline":{"workers":1,"batch":4096},"seed":20261215,
            "atol":1e-9,"rtol":1e-12,"production_confirmations":0}
