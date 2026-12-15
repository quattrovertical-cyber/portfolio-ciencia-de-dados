"""PRED-05.1: causal fold reader; default execution validates metadata and fixtures only."""
from pathlib import Path
from datetime import datetime, timezone
from tempfile import TemporaryDirectory
from uuid import uuid4
import time
import numpy as np
import pyarrow as pa
import pyarrow.parquet as pq
import pyarrow.dataset as ds
from build_multihorizon_dataset import (
    DATA, FEATURES, SOURCE, CALENDAR, AUDIT, FULL_INPUTS, SCHEMA,
    HORIZONS, FLOATS, X, META, require, sha256, progress, atomic_table,
    reconcile,
)
from audit_wfa_support import counts, nanos, MINUTE

TARGETS = DATA / "pred05_1_targets/20261214T175006Z_44159240/dataset.parquet"
TARGET_HASH = "313b451fd48a0ef73282d877cd98de40f36a3ba3f4b38f5e6cec3dd288ae0224"
KEYS = ["window_id", "end_index"]
# Change only in a versioned publication following explicit campaign approval.
MARKET_AUTHORIZED = False
OUT = DATA / "pred05_1_reader_validation"
VALUES = ("direction", *FLOATS, "zero_path")


def canonical_keys(table):
    """Normalize only lossless text representation; reject null or wrong key types."""
    col=table["window_id"]
    require(pa.types.is_string(col.type) or pa.types.is_large_string(col.type)
            or (hasattr(pa.types,"is_string_view") and pa.types.is_string_view(col.type)),
            "Invalid window ID type: "+str(col.type))
    require(col.null_count==0,"Null window ID")
    require(table["end_index"].type==pa.int64() and table["end_index"].null_count==0,
            "Invalid origin key type or null")
    return table.set_column(table.schema.get_field_index("window_id"),
                            "window_id",col.cast(pa.string(),safe=True))


def select_features(path, a, b):
    """Retrospective support only; never consult the target file."""
    a, b = nanos(a), nanos(b)
    require(a < b, "Invalid interval")
    field = ds.field
    f = ((field("window_start") >= pa.scalar(a, type=pa.timestamp("ns")))
         & (field("window_end") < pa.scalar(b-MINUTE, type=pa.timestamp("ns"))))
    table = ds.dataset(path, format="parquet").to_table(
        columns=META+X, filter=f)
    table = canonical_keys(table)
    ids = table["end_index"].to_numpy()
    require(np.all(np.diff(ids)>0), "Feature keys must be ordered and unique")
    ok = np.ones(len(table), dtype=bool)
    for name in X:
        ok &= np.isfinite(table[name].to_numpy())
    return table.filter(pa.array(ok))


def eligible_targets(path, features, h, a, b):
    """Internal partition projection. One horizon, no unmasked target output."""
    require(h in HORIZONS, "Unknown horizon")
    a, b = nanos(a), nanos(b)
    ids = features["end_index"].to_numpy()
    if not len(ids):
        return pa.Table.from_batches([], schema=pa.schema(
            [SCHEMA.field(k) for k in KEYS+[
                f"{v}_{h}" for v in VALUES]]))
    require(np.all(np.diff(ids)>0), "Invalid origin keys")
    field = ds.field
    # Select only origins already admitted by the retrospective feature gate.
    f = (field("end_index").isin(ids)
         & field(f"support_{h}")
         & (field("prediction_time") >= pa.scalar(a, type=pa.timestamp("ns")))
         & (field("prediction_time") < pa.scalar(b, type=pa.timestamp("ns")))
         & (field(f"target_available_{h}") <= pa.scalar(b, type=pa.timestamp("ns")))
         & field("x_finite"))
    cols = KEYS+[f"{v}_{h}" for v in VALUES]
    table = ds.dataset(path, format="parquet").to_table(columns=cols, filter=f)
    table = canonical_keys(table)
    j = table["end_index"].to_numpy()
    idx = np.searchsorted(ids,j)
    require(np.all(idx<len(ids)) and np.array_equal(ids[idx],j)
            and np.all(np.diff(j)>0), "Target key mismatch")
    require(table["window_id"].equals(canonical_keys(features)["window_id"].take(pa.array(idx))),
            "Target window ID mismatch")
    require(all(table[c].null_count==0 for c in cols), "Null eligible target")
    return table


