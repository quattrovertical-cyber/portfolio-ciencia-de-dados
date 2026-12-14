"""PRED-05.1: bounded monthly target adapter, contract 0.16.
Default command validates only synthetic and legacy development data.
Historical PRED-02R executor is preserved in Git (blob 5bc6291d7a4c11457a4975de78ce8c33bbd7a65b).
"""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import sys
import time
import numpy as np
import pandas as pd
import pyarrow as pa
import pyarrow.parquet as pq
from numpy.lib.stride_tricks import sliding_window_view
from build_supervised_dataset import ROOT, X, META

sys.path.insert(0,str(ROOT/"src/ingestion"))
from parquet_run import ParquetRun, atomic_table, require, sha256, progress

HORIZONS=(5,15,30,60,240)
MINUTE=np.timedelta64(1,"m")
OFFSET=2700304
LIMIT=10000
DATA=ROOT/"data/predictive"
SOURCE=DATA/"pred05_1_ingestion/20261213T232726Z_f3614e4a/dataset.parquet"
FEATURES=DATA/"pred05_1_features/20261213T234806Z_d237edf8/dataset.parquet"
LEGACY=DATA/"pred02r/20261213T205614Z_9b1512f9/supervised_multihorizon.parquet"
EXPECTED={
 SOURCE:"eb050afeb2b8577399ee97937f01f44e8ebeed581b70b0de1dd8318d46386e25",
 FEATURES:"ce5784fbfa10e9c3a281fc5daf1d3a75a4f915402bf2fd9a8b5151339a6d60f2",
 LEGACY:"f52124ee28971dfb3a38d10d4008632d2c0af98d6ba0efff8d6696408621dd32"
}
BASE=DATA/"pred05_1_targets_validation"
FLOATS=("displacement","amplitude","upper_excursion","lower_excursion","path_length","efficiency")
SCHEMA=pa.schema([("window_id",pa.string()),("end_index",pa.int64()),
 ("prediction_time",pa.timestamp("ns")),("reference_close",pa.float64()),("x_finite",pa.bool_())]+[
 (f"{k}_{h}",t) for h in HORIZONS for k,t in
 [("support",pa.bool_()),("target_index",pa.int64()),("target_time",pa.timestamp("ns")),
 ("target_available",pa.timestamp("ns")),("direction",pa.int8())]+
 [(k,pa.float64()) for k in FLOATS]+[("zero_path",pa.bool_())]])
BATCH=2048

def geometry(frame):
    t=frame.datetime.to_numpy(dtype="datetime64[ns]")
    require(len(t)>0 and not np.isnat(t).any() and np.all(np.diff(t)>np.timedelta64(0,"ns")),"Clock")
    o,hi,lo,c=frame[["open","high","low","close"]].to_numpy(dtype=np.float64).T
    require(np.isfinite([o,hi,lo,c]).all() and np.all(hi>=np.maximum(o,c))
            and np.all(lo<=np.minimum(o,c)),"OHLC")
    seg=np.r_[0,np.cumsum(np.diff(t)!=MINUTE)]
    return t,seg,hi,lo,c

