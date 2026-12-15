"""Bounded, recoverable Parquet persistence. Single coordinator per run."""
from pathlib import Path
import hashlib
import os
import shutil
import time
import pyarrow as pa
import pyarrow.parquet as pq


def sha256(path):
    digest = hashlib.sha256()
    with Path(path).open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def progress(label, done, total, started):
    elapsed = time.perf_counter() - started
    fraction = done / total if total else 1
    bar = "#" * int(24 * fraction) + "-" * (24 - int(24 * fraction))
    print(f"{label} [{bar}] {done}/{total} {fraction:.1%} {elapsed:.1f}s", flush=True)


def sync_file(path):
    with Path(path).open("r+b") as stream:
        os.fsync(stream.fileno())


def atomic_replace(source, destination, *, replace=None, sleep=None):
    """Retry only transient Windows sharing/lock violations, bounded to 15 s.

    Never delete the destination or bypass readback. Other errors propagate.
    Injectable functions support directed regression without external locks.
    """
    replace = os.replace if replace is None else replace
    sleep = time.sleep if sleep is None else sleep
    delays = (0.05, 0.1, 0.2, 0.4, 0.8, 1.0, 2.0, 3.0, 7.0)
    for attempt in range(len(delays)+1):
        try:
            replace(source, destination)
            return
        except PermissionError as exc:
            if getattr(exc, "winerror", None) not in (32, 33) or attempt == len(delays):
                raise
            sleep(delays[attempt])


def atomic_table(table, path, codec="zstd", level=3, batch=65536):
    path = Path(path)
    temp = path.with_name(path.name + ".tmp")
    options = {"compression": codec, "row_group_size": batch}
    if level is not None:
        options["compression_level"] = level
    require(shutil.disk_usage(path.parent).free >= 2 * table.nbytes + 64 * 1024**2,
            f'Insufficient disk space: {path}')
    pq.write_table(table, temp, **options)
    sync_file(temp)
    # Explicit file ownership avoids relying on Arrow dataset handle lifetime.
    with temp.open("rb") as stream:
        restored = pq.read_table(stream, memory_map=False)
        require(table.equals(restored, check_metadata=True), f"Readback: {path}")
    atomic_replace(temp, path)


MANIFEST_SCHEMA = pa.schema([
    ("unit", pa.string()), ("rows", pa.int64()), ("sha256", pa.string()),
    ("bytes", pa.int64()), ("state", pa.string())
])


