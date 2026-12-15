"""PRED-05.1: full monthly M1 ingestion; no features, targets or training."""
import argparse
import csv
from datetime import datetime, timezone
import hashlib
from pathlib import Path
import sys
import time
from uuid import uuid4

import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq

from load_data import ROOT_DIR, normalize_market_data
from parquet_run import ParquetRun, atomic_table, sha256, require, progress
from benchmark_history_ingestion import (
    SOURCE, EXPECTED_SHA, EXPECTED_SIZE, COLUMNS, SCHEMA, peak_rss
)

OLD = ROOT_DIR / "artifacts/processed/m1.parquet"
OLD_BLOB = "9fd32720f1780fc8654d37c51212a9ee995277f1"
BASE = ROOT_DIR / "artifacts/predictive/pred05_1_ingestion"
MONTHS = [f"{y:04d}-{m:02d}" for y in range(2019, 2027) for m in range(1,13)]
EXPECTED_ROWS = 2800304
EXPECTED_GAPS = 3155
FIRST = datetime(2019,1,2,1)
LAST = datetime(2026,12,11,23,57)
BATCH = 65536


def git_blob(path):
    digest = hashlib.sha1()
    digest.update(f"blob {path.stat().st_size}\0".encode())
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024*1024), b""):
            digest.update(block)
    return digest.hexdigest()


def normalize_month(header, rows, month):
    raw = pd.DataFrame(rows, columns=header)
    frame = normalize_market_data(raw)
    require(len(frame) == len(rows), "Discarded rows: "+month)
    require(np.isfinite(frame[COLUMNS[1:]].to_numpy(dtype=np.float64)).all(),
            "Nonfinite value: "+month)
    require(all((frame[k] == np.floor(frame[k])).all() for k in COLUMNS[5:]),
            "Nonintegral volume/spread: "+month)
    require(frame.datetime.is_unique and frame.datetime.is_monotonic_increasing
            and frame.datetime.dt.strftime("%Y-%m").eq(month).all(),
            "Monthly chronology: "+month)
    return pa.Table.from_pandas(frame[COLUMNS], schema=SCHEMA,
                                preserve_index=False, safe=True).replace_schema_metadata(None)


def stream_months(source, run):
    """Rescan raw input on resume, but never normalize or rewrite confirmed units."""
    count = gaps = 0
    first = previous = None
    current = None
    rows = []
    monthly_count = 0
    started = time.perf_counter()
    confirmed = {r["unit"]:r["rows"] for r in run.records if r["unit"]!="__final__"}
    seen = []
    with source.open("r", encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, delimiter="\t")
        header = next(reader)
        require([k.strip().strip("<>").lower() for k in header] ==
                ["date","time","open","high","low","close","tickvol","vol","spread"],
                "Unexpected MT5 schema")

        def finish(month):
            if month is None:
                return
            require(month == MONTHS[len(seen)], "Missing or unexpected month: "+month)
            if month in confirmed:
                require(confirmed[month]==monthly_count, "Confirmed count mismatch: "+month)
                label = "Retomada verificada "
            else:
                require(len(rows)==monthly_count, "Monthly count mismatch")
                run.write_unit(month, normalize_month(header, rows, month))
                label = "Persistência validada "
            seen.append(month)
            progress(label+month,len(seen),len(MONTHS),started)

        for fields in reader:
            count += 1
            require(len(fields)==len(header), f"Malformed raw line {count+1}")
            stamp = datetime.strptime(fields[0]+" "+fields[1], "%Y.%m.%d %H:%M:%S")
            require(stamp.second==0 and (previous is None or stamp>previous),
                    f"Duplicate/reversed/off-minute time at line {count+1}")
            if previous is not None and (stamp-previous).total_seconds()!=60:
                gaps += 1
            first = first or stamp
            previous = stamp
            month = stamp.strftime("%Y-%m")
            if month != current:
                finish(current)
                current = month
                rows = []
                monthly_count = 0
            monthly_count += 1
            if month not in confirmed:
                require(monthly_count <= BATCH, "Month exceeds bounded capacity")
                rows.append(fields)
        finish(current)
    require(seen==MONTHS and count==EXPECTED_ROWS and gaps==EXPECTED_GAPS
            and first==FIRST and previous==LAST, "Source geometry differs from benchmark")
    return count


def overlap(path, directory):
    """Exact comparison with accepted legacy bars, not a silent reconciliation."""
    old = pd.read_parquet(OLD)[COLUMNS]
    require(len(old)==100000 and old.datetime.is_unique
            and old.datetime.is_monotonic_increasing, "Legacy geometry")
    matched = np.zeros(len(old), dtype=bool)
    mismatch = np.zeros(len(old), dtype=bool)
    differences = {k:0 for k in COLUMNS[1:]}
    old_index = pd.Index(old.datetime)
    first, last = old.datetime.iloc[0], old.datetime.iloc[-1]
    extra = 0
    rows = 0
    legacy_first_index = legacy_last_index = prefix_end_index = None
    started = time.perf_counter()
    pf = pq.ParquetFile(path)
    total = pf.metadata.num_rows
    for batch in pf.iter_batches(batch_size=BATCH):
        frame = batch.to_pandas()
        idx = old_index.get_indexer(frame.datetime)
        hit = idx>=0
        extra += int(((frame.datetime>=first)&(frame.datetime<=last)&~hit).sum())
        positions = idx[hit]
        absolute = np.flatnonzero(hit)+rows
        for target in (0,9999,99999):
            found = absolute[positions==target]
            if len(found):
                if target==0: legacy_first_index=int(found[0])
                elif target==9999: prefix_end_index=int(found[0])
                else: legacy_last_index=int(found[0])
        matched[positions] = True
        for k in COLUMNS[1:]:
            bad = frame.loc[hit,k].to_numpy()!=old.iloc[positions][k].to_numpy()
            differences[k] += int(bad.sum())
            mismatch[positions[bad]] = True
        rows += len(frame)
        progress("Sobreposição",rows,total,started)
    require(rows==EXPECTED_ROWS, "Final row count")
    report = dict(legacy_rows=len(old), matched=int(matched.sum()),
                  missing=int((~matched).sum()), mismatched_rows=int(mismatch.sum()),
                  extra_within_legacy_span=extra, legacy_first=str(first),
                  legacy_last=str(last), development_end=str(old.datetime.iloc[9999]),
                  legacy_first_index=legacy_first_index, legacy_last_index=legacy_last_index,
                  development_end_index=prefix_end_index, **{"different_"+k:v for k,v in differences.items()})
    report["status"] = "PASS" if matched.all() and not mismatch.any() and extra==0 else "FAIL"
    atomic_table(pa.Table.from_pylist([report]),directory/"overlap.parquet")
    require(report["status"]=="PASS", "Legacy overlap differs; inspect overlap.parquet")
    return report