class FoldReader:
    """Explicit IS and OOS prediction interfaces; evaluation requires a receipt.

    Production evaluation remains disabled until the campaign is authorized.
    The fixture can exercise the same association logic using synthetic data.
    This is an API boundary, not an OS-level security sandbox.
    """
    def __init__(self, features, targets, fold, *, synthetic=False):
        self.features, self._targets = Path(features), Path(targets)
        self.fold = dict(fold)
        self.synthetic = synthetic
        require(nanos(fold["is_start"]) < nanos(fold["is_end"])
                == nanos(fold["oos_start"]) < nanos(fold["oos_end"]),
                "Invalid fold boundaries")

    def training(self, h):
        require(self.synthetic or MARKET_AUTHORIZED, "Market training not authorized")
        a,b = self.fold["is_start"],self.fold["is_end"]
        x = select_features(self.features,a,b)
        y = eligible_targets(self._targets,x,h,a,b)
        idx = np.searchsorted(x["end_index"].to_numpy(), y["end_index"].to_numpy())
        return x.take(pa.array(idx)), y

    def prediction_features(self):
        return select_features(self.features,self.fold["oos_start"],self.fold["oos_end"])

    def freeze(self, predictions, path):
        require(self.synthetic or MARKET_AUTHORIZED, "Market prediction persistence not authorized")
        x = self.prediction_features()
        require(all(k in predictions.column_names for k in KEYS)
                and all(predictions[k].equals(x[k]) for k in KEYS),
                "Predictions must cover the admitted origins exactly")
        require(len(predictions.column_names)>len(KEYS), "Missing predictions")
        for k in predictions.column_names:
            if k not in KEYS:
                require(pa.types.is_floating(predictions.schema.field(k).type)
                        and np.isfinite(predictions[k].to_numpy()).all(),
                        "Invalid prediction column")
        path = Path(path)
        require(not path.exists(), "Refuse overwrite")
        atomic_table(predictions,path)
        require(pq.read_table(path).equals(predictions), "Prediction readback")
        return (path,sha256(path))

    def evaluate(self, receipt, h):
        require(self.synthetic or MARKET_AUTHORIZED, "Market evaluation not authorized")
        path,digest = receipt
        require(sha256(path)==digest, "Frozen prediction identity")
        predictions=pq.read_table(path)
        x=self.prediction_features()
        require(all(predictions[k].equals(x[k]) for k in KEYS), "Prediction keys")
        y=eligible_targets(self._targets,x,h,self.fold["oos_start"],self.fold["oos_end"])
        idx=np.searchsorted(predictions["end_index"].to_numpy(),y["end_index"].to_numpy())
        return predictions.take(pa.array(idx)),y


