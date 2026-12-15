"""PRED-05.1: bounded real-source sample and persistence benchmark, not production."""
import argparse
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import sys
import time
import csv
import os
import platform
import shutil
import subprocess

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from load_data import ROOT_DIR, normalize_market_data
from parquet_run import ParquetRun, atomic_table, sha256, require, progress

SOURCE = ROOT_DIR / "artifacts/raw/US500_M1_201901020100_202612112357.csv"
EXPECTED_SHA = "8dfcba3e24309730739c22782df53b6f9437817984453cd1efc7f167c96c02f4"
EXPECTED_SIZE = 168028853
MONTHS = ["2019-01", "2022-06", "2026-11"]
COLUMNS = ["datetime", "open", "high", "low", "close", "tick_volume",
           "real_volume", "spread"]
SCHEMA = pa.schema([("datetime", pa.timestamp("ns"))] +
                   [(k, pa.float64()) for k in COLUMNS[1:5]] +
                   [(k, pa.int64()) for k in COLUMNS[5:]])
REPORT_SCHEMA = pa.schema([
    ("stage", pa.string()), ("candidate", pa.string()), ("status", pa.string()),
    ("seconds", pa.float64()), ("rows", pa.int64()), ("bytes", pa.int64()),
    ("peak_rss_bytes", pa.int64()), ("detail", pa.string())
])


def peak_rss():
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes
        class Counters(ctypes.Structure):
            _fields_ = [("cb", wintypes.DWORD), ("PageFaultCount", wintypes.DWORD)] + [
                (k, ctypes.c_size_t) for k in ("PeakWorkingSetSize", "WorkingSetSize",
                "QuotaPeakPagedPoolUsage", "QuotaPagedPoolUsage",
                "QuotaPeakNonPagedPoolUsage", "QuotaNonPagedPoolUsage",
                "PagefileUsage", "PeakPagefileUsage")]
        counters = Counters()
        counters.cb = ctypes.sizeof(counters)
        kernel = ctypes.windll.kernel32
        kernel.GetCurrentProcess.argtypes = []
        kernel.GetCurrentProcess.restype = wintypes.HANDLE
        get_memory = ctypes.windll.psapi.GetProcessMemoryInfo
        get_memory.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        get_memory.restype = wintypes.BOOL
        ok = get_memory(kernel.GetCurrentProcess(), ctypes.byref(counters), counters.cb)
        require(ok, "GetProcessMemoryInfo failed")
        return int(counters.PeakWorkingSetSize)
    import resource
    value = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
    return int(value if sys.platform == "darwin" else value * 1024)


def emit(rows, stage, candidate, status, started, count=0, size=0, detail=""):
    # Never mask the primary failure with a second instrumentation failure.
    if status == "FAIL":
        try:
            rss = peak_rss()
        except Exception as exc:
            rss = None
            detail += f"; RSS unavailable: {exc!r}"
    else:
        rss = peak_rss()
        require(rss > 0, "Invalid peak RSS measurement")
    rows.append(dict(stage=stage, candidate=candidate, status=status,
                     seconds=time.perf_counter()-started, rows=count, bytes=size,
                     peak_rss_bytes=rss, detail=detail))