class ParquetRun:
    """The caller supplies an ordered plan and invariant/schema checks.
    Never use the same run directory concurrently. A final manifest is
    authoritative only after the final file hash and row count match.
    """
    def __init__(self, directory, units, schema, identity, batch=65536,
                 codec="zstd", level=3):
        self.root = Path(directory)
        self.root.mkdir(parents=True, exist_ok=True)
        self.units = list(units)
        require(self.units and '__final__' not in self.units and len(set(self.units)) == len(self.units),
                "Invalid unit plan")
        require(all(u and all(c.isalnum() or c in "-_" for c in u)
                    for u in self.units), "Invalid unit name")
        require(batch > 0, "Invalid batch")
        self.schema = schema
        self.batch = batch
        self.codec = codec
        self.level = level
        self.manifest = self.root / "manifest.parquet"
        self.final = self.root / "dataset.parquet"
        config = pa.table({"unit": self.units, "identity": [identity]*len(self.units),
                           "batch": [batch]*len(self.units),
                           "codec": [codec]*len(self.units),
                           "level": pa.array([level]*len(self.units), type=pa.int64()),
                           "schema_sha256": [hashlib.sha256(
                               schema.serialize().to_pybytes()).hexdigest()]*len(self.units)})
        plan = self.root / "plan.parquet"
        if plan.exists():
            require(config.equals(pq.read_table(plan), check_metadata=True),
                    "Run plan or identity changed")
        else:
            require(not self.manifest.exists() and not self.final.exists(),
                    "Missing plan in existing run")
            atomic_table(config, plan)
        if self.manifest.exists():
            manifest = pq.read_table(self.manifest)
            require(manifest.schema.equals(MANIFEST_SCHEMA), "Manifest schema changed")
            self.records = manifest.to_pylist()
        else:
            self.records = []
        names = [r["unit"] for r in self.records]
        require(names == self.units[:len(names)] or
                names == self.units + ["__final__"], "Manifest is not a prefix")
        require(all(r["state"] == "PASS" for r in self.records), "Invalid manifest state")
        if self.complete:
            self.verify_file(self.final, self.records[-1])
        else:
            for record in self.records:
                self.verify_file(self.fragment(record["unit"]), record)

    @property
    def complete(self):
        return bool(self.records and self.records[-1]["unit"] == "__final__")

    @property
    def next_unit(self):
        return None if self.complete or len(self.records) == len(self.units) else self.units[len(self.records)]

    def fragment(self, unit):
        return self.root / f"part-{unit}.parquet"

    def verify_file(self, path, record):
        require(path.is_file() and path.stat().st_size == record["bytes"]
                and sha256(path) == record["sha256"], f"Invalid file: {path}")
        pf = pq.ParquetFile(path)
        require(pf.schema_arrow.equals(self.schema, check_metadata=True)
                and pf.metadata.num_rows == record["rows"], f"Invalid metadata: {path}")

    def record(self, unit, path, rows):
        entry = dict(unit=unit, rows=rows, sha256=sha256(path),
                     bytes=path.stat().st_size, state="PASS")
        self.verify_file(path, entry)
        updated = self.records + [entry]
        atomic_table(pa.Table.from_pylist(updated, schema=MANIFEST_SCHEMA),
                     self.manifest)
        self.records = updated

    def write_unit(self, unit, table):
        require(unit == self.next_unit, "Not the next unconfirmed unit")
        require(table.schema.equals(self.schema, check_metadata=True), "Schema mismatch")
        path = self.fragment(unit)
        # An orphan from an interrupted commit is not authoritative.
        atomic_table(table, path, self.codec, self.level, self.batch)
        self.record(unit, path, len(table))

    def consolidate(self, cleanup=False):
        require(self.next_unit is None, "Pending units")
        if not self.complete:
            required = 2 * sum(r["bytes"] for r in self.records) + 64 * 1024**2
            require(shutil.disk_usage(self.root).free >= required,
                    "Insufficient consolidation disk space")
            temp = self.final.with_name("dataset.parquet.tmp")
            options = dict(compression=self.codec)
            if self.level is not None:
                options["compression_level"] = self.level
            started = time.perf_counter()
            with pq.ParquetWriter(temp, self.schema, **options) as writer:
                for pos, record in enumerate(self.records, 1):
                    path = self.fragment(record["unit"])
                    self.verify_file(path, record)
                    for batch in pq.ParquetFile(path).iter_batches(batch_size=self.batch):
                        writer.write_batch(batch, row_group_size=self.batch)
                    progress("Consolidação " + record["unit"], pos, len(self.units), started)
            sync_file(temp)
            # Compare exact values, independent of physical row-group boundaries.
            self.compare_final(temp)
            atomic_replace(temp, self.final)
            self.record("__final__", self.final, sum(r["rows"] for r in self.records))
        self.verify_file(self.final, self.records[-1])
        require(pq.read_table(self.manifest).to_pylist() == self.records,
                'Final manifest readback mismatch')
        if cleanup:
            # Only manifest-confirmed redundant fragments may be deleted.
            for record in self.records[:-1]:
                path = self.fragment(record["unit"])
                if path.exists():
                    self.verify_file(path, record)
                    path.unlink()
        return self.final

    def compare_final(self, path):
        def fragments():
            for record in self.records:
                yield from pq.ParquetFile(self.fragment(record["unit"])).iter_batches(
                    batch_size=self.batch)
        a, b = iter(fragments()), iter(pq.ParquetFile(path).iter_batches(batch_size=self.batch))
        x, y = next(a, None), next(b, None)
        i = j = 0
        while x is not None and y is not None:
            n = min(len(x)-i, len(y)-j)
            require(x.slice(i,n).equals(y.slice(j,n)), "Final content mismatch")
            i += n
            j += n
            if i == len(x):
                x, i = next(a,None), 0
            if j == len(y):
                y, j = next(b,None), 0
        require(x is None and y is None, "Final row count mismatch")