def self_test(directory):
    header = ["<DATE>","<TIME>","<OPEN>","<HIGH>","<LOW>","<CLOSE>",
              "<TICKVOL>","<VOL>","<SPREAD>"]
    rows = [["2019.01.31","23:59:00","100","102","99","101","3","0","2"],
            ["2019.02.01","00:00:00","101","103","100","102","4","0","2"]]
    a = normalize_month(header,rows[:1],"2019-01")
    b = normalize_month(header,rows[1:],"2019-02")
    whole = normalize_market_data(pd.DataFrame(rows,columns=header))
    expected = pa.Table.from_pandas(whole,schema=SCHEMA,preserve_index=False).replace_schema_metadata(None)
    require(pa.concat_tables([a,b]).equals(expected),"Monthly normalization inequivalent")
    path = directory/"fixture"
    run = ParquetRun(path,["2019-01","2019-02"],SCHEMA,"fixture-v1")
    if run.next_unit=="2019-01": run.write_unit("2019-01",a)
    run = ParquetRun(path,["2019-01","2019-02"],SCHEMA,"fixture-v1")
    if run.next_unit=="2019-02": run.write_unit("2019-02",b)
    final = run.consolidate(cleanup=False)
    require(pq.read_table(final).equals(expected),"Fixture final mismatch")
    run.consolidate(cleanup=True)
    bad = [rows[0].copy()]
    bad[0][3] = "90"
    try:
        normalize_month(header,bad,"2019-01")
    except ValueError:
        pass
    else:
        raise ValueError("Invalid OHLC accepted")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--resume", help="Existing run ID, not a path")
    args = parser.parse_args()
    run_id = args.resume or (datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    require(run_id and all(c.isalnum() or c in "-_" for c in run_id),"Invalid run ID")
    root = BASE/run_id
    if args.resume:
        require(root.is_dir(),"Unknown run")
    else:
        root.mkdir(parents=True,exist_ok=False)
    attempt = root/("attempt-"+uuid4().hex)
    attempt.mkdir(exist_ok=False)
    print("Rodada:",run_id,flush=True)
    started = time.perf_counter()
    report = {"status":"FAIL","run_id":run_id,"rows":0,"detail":"","sha256":None}
    try:
        require(SOURCE.stat().st_size==EXPECTED_SIZE and sha256(SOURCE)==EXPECTED_SHA,
                "Source LFS identity mismatch")
        require(git_blob(OLD)==OLD_BLOB,"Legacy Git blob mismatch")
        identities = [EXPECTED_SHA,sha256(OLD),sys.version,pd.__version__,pa.__version__,np.__version__]
        identities += [sha256(Path(__file__).with_name(name)) for name in
                       (Path(__file__).name,"load_data.py","parquet_run.py","benchmark_history_ingestion.py")]
        identity = hashlib.sha256("|".join(identities).encode()).hexdigest()
        atomic_table(pa.table({"identity":[identity],"source_sha256":[EXPECTED_SHA],
                               "legacy_sha256":[identities[1]],"python":[sys.version],
                               "pandas":[pd.__version__],"pyarrow":[pa.__version__],
                               "numpy":[np.__version__]}),attempt/"environment.parquet")
        self_test(attempt)
        run = ParquetRun(root,MONTHS,SCHEMA,identity,batch=BATCH,codec="zstd",level=3)
        if not run.complete:
            report["rows"] = stream_months(SOURCE,run)
        final = run.consolidate(cleanup=False)
        report["rows"] = pq.ParquetFile(final).metadata.num_rows
        require(report["rows"]==EXPECTED_ROWS,"Final count mismatch")
        overlap(final,attempt)
        require(sha256(SOURCE)==EXPECTED_SHA and git_blob(OLD)==OLD_BLOB,"Input changed")
        report["sha256"] = sha256(final)
        run.consolidate(cleanup=True)
        report["status"]="PASS"
    except BaseException as exc:
        report["detail"]=repr(exc)
        raise
    finally:
        report["seconds"]=time.perf_counter()-started
        try:
            report["peak_rss_bytes"]=peak_rss()
        except Exception as exc:
            report["peak_rss_bytes"]=None
            report["detail"]+=f"; RSS unavailable: {exc!r}"
        atomic_table(pa.Table.from_pylist([report]),attempt/"report.parquet")
        print("Relatório:",attempt/"report.parquet",flush=True)


if __name__=="__main__":
    main()