def sample_source(run, rows):
    start = time.perf_counter()
    require(SOURCE.stat().st_size == EXPECTED_SIZE and sha256(SOURCE) == EXPECTED_SHA,
            "Source LFS size or SHA256 mismatch; hydrate the LFS object")
    emit(rows, "source_identity", "source", "PASS", start, size=EXPECTED_SIZE)
    # Scan the raw chronology without materializing the entire CSV.
    # Fail closed on duplicate, reversed, malformed or off-minute timestamps.
    start = time.perf_counter()
    samples = {m: [] for m in MONTHS}
    n = 0
    previous = None
    gaps = 0
    first = last = None
    with SOURCE.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter="\t")
        header = next(reader)
        normalized = [k.strip().strip("<>").lower() for k in header]
        require(normalized == ["date","time","open","high","low","close","tickvol","vol","spread"],
                "Unexpected raw MT5 schema")
        last_month = None
        for fields in reader:
            n += 1
            require(len(fields) == len(header), f"Malformed raw line {n+1}")
            stamp = datetime.strptime(fields[0]+" "+fields[1], "%Y.%m.%d %H:%M:%S")
            require(stamp.second == 0 and (previous is None or stamp > previous),
                    f"Duplicate, reversed or off-minute raw time at line {n+1}")
            if previous is not None and (stamp-previous).total_seconds() != 60:
                gaps += 1
            first = first or stamp
            last = previous = stamp
            month = stamp.strftime("%Y-%m")
            if month != last_month:
                print(f"Leitura {month}: {n:,} linhas acumuladas (total ainda desconhecido)",
                      flush=True)
                last_month = month
            if month in samples:
                samples[month].append(fields)
    emit(rows, "chronology_scan", "source", "PASS", start, n, EXPECTED_SIZE,
         f"first={first};last={last};gaps={gaps};strict_unique_minute_order=true")
    # Validate all numeric/OHLC columns only within the benchmark sample.
    start = time.perf_counter()
    for pos, month in enumerate(MONTHS, 1):
        raw = pd.DataFrame(samples[month], columns=header)
        require(len(raw)>0, "Missing sample month: "+month)
        frame = normalize_market_data(raw)
        require(len(frame)==len(raw), "Normalization discarded sample rows: "+month)
        require(np.isfinite(frame[COLUMNS[1:]].to_numpy(dtype=np.float64)).all(),
                "Nonfinite sample data")
        require(all((frame[k] == np.floor(frame[k])).all() for k in COLUMNS[5:]),
                "Nonintegral volume/spread")
        table = pa.Table.from_pandas(frame[COLUMNS], schema=SCHEMA,
                                     preserve_index=False, safe=True).replace_schema_metadata(None)
        atomic_table(table, run / f"sample-{month}.parquet")
        progress("Amostra "+month, pos, len(MONTHS), start)
    emit(rows, "sample_normalization", "source", "PASS", start,
         sum(len(v) for v in samples.values()), detail="sample only; not full OHLC validation")


def candidate(root, name, codec, level, batch):
    start = time.perf_counter()
    records = []
    directory = root / name
    directory.mkdir(exist_ok=False)
    report = directory / "report.parquet"
    try:
        identity = EXPECTED_SHA + ":" + ":".join(
            sha256(root / f"sample-{m}.parquet") for m in MONTHS)
        run = ParquetRun(directory, MONTHS, SCHEMA, identity, batch, codec, level)
        begin = time.perf_counter()
        total = 0
        for pos, month in enumerate(MONTHS, 1):
            table = pq.read_table(root / f"sample-{month}.parquet")
            run.write_unit(month, table)
            total += len(table)
            progress("Persistência "+month, pos, len(MONTHS), begin)
        emit(records, "fragment_write_and_readback", name, "PASS", begin, total,
             sum(r["bytes"] for r in run.records))
        begin = time.perf_counter()
        path = run.consolidate(cleanup=False)
        emit(records, "consolidation_and_exact_readback", name, "PASS", begin,
             total, path.stat().st_size)
        begin = time.perf_counter()
        # Check final row count and durable manifest; exact content checked by consolidate.
        actual = pq.ParquetFile(path)
        require(actual.metadata.num_rows == total, "Final row count")
        reopened = ParquetRun(directory, MONTHS, SCHEMA, identity, batch, codec, level)
        require(reopened.complete, "Final manifest not recoverable")
        reopened.consolidate(cleanup=True)
        emit(records, "resume_and_cleanup", name, "PASS", begin, total,
             path.stat().st_size)
    except Exception as exc:
        emit(records, "candidate_failure", name, "FAIL", start, detail=repr(exc))
        raise
    finally:
        atomic_table(pa.Table.from_pylist(records, schema=REPORT_SCHEMA), report)