def publication_fixture():
    """Directed regression of the original persistence module, no market data."""
    from tempfile import TemporaryDirectory
    from datetime import datetime, timezone
    from uuid import uuid4
    started=time.perf_counter()
    root=Path(__file__).resolve().parents[2]/"artifacts"/"predictive"/"pred05_publication_regression"/(
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    checks=[];status="FAIL";error=""
    def passed(name):
        checks.append(dict(check=name,status="PASS"))
        progress("Regressao de publicacao",len(checks),6,started)
    def failure(code):
        exc=PermissionError("simulated sharing violation")
        exc.winerror=code
        return exc
    try:
        with TemporaryDirectory(dir=root) as tmp:
            d=Path(tmp);source=d/"source";target=d/"target"
            source.write_bytes(b"new");target.write_bytes(b"old")
            calls=[];waits=[]
            def transient(a,b):
                calls.append(1)
                if len(calls)<=2: raise failure(32 if len(calls)==1 else 33)
                os.replace(a,b)
            atomic_replace(source,target,replace=transient,sleep=waits.append)
            require(len(calls)==3 and waits==[.05,.1] and not source.exists()
                    and target.read_bytes()==b"new","Transient retry")
            passed("transient_32_33")
            source.write_bytes(b"next");waits=[]
            def persistent(a,b): raise failure(32)
            try: atomic_replace(source,target,replace=persistent,sleep=waits.append)
            except PermissionError as exc: require(exc.winerror==32,"Persistent error")
            else: raise ValueError("Persistent lock accepted")
            require(len(waits)==9 and sum(waits)<=15 and source.read_bytes()==b"next"
                    and target.read_bytes()==b"new","Bounded failure preserves files")
            passed("persistent_lock")
            waits=[]
            def denied(a,b): raise failure(5)
            try: atomic_replace(source,target,replace=denied,sleep=waits.append)
            except PermissionError as exc: require(exc.winerror==5,"Access denial")
            else: raise ValueError("Access denial swallowed")
            require(not waits and source.exists(),"Unexpected retry")
            passed("nontransient_error")
            table=pa.table({"key":[1,2],"value":[1.,2.]})
            path=d/"resources.parquet"
            atomic_table(table,path)
            require(pq.read_table(path).equals(table,check_metadata=True)
                    and not path.with_name(path.name+".tmp").exists(),"Atomic readback")
            passed("atomic_table")
            updated=pa.table({"key":[3,4],"value":[3.,4.]})
            atomic_table(updated,path)
            require(pq.read_table(path).equals(updated,check_metadata=True),"Atomic replacement")
            passed("existing_destination")
            run=ParquetRun(d/"checkpoint",["a","b"],table.schema,"publication_fixture")
            run.write_unit("a",table);run.write_unit("b",updated)
            final=run.consolidate(cleanup=True)
            require(pq.read_table(final).equals(pa.concat_tables([table,updated]),check_metadata=True)
                    and ParquetRun(d/"checkpoint",["a","b"],table.schema,"publication_fixture").complete,
                    "Consolidation and reentry")
            passed("consolidation_reentry")
        status="PASS"
    except Exception as exc:
        error=repr(exc);raise
    finally:
        if checks: atomic_table(pa.Table.from_pylist(checks),root/"checks.parquet")
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,checks=len(checks),
            platform=os.name,market_fits=0,elapsed_seconds=time.perf_counter()-started,
            source_sha256=sha256(Path(__file__)))]),root/"report.parquet")
        print(root,status,flush=True)


if __name__=="__main__":
    import argparse
    parser=argparse.ArgumentParser()
    parser.add_argument("--publication-test",action="store_true",required=True)
    parser.parse_args()
    publication_fixture()