def fixture():
    """Synthetic Parquet: boundary purge, nonfinite X, gap, short/long horizon."""
    n=650
    t=np.datetime64("2020-01-01T00:00","ns")+np.arange(n)*np.timedelta64(1,"m")
    ids=np.arange(14,n,dtype=np.int64)
    f={"window_id":[f"M15_{i-14:09d}" for i in ids],
       "scale":["M15"]*len(ids),"segment_id":np.ones(len(ids),dtype=np.int64),
       "window_start":t[ids-14],"window_end":t[ids],"start_index":ids-14,
       "end_index":ids,"observations":np.full(len(ids),15)}
    for k in X: f[k]=np.ones(len(ids))
    f[X[0]][350-14]=np.nan
    target={"window_id":f["window_id"],"end_index":ids,
            "prediction_time":t[ids]+np.timedelta64(1,"m"),
            "reference_close":np.ones(len(ids)),
            "x_finite":np.isfinite(f[X[0]])}
    for h in HORIZONS:
        ok=(ids+h<n)&~((ids<500)&(ids+h>=500))
        target[f"support_{h}"]=ok
        for k,v in [("target_index",ids+h),
                    ("target_time",t[np.minimum(ids+h,n-1)]),
                    ("target_available",t[np.minimum(ids+h,n-1)]+np.timedelta64(1,"m")),
                    ("direction",np.ones(len(ids),dtype=np.int8)),
                    *[(k,np.ones(len(ids))) for k in FLOATS],
                    ("zero_path",np.zeros(len(ids),dtype=bool))]:
            target[f"{k}_{h}"]=pa.array(v,mask=~ok,type=SCHEMA.field(f"{k}_{h}").type)
    fold=dict(is_start=t[0],is_end=t[300],oos_start=t[300],oos_end=t[600])
    with TemporaryDirectory() as tmp:
        root=Path(tmp); fp=root/"x.parquet"; tp=root/"y.parquet"
        pq.write_table(pa.table(f),fp)
        pq.write_table(pa.Table.from_pydict(target,schema=SCHEMA),tp)
        reader=FoldReader(fp,tp,fold,synthetic=True)
        x=reader.prediction_features()
        i=x["end_index"].to_numpy()
        expected=ids[(ids>=314)&(ids<599)&(ids!=350)]
        require(np.array_equal(i,expected),"Prediction fixture")
        for h in HORIZONS:
            xx,yy=reader.training(h)
            j=xx["end_index"].to_numpy()
            require(np.array_equal(j,ids[ids+h<300]),"IS support fixture")
            require(xx["end_index"].equals(yy["end_index"]),"IS join")
        pred=x.select(KEYS).append_column("synthetic_prediction",pa.array(np.ones(len(x))))
        receipt=reader.freeze(pred,root/"predictions.parquet")
        for h in HORIZONS:
            pp,yy=reader.evaluate(receipt,h)
            expected=i[(i+h<600)&~((i<500)&(i+h>=500))]
            require(np.array_equal(yy["end_index"].to_numpy(),expected)
                    and pp["end_index"].equals(yy["end_index"]),"OOS support fixture")
        try: reader.evaluate((receipt[0],"invalid"),5)
        except ValueError: pass
        else: raise ValueError("Invalid receipt accepted")
        try: FoldReader(fp,tp,fold).evaluate(receipt,5)
        except ValueError: pass
        else: raise ValueError("Market evaluation not blocked")


def main():
    started=time.perf_counter()
    run=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True,exist_ok=False)
    status="FAIL"; error=""; rows=0; identities=[]
    try:
        fixture()
        inputs={k:v for k,v in FULL_INPUTS.items() if k in (SOURCE,FEATURES,CALENDAR,AUDIT)}
        inputs[TARGETS]=TARGET_HASH
        for j,(path,expected) in enumerate(inputs.items(),1):
            actual=sha256(path)
            identities.append(dict(path=str(path.relative_to(DATA)),sha256=actual,expected=expected))
            require(actual==expected,"Input hash mismatch: "+str(path))
            progress("Identidade",j,len(inputs),started)
        # Reuse accepted metadata-only reconciliation; no target value columns.
        rows=reconcile(TARGETS,run,started)
        require(rows==8200,"Audit coverage")
        status="PASS"
    except Exception as exc:
        error=repr(exc)
        raise
    finally:
        if identities: atomic_table(pa.Table.from_pylist(identities),run/"identity.parquet")
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,
            scope="synthetic_and_metadata_only",reconciled=rows,
            elapsed_seconds=time.perf_counter()-started)]),run/"report.parquet")
        print(run,status,flush=True)


if __name__=="__main__":
    main()