def frame_targets(frame, features, offset, first, stop):
    """Bounded frame with 14 prior and up to 240 future bars.
    first/stop are local origin bounds; frame end is the permitted data boundary.
    """
    t,seg,hi,lo,c=geometry(frame)
    require(0<=first<=stop<=len(t),"Origin bounds")
    i=np.arange(max(14,first),stop,dtype=np.int64)
    i=i[seg[i]==seg[i-14]]
    f=features.reset_index(drop=True)
    require(np.array_equal(f.end_index.to_numpy(),i+offset)
            and np.array_equal(f.start_index.to_numpy(),i+offset-14)
            and f.window_id.tolist()==[f"M15_{j:09d}" for j in i+offset-14]
            and f.scale.eq("M15").all() and f.observations.eq(15).all()
            and np.array_equal(f.window_start.to_numpy(dtype="datetime64[ns]"),t[i-14])
            and np.array_equal(f.window_end.to_numpy(dtype="datetime64[ns]"),t[i]),"M15 keys/support")
    # Global segment numbering may differ by a constant in a bounded frame.
    require(len(i)==0 or np.all(f.segment_id.to_numpy()-seg[i]==f.segment_id.iloc[0]-seg[i[0]]),"Segments")
    finite=np.isfinite(f[X].to_numpy(dtype=np.float64)).all(axis=1)
    data=dict(window_id=f.window_id.tolist(),end_index=i+offset,
              prediction_time=t[i]+MINUTE,reference_close=c[i],x_finite=finite)
    prev=np.ones(len(i),dtype=bool)
    prev_values=None
    deltas=np.abs(np.diff(c))
    for h in HORIZONS:
        valid=i+h<len(t)
        valid[valid]=seg[i[valid]+h]==seg[i[valid]]
        require(not np.any(valid&~prev),"Nested support")
        j=i[valid]
        end=j+h
        d=c[end]-c[j]
        values=np.empty((len(j),6),dtype=np.float64)
        for a in range(0,len(j),BATCH):
            b=min(a+BATCH,len(j)); q=j[a:b]
            high=sliding_window_view(hi,h)[q+1].max(axis=1)
            low=sliding_window_view(lo,h)[q+1].min(axis=1)
            path=sliding_window_view(deltas,h)[q].sum(axis=1)
            disp=d[a:b]
            eff=np.divide(np.abs(disp),path,out=np.zeros_like(path),where=path>0)
            # Roundoff only; values beyond a tight tolerance are rejected.
            require(np.all(eff<=1+1e-12),"Efficiency arithmetic")
            values[a:b]=np.column_stack((disp,high-low,np.maximum(0,high-c[q]),
                         np.maximum(0,c[q]-low),path,np.minimum(eff,1)))
        D,A,U,V,P,E=values.T
        require(np.isfinite(values).all() and np.all(values[:,1:]>=0)
                and np.all(D<=U) and np.all(D>=-V)
                and np.all(A<=U+V+1e-10) and np.all(E<=1)
                and np.all(D[P==0]==0),"Target invariants")
        full=np.full((len(i),6),np.nan)
        full[valid]=values
        if prev_values is not None:
            require(np.all(full[valid,1:4]>=prev_values[valid,1:4]),"Nested extrema")
        data[f"support_{h}"]=valid
        def nullable(v,kind):
            out=np.zeros(len(i),dtype=v.dtype); out[valid]=v
            return pa.array(out,mask=~valid,type=kind)
        data[f"target_index_{h}"]=nullable(end+offset,pa.int64())
        data[f"target_time_{h}"]=nullable(t[end],pa.timestamp("ns"))
        data[f"target_available_{h}"]=nullable(t[end]+MINUTE,pa.timestamp("ns"))
        data[f"direction_{h}"]=nullable(np.sign(D).astype(np.int8),pa.int8())
        for col,v in zip(FLOATS,values.T):
            data[f"{col}_{h}"]=nullable(v,pa.float64())
        data[f"zero_path_{h}"]=nullable(P==0,pa.bool_())
        prev,prev_values=valid,full
    table=pa.Table.from_pydict(data,schema=SCHEMA)
    require(len(SCHEMA)==65 and table.schema.equals(SCHEMA,check_metadata=True),"Contract schema")
    for h in HORIZONS:
        mask=table[f"support_{h}"].combine_chunks().to_numpy(zero_copy_only=False)
        for k in ("target_index","target_time","target_available","direction",*FLOATS,"zero_path"):
            require(np.array_equal(table[f"{k}_{h}"].is_null().to_numpy(zero_copy_only=False),~mask),"Null mask")
    return table

def scalar_check(table,frame,offset):
    t,seg,hi,lo,c=geometry(frame)
    for row in table.to_pylist():
        i=row["end_index"]-offset
        for h in HORIZONS:
            valid=i+h<len(t) and seg[i+h]==seg[i]
            require(row[f"support_{h}"]==valid,"Scalar support")
            fields=["target_index","target_time","target_available","direction",*FLOATS,"zero_path"]
            if not valid:
                require(all(row[f"{k}_{h}"] is None for k in fields),"Null support")
                continue
            d=c[i+h]-c[i]
            high=max(hi[i+1:i+h+1]); low=min(lo[i+1:i+h+1])
            path=sum(abs(c[j]-c[j-1]) for j in range(i+1,i+h+1))
            expect=(d,high-low,max(0,high-c[i]),max(0,c[i]-low),path,abs(d)/path if path else 0)
            require(np.allclose([row[f"{k}_{h}"] for k in FLOATS],expect,rtol=1e-12,atol=1e-10)
                    and row[f"direction_{h}"]==np.sign(d)
                    and row[f"zero_path_{h}"]==(path==0)
                    and row[f"target_index_{h}"]==offset+i+h
                    and np.datetime64(row[f"target_time_{h}"],"ns")==t[i+h]
                    and np.datetime64(row[f"target_available_{h}"],"ns")==t[i+h]+MINUTE,"Scalar targets")