def recovery_test(root):
    schema = pa.schema([("i", pa.int64())])
    units = ["a", "b"]
    path = root / "recovery"
    run = ParquetRun(path, units, schema, "synthetic-v1", batch=2)
    a = pa.table({"i": pa.array([1,2,3], type=pa.int64())}, schema=schema)
    b = pa.table({"i": pa.array([4,5], type=pa.int64())}, schema=schema)
    run.write_unit("a", a)
    before = sha256(run.fragment("a"))
    # Simulate interruption between fragment publication and manifest update.
    atomic_table(b, run.fragment("b"))
    resumed = ParquetRun(path, units, schema, "synthetic-v1", batch=2)
    require(resumed.next_unit == "b", "Did not resume at first unconfirmed unit")
    resumed.write_unit("b", b)
    require(sha256(resumed.fragment("a")) == before, "Confirmed fragment overwritten")
    with resumed.fragment("b").open("ab") as stream:
        stream.write(b"corruption")
    try:
        ParquetRun(path, units, schema, "synthetic-v1", batch=2)
    except ValueError:
        pass
    else:
        raise ValueError("Corrupted confirmed fragment accepted")
    # Separate clean run; preserve corruption evidence.
    clean = ParquetRun(root/"recovery-clean", units, schema, "synthetic-v1", batch=2)
    clean.write_unit("a", a)
    clean.write_unit("b", b)
    final = clean.consolidate(cleanup=True)
    require(pq.read_table(final).column("i").to_pylist()==[1,2,3,4,5], "Final values")
    again = ParquetRun(root/"recovery-clean", units, schema, "synthetic-v1", batch=2)
    require(again.complete, "Final run not resumable")
    again.consolidate(cleanup=True)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--worker", nargs=5, metavar=("ROOT","NAME","CODEC","LEVEL","BATCH"))
    args = parser.parse_args()
    if args.worker:
        root,name,codec,level,batch = args.worker
        candidate(Path(root),name,codec,None if level=="none" else int(level),int(batch))
        return
    root = ROOT_DIR / "artifacts/predictive/pred05_1_benchmark" / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    rows = []
    started = time.perf_counter()
    try:
        atomic_table(pa.table({
            "source_sha256":[EXPECTED_SHA],
            "source_bytes":[EXPECTED_SIZE],
            "python":[sys.version], "platform":[platform.platform()],
            "cpu_count":[os.cpu_count()], "numpy":[np.__version__],
            "pandas":[pd.__version__], "pyarrow":[pa.__version__],
            "code_sha256":[sha256(Path(__file__))],
            "persistence_sha256":[sha256(Path(__file__).with_name("parquet_run.py"))],
            "loader_sha256":[sha256(Path(__file__).with_name("load_data.py"))],
            "free_disk_bytes":[shutil.disk_usage(root).free],
            "device":["cpu"], "scope":["source scan + three monthly M1 samples; no targets"],
        }), root/"environment.parquet")
        begin = time.perf_counter()
        # Fail early if platform instrumentation is unavailable.
        require(peak_rss() > 0, "Invalid peak RSS preflight")
        recovery_test(root)
        emit(rows,"synthetic_recovery","recovery","PASS",begin)
        sample_source(root,rows)
        # One-factor candidates, isolated processes for per-candidate peak RSS.
        configs = [("zstd3-b65536","zstd","3",65536),
                   ("snappy-b65536","snappy","none",65536),
                   ("zstd1-b65536","zstd","1",65536),
                   ("zstd3-b16384","zstd","3",16384),
                   ("zstd3-b131072","zstd","3",131072)]
        begin = time.perf_counter()
        for pos,(name,codec,level,batch) in enumerate(configs,1):
            tick = time.perf_counter()
            result = subprocess.run([sys.executable,str(Path(__file__).resolve()),
                                     "--worker",str(root),name,codec,level,str(batch)],
                                    check=False)
            emit(rows,"worker",name,"PASS" if result.returncode==0 else "FAIL",tick,
                 detail=f"returncode={result.returncode}; see candidate report")
            atomic_table(pa.Table.from_pylist(rows,schema=REPORT_SCHEMA),root/"report.parquet")
            progress("Candidatos",pos,len(configs),begin)
        require(all(row["status"]=="PASS" for row in rows),"One or more candidates failed")
        require(sha256(SOURCE)==EXPECTED_SHA,"Source changed during benchmark")
        emit(rows,"round","all","PASS",started,
             detail="I/O benchmark only; full ingestion and feature benchmark pending")
    except Exception as exc:
        emit(rows,"round","all","FAIL",started,detail=repr(exc))
        raise
    finally:
        atomic_table(pa.Table.from_pylist(rows,schema=REPORT_SCHEMA),root/"report.parquet")
        print("Relatório:",root/"report.parquet",flush=True)


if __name__ == "__main__":
    main()
