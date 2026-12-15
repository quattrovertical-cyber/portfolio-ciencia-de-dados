"""Read-only lookup for historical MIG-01 paths. No training or output writes."""
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[3]
MAP = ROOT / "statistical_candles/artifacts/governance/MIG_01/map_v1/map.parquet"
EXPECTED = "a52197ce7453cf43ee5dafe4ca3461586af5ec70547ebc7c65563344c12aaf62"


@lru_cache(maxsize=1)
def catalog():
    import pyarrow.parquet as pq

    if sha256(MAP.read_bytes()).hexdigest() != EXPECTED:
        raise ValueError("Invalid MIG-01 map")
    index = {}
    for row in pq.read_table(MAP).to_pylist():
        if not row["action"].startswith("local"):
            continue
        old = row["path"]
        logical = "statistical_candles/artifacts/" + (
            "exploratory/" if old.startswith("testes_e_validacoes/") else ""
        ) + old.split("/data/", 1)[1]
        for name in (old, logical, row["destination"], row["publication"]):
            if name and index.setdefault(name, row)["path"] != old:
                raise ValueError(f"Ambiguous MIG-01 path: {name}")
    return index


def lookup(name):
    """Names are project-relative. A bare data/ prefix means the main pipeline."""
    key = str(name).replace(chr(92), "/").removeprefix("./")
    if key.startswith(("data/", "artifacts/", "reports/")):
        key = "statistical_candles/" + key
    return catalog()[key]


def resolve(name):
    """Return a validated catalog location, never a fallback to an old file."""
    return ROOT / lookup(name)["destination"]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python artifact_paths.py PROJECT_RELATIVE_PATH")
    print("Mapa MIG-01 [0/1] 0%", flush=True)
    row = lookup(sys.argv[1])
    for field in ("path", "destination", "publication", "bytes", "sha256"):
        print(field, row[field])
    print("Mapa MIG-01 [1/1] 100%")