def fixture(root):
    t=pd.date_range("2025-12-31 21:00",periods=900,freq="min").to_numpy(dtype="datetime64[ns]",copy=True)
    t[450:]+=np.timedelta64(10,"m")
    c=np.r_[np.arange(150),np.arange(150)[::-1],np.full(150,100),
            np.tile([99.,101.],225)]+100.
    hi=c+1; lo=c-1
    hi[14]=1000
    frame=pd.DataFrame(dict(datetime=t,open=c,high=hi,low=lo,close=c))
    _,seg,_,_,_=geometry(frame)
    i=np.arange(14,len(t)); i=i[seg[i]==seg[i-14]]
    rows=[[f"M15_{j-14:09d}","M15",int(seg[j])+1,t[j-14],t[j],j-14,j,15]+[float(j)]*50 for j in i]
    f=pd.DataFrame(rows,columns=META+X)
    f.loc[0,X[0]]=np.nan
    whole=frame_targets(frame,f,0,0,len(t))
    scalar_check(whole,frame,0)
    require(not whole["x_finite"][0].as_py() and whole["support_5"][0].as_py(),"Finite X independent")
    rows={r["end_index"]:r for r in whole.to_pylist()}
    require(rows[14]["direction_5"]==1 and rows[14]["efficiency_5"]==1
            and rows[160]["direction_5"]==-1 and rows[160]["efficiency_5"]==1
            and rows[310]["zero_path_5"] and rows[310]["efficiency_5"]==0
            and rows[310]["amplitude_5"]==2 and rows[470]["efficiency_5"]<1
            and not rows[449]["support_5"] and rows[14]["amplitude_5"]==6
            and rows[14]["upper_excursion_5"]==6 and rows[14]["lower_excursion_5"]==0,
            "Directed fixture cases")
    for a,b in ((0,180),(180,450),(464,900)):
        for h in HORIZONS:
            actual=sum(bool(r[f"support_{h}"] and r["x_finite"] and r["end_index"]-14>=a
                        and r["end_index"]+h<b and r["end_index"]+1<b) for r in rows.values())
            expected=sum(bool(j-14>=a and j+h<b and j+1<b and j+h<len(t)
                         and seg[j+h]==seg[j] and j!=14) for j in i)
            require(actual==expected,"Partition fixture")
    # Cut at civil month boundary, retain both halos and test exact equivalence.
    cut=int(np.searchsorted(t,np.datetime64("2026-01-01")))
    a=frame_targets(frame.iloc[:cut+240],f[f.end_index<cut],0,0,cut)
    b=frame_targets(frame.iloc[cut-14:],f[f.end_index>=cut],cut-14,14,len(t)-cut+14)
    require(pa.concat_tables([a,b]).equals(whole,check_metadata=True),"Monthly halo equivalence")
    run=ParquetRun(root/"fixture",["a","b"],SCHEMA,"targets-fixture-v1")
    run.write_unit("a",a)
    run=ParquetRun(root/"fixture",["a","b"],SCHEMA,"targets-fixture-v1")
    run.write_unit("b",b)
    final=run.consolidate(cleanup=False)
    require(pq.read_table(final).equals(whole,check_metadata=True),"Fixture readback")
    run.consolidate(cleanup=True)
    return len(whole)

def bounded_source(path,columns,lo,hi,index_column=None):
    """Only return permitted slice; row groups may straddle its boundaries.
    No future target values are computed outside the development prefix.
    """
    pf=pq.ParquetFile(path); parts=[]; pos=0
    for g in range(pf.metadata.num_row_groups):
        n=pf.metadata.row_group(g).num_rows
        if index_column is None:
            a=max(lo,pos); b=min(hi,pos+n)
            if a<b: parts.append(pf.read_row_group(g,columns=columns).slice(a-pos,b-a))
        else:
            # Use index metadata to avoid reading feature values in unrelated groups.
            k=pf.read_row_group(g,columns=[index_column])[index_column].combine_chunks().to_numpy()
            mask=(k>=lo)&(k<hi)
            if mask.any():
                parts.append(pf.read_row_group(g,columns=columns).filter(pa.array(mask)))
            if len(k) and k[-1]>=hi: break
        pos+=n
        if index_column is None and pos>=hi: break
    require(bool(parts),"Empty permitted slice")
    return pa.concat_tables(parts).to_pandas()

