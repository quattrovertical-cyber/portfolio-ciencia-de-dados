"""Frozen PRED-05.1 calendar plan; no market values or targets read."""
from calendar import monthrange
from datetime import datetime, timedelta
from pathlib import Path
import sys
import time

D0 = datetime(2019, 1, 2, 1)
D1 = datetime(2026, 12, 11, 23, 58)
WEEK = timedelta(days=7)


def month_shift(t, n):
    y, m = divmod(t.year * 12 + t.month - 1 + n, 12)
    return t.replace(year=y, month=m+1, day=min(t.day, monthrange(y,m+1)[1]))


def plan():
    earliest = month_shift(D0, 1)
    t = earliest.replace(hour=0, minute=0, second=0, microsecond=0)
    t += timedelta(days=(-t.weekday()) % 7)
    if t < earliest:
        t += WEEK
    anchor = month_shift(t,-1)
    cycle = 0
    rows = []
    k = 0
    while t < D1:
        reset = t > month_shift(anchor,3)
        if reset:
            anchor = month_shift(t,-1)
            cycle += 1
        end = min(t+WEEK,D1)
        for mode,start,cid in (("rolling",month_shift(t,-1),None),
                               ("anchored_cyclic",anchor,cycle)):
            rows.append(dict(mode=mode,k=k,cycle_id=cid,is_start=start,is_end=t,
                             oos_start=t,oos_end=end,partial=end-t<WEEK,
                             reset=reset if cid is not None else False))
        t += WEEK
        k += 1
    return rows


def verify(rows):
    assert month_shift(datetime(2020,1,31),1)==datetime(2020,2,29)
    assert month_shift(datetime(2019,1,31),1)==datetime(2019,2,28)
    rolling=rows[::2]
    incremental=rows[1::2]
    assert rolling[0]["oos_start"]==datetime(2019,2,4)
    assert rolling[-1]["oos_end"]==D1
    assert len(rolling)==len(incremental)
    for k,(r,a) in enumerate(zip(rolling,incremental)):
        assert r["k"]==a["k"]==k
        assert r["oos_start"]==a["oos_start"]==r["is_end"]==a["is_end"]
        assert r["oos_end"]==a["oos_end"]
        assert D0<=r["is_start"]==month_shift(r["is_end"],-1)
        assert D0<=a["is_start"]<=r["is_start"]
        assert a["is_end"]<=month_shift(a["is_start"],3)
        assert a["oos_start"]<a["oos_end"]<=D1
        if k:
            prior=incremental[k-1]
            assert rolling[k-1]["oos_end"]==r["oos_start"]
            assert a["reset"]==(a["is_end"]>month_shift(prior["is_start"],3))
            assert a["cycle_id"]==prior["cycle_id"]+int(a["reset"])
            assert a["is_start"]==(r["is_start"] if a["reset"] else prior["is_start"])
    assert sum(r["partial"] for r in rolling)==1
    return dict(folds_per_mode=len(rolling),complete_per_mode=sum(not r["partial"] for r in rolling),
                partial_per_mode=sum(r["partial"] for r in rolling),cycles=incremental[-1]["cycle_id"]+1,
                resets=sum(r["reset"] for r in incremental),first_oos=rolling[0]["oos_start"],
                last_oos_end=rolling[-1]["oos_end"])


def main():
    rows=plan()
    report=verify(rows)
    print(report)
    # Only the local execution path requires PyArrow.
    import pyarrow as pa
    sys.path.insert(0,str(Path(__file__).resolve().parents[1]/"ingestion"))
    from parquet_run import atomic_table,sha256
    from uuid import uuid4
    from datetime import timezone
    root=Path(__file__).resolve().parents[2]/"artifacts/predictive/pred05_1_calendar"
    root=root/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    start=time.perf_counter()
    atomic_table(pa.Table.from_pylist(rows),root/"folds.parquet")
    report.update(status="PASS",scope="calendar_only",rows=len(rows),
                  sha256=sha256(root/"folds.parquet"),seconds=time.perf_counter()-start)
    atomic_table(pa.Table.from_pylist([report]),root/"report.parquet")
    print(root)


if __name__=="__main__":
    main()