def development():
    m=bounded_source(SOURCE,["datetime","open","high","low","close"],OFFSET,OFFSET+LIMIT)
    f=bounded_source(FEATURES,META+X,OFFSET+14,OFFSET+LIMIT,"end_index")
    require(len(m)==LIMIT,"Development extent")
    table=frame_targets(m,f,OFFSET,0,len(m))
    scalar_check(table,m,OFFSET)
    legacy=bounded_source(LEGACY,["end_index"],14,LIMIT,"end_index").set_index("end_index")
    new=table.to_pandas()
    require(len(new)==9888 and np.array_equal(new.end_index.to_numpy()-OFFSET,legacy.index.to_numpy()),"Legacy origin universe")
    comparisons=0
    for h in HORIZONS:
        permitted=new.end_index.to_numpy()+h<OFFSET+LIMIT
        ref=bounded_source(LEGACY,["end_index"]+[f"{k}_{h}" for k in ("eligible","direction","amplitude","target_index","target_time")],14,LIMIT-h,"end_index").set_index("end_index")
        ref=ref.reindex(legacy.index)
        mask=ref[f"eligible_{h}"].eq(True).to_numpy(dtype=bool)&permitted
        require(np.array_equal(new[f"support_{h}"].to_numpy(),mask),"Legacy mask")
        require(np.array_equal(new.loc[mask,f"direction_{h}"].to_numpy(),ref.loc[mask,f"direction_{h}"].to_numpy())
                and np.array_equal(new.loc[mask,f"amplitude_{h}"].to_numpy(),ref.loc[mask,f"amplitude_{h}"].to_numpy())
                and np.array_equal(new.loc[mask,f"target_index_{h}"].to_numpy()-OFFSET,ref.loc[mask,f"target_index_{h}"].to_numpy())
                and np.array_equal(new.loc[mask,f"target_available_{h}"].to_numpy(dtype="datetime64[ns]"),ref.loc[mask,f"target_time_{h}"].to_numpy(dtype="datetime64[ns]")),"Legacy D/A alignment")
        comparisons+=int(mask.sum())
    return table,comparisons

def main():
    require(len(sys.argv)==1,"Validation only; full history is not authorized")
    root=BASE/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    root.mkdir(parents=True,exist_ok=False)
    started=time.perf_counter()
    report=dict(status="FAIL",scope="synthetic_and_legacy_development_only",fixture_rows=0,
                development_rows=0,legacy_comparisons=0,sha256="",detail="")
    try:
        report["fixture_rows"]=fixture(root)
        progress("Fixture",1,4,started)
        identity={str(p.relative_to(ROOT)):sha256(p) for p in EXPECTED}
        require(all(identity[str(p.relative_to(ROOT))]==v for p,v in EXPECTED.items()),"Input identity")
        code={str(p.relative_to(ROOT)):sha256(p) for p in [Path(__file__).resolve(),ROOT/"src/predictive/build_supervised_dataset.py",ROOT/"src/ingestion/parquet_run.py"]}
        atomic_table(pa.Table.from_pylist([dict(file=k,sha256=v) for k,v in (identity|code).items()]),root/"identity.parquet")
        atomic_table(pa.table(dict(python=[sys.version],numpy=[np.__version__],pandas=[pd.__version__],pyarrow=[pa.__version__])),root/"environment.parquet")
        progress("Identidades",2,4,started)
        table,n=development()
        report.update(development_rows=len(table),legacy_comparisons=n)
        progress("Legado desenvolvimento",3,4,started)
        atomic_table(table,root/"sample.parquet")
        require(all(sha256(ROOT/k)==v for k,v in (identity|code).items()),"Identity changed")
        report["sha256"]=sha256(root/"sample.parquet")
        report["status"]="PASS"
        progress("Persistencia validada",4,4,started)
    except BaseException as exc:
        report["detail"]=repr(exc)
        raise
    finally:
        report["seconds"]=time.perf_counter()-started
        atomic_table(pa.Table.from_pylist([report]),root/"report.parquet")
        print(report,flush=True)
        print("Relatorio:",root/"report.parquet",flush=True)

if __name__=="__main__":
    main()
