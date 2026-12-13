"""PRED-02R: direction and future range, five independently masked horizons."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import json
import sys
import time

import numpy as np
import pandas as pd
import pyarrow
from numpy.lib.stride_tricks import sliding_window_view
from build_supervised_dataset import ROOT, M1, FEATURES, META, X, EXPECTED, hashes, require, progress

HORIZONS = (5, 15, 30, 60, 240)
LEGACY = ROOT / "data/predictive/pred02/20261213T195014Z_5b355a4f/supervised.parquet"
INPUTS = {"m1": M1, "features": FEATURES, "legacy": LEGACY}
BLOBS = {**EXPECTED, "legacy": "25f5f8cbbd1dd995cc03edc7e40dfff55f9606c0"}
COLUMNS = META + X + ["prediction_time"] + [
    f"{field}_{h}" for h in HORIZONS for field in
    ("eligible", "target_index", "target_time", "direction", "amplitude")]


def build(m1, features, on_horizon=None):
    require(len(X) == len(set(X)) == 50 and len(COLUMNS) == 84,
            "Manifesto inválido")
    require(not features.columns.duplicated().any() and
            set(features.columns) == set(META+X), "Esquema de features inválido")
    times = pd.to_datetime(m1["datetime"])
    require(times.notna().all() and times.is_monotonic_increasing
            and times.is_unique and times.dt.tz is None, "Relógio inválido")
    o, high, low, c = m1[["open","high","low","close"]].to_numpy(dtype=np.float64).T
    require(np.isfinite([o,high,low,c]).all() and
            (high>=np.maximum(o,c)).all() and (low<=np.minimum(o,c)).all()
            and (high>=low).all(), "OHLC inválido")
    seg = (times.diff()!=pd.Timedelta(minutes=1)).cumsum().to_numpy()
    f = features.loc[features.scale.eq("M15"),META+X].copy()
    for k in ("start_index","end_index","segment_id","observations"):
        require(pd.api.types.is_integer_dtype(f[k]) and f[k].notna().all(),
                f"Metadado inválido: {k}")
    f = f.sort_values("end_index").reset_index(drop=True)
    i = f.end_index.to_numpy(dtype=np.int64)
    a = f.start_index.to_numpy(dtype=np.int64)
    expected = np.arange(14,len(m1))
    expected = expected[seg[expected]==seg[expected-14]]
    require(len(i)>0 and np.array_equal(i,expected) and np.array_equal(a,i-14),
            "Universo M15 inválido")
    require(f.window_id.is_unique and f.end_index.is_unique and
            f.window_id.tolist()==[f"M15_{j:09d}" for j in a] and
            np.array_equal(f.segment_id.to_numpy(),seg[i]) and
            f.observations.eq(15).all(), "Chaves ou segmentos inválidos")
    require(np.array_equal(pd.to_datetime(f.window_start).to_numpy(),times.iloc[a].to_numpy())
            and np.array_equal(pd.to_datetime(f.window_end).to_numpy(),times.iloc[i].to_numpy()),
            "Datas das features divergentes")
    require(all(pd.api.types.is_numeric_dtype(f[k]) for k in X)
            and np.isfinite(f[X].to_numpy(dtype=np.float64)).all(), "Features inválidas")
    f["prediction_time"] = times.iloc[i].to_numpy()+np.timedelta64(1,"m")
    counts = {}
    previous = np.ones(len(f),dtype=bool)
    previous_amp = np.zeros(len(f))
    for pos,h in enumerate(HORIZONS,1):
        t = i+h
        available = t<len(m1)
        valid = np.zeros(len(i),dtype=bool)
        valid[available] = seg[t[available]]==seg[i[available]]
        require(not (valid & ~previous).any(), "Máscaras não aninhadas")
        j, end = i[valid],t[valid]
        direction = np.sign(c[end]-c[j]).astype(np.int8)
        # Contiguous windows, indexed by first FUTURE bar, not prediction bar.
        amp = (sliding_window_view(high,h)[j+1].max(axis=1) -
               sliding_window_view(low,h)[j+1].min(axis=1)) if len(j) else np.empty(0)
        require(np.isfinite(amp).all() and (amp>=0).all() and
                (amp>=previous_amp[valid]).all(), "Amplitude inválida ou não aninhada")
        f[f"eligible_{h}"] = valid
        ti = pd.array([pd.NA]*len(f),dtype="Int64")
        ti[valid] = end
        f[f"target_index_{h}"] = ti
        tt = pd.Series(pd.NaT,index=f.index,dtype=f.prediction_time.dtype)
        tt.loc[valid] = times.iloc[end].to_numpy()+np.timedelta64(1,"m")
        f[f"target_time_{h}"] = tt
        d = pd.array([pd.NA]*len(f),dtype="Int8")
        d[valid] = direction
        f[f"direction_{h}"] = d
        ranges = np.full(len(f),np.nan)
        ranges[valid] = amp
        f[f"amplitude_{h}"] = ranges
        cols = [f"{k}_{h}" for k in ("target_index","target_time","direction","amplitude")]
        require(f.loc[~valid,cols].isna().all().all() and
                f.loc[valid,cols].notna().all().all(), "Nulidade incompatível com máscara")
        require((f.loc[valid,f"target_time_{h}"]-f.loc[valid,"prediction_time"]
                 ==pd.Timedelta(minutes=h)).all(), "Horizonte temporal inválido")
        dev = end<10000
        counts[str(h)] = {"eligible":int(valid.sum()),
                          "excluded_end":int((~available).sum()),
                          "excluded_gap":int((available & ~valid).sum()),
                          "development_eligible":int(dev.sum()),
                          "development_direction_counts":{str(k):int((direction[dev]==k).sum()) for k in (-1,0,1)},
                          "development_zero_amplitude":int((amp[dev]==0).sum())}
        require(sum(counts[str(h)][k] for k in ("eligible","excluded_end","excluded_gap"))
                ==len(f), "Contagens divergentes")
        previous, previous_amp = valid,ranges
        if on_horizon is not None:
            on_horizon(pos,h)
    require(f.columns.tolist()==COLUMNS,"Ordem do esquema divergente")
    return f,counts


def compare_legacy(f, legacy):
    old = legacy.sort_values("end_index").reset_index(drop=True)
    new = f.loc[f.eligible_5].reset_index(drop=True)
    require(old.window_id.is_unique and old.window_id.tolist()==new.window_id.tolist(),
            "Máscara M5 divergente da referência")
    for k in ("end_index","start_index","prediction_time"):
        require(np.array_equal(old[k].to_numpy(),new[k].to_numpy()),f"M5 divergente: {k}")
    require(np.array_equal(old.target_index.to_numpy(),new.target_index_5.to_numpy(dtype=np.int64))
            and np.array_equal(old.target_time.to_numpy(),new.target_time_5.to_numpy())
            and np.array_equal(np.sign(old.target_displacement.to_numpy()),
                               new.direction_5.to_numpy(dtype=np.int8)),
            "Alinhamento ou direção M5 divergente")


def self_test():
    n = 600
    t = pd.Series(pd.date_range("2026-01-01",periods=n,freq="min"))
    t.iloc[300:] += pd.Timedelta(minutes=10)
    c = 100+np.sin(np.arange(n)/7)*4
    c[19] = c[14]
    high,low = c+1,c-1
    high[14] = 1000 # must not enter future amplitude for i=14
    m = pd.DataFrame(dict(datetime=t,open=c,high=high,low=low,close=c))
    rows = []
    for a,b,s in ((0,300,1),(300,600,2)):
        for i in range(a+14,b):
            rows.append([f"M15_{i-14:09d}","M15",s,t.iloc[i-14],t.iloc[i],i-14,i,15]+[float(i)]*50)
    features = pd.DataFrame(rows,columns=META+X)
    f,counts = build(m,features)
    require(len(f)==572 and f.iloc[0].direction_5==0,"Fixture: universo/neutro")
    for h in HORIZONS:
        require(counts[str(h)]["eligible"]==2*(286-h) and
                counts[str(h)]["excluded_gap"]==h and
                counts[str(h)]["excluded_end"]==h,"Fixture: contagens")
        for row in f.itertuples(index=False):
            i = row.end_index
            valid = i+h<(300 if i<300 else 600)
            require(getattr(row,f"eligible_{h}")==valid,"Fixture: máscara")
            if valid:
                require(getattr(row,f"amplitude_{h}")==max(high[i+1:i+h+1])-min(low[i+1:i+h+1])
                        and getattr(row,f"direction_{h}")==np.sign(c[i+h]-c[i]),
                        "Fixture: amplitude/direção direta")
    bad = m.copy()
    bad.loc[0,"high"] = bad.loc[0,"low"]-1
    try:
        build(bad,features)
    except ValueError as exc:
        require(str(exc)=="OHLC inválido","Fixture: falha inesperada")
    else:
        raise ValueError("Fixture: OHLC incorreto aceito")


def main():
    started = time.perf_counter()
    run = ROOT/"data/predictive/pred02r"/(
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True,exist_ok=False)
    report = dict(unit="PRED-02R",schema=1,status="FAIL",horizons=list(HORIZONS),
                  lookback=15,feature_columns=X,columns=COLUMNS,split=None,
                  timestamp_convention="MT5 opening + 1 minute; timezone unspecified",
                  development_limit=10000,checks={},python=sys.version,
                  numpy=np.__version__,pandas=pd.__version__,pyarrow=pyarrow.__version__)
    try:
        progress("Preparação",0,9,started)
        self_test()
        report["checks"]["synthetic_alignment"] = "PASS"
        progress("Fixture verificada",1,9,started)
        report["inputs"] = {k:hashes(v) for k,v in INPUTS.items()}
        require(all(report["inputs"][k]["git_blob"]==v for k,v in BLOBS.items()),
                "Entradas divergentes dos blobs aprovados")
        report["code"] = {k:hashes(Path(__file__).with_name(k)) for k in
                          ("build_multihorizon_dataset.py","build_supervised_dataset.py")}
        m = pd.read_parquet(M1)
        features = pd.read_parquet(FEATURES,filters=[("scale","==","M15")])
        require(len(m)==100000 and len(features)==98978,"Dimensões de origem divergentes")
        progress("Entradas verificadas",2,9,started)
        f,counts = build(m,features,lambda n,h:progress(f"Alvos M{h}",2+n,9,started))
        report["counts"] = counts
        report["m15_candidates"] = len(f)
        mask = f[[f"eligible_{h}" for h in HORIZONS]]
        report["all_horizons_eligible"] = int(mask.all(axis=1).sum())
        report["any_horizon_eligible"] = int(mask.any(axis=1).sum())
        report["no_horizon_eligible"] = int((~mask.any(axis=1)).sum())
        report["checks"]["schema_support_masks"] = "PASS"
        legacy = pd.read_parquet(LEGACY,columns=["window_id","start_index","end_index",
                            "prediction_time","target_index","target_time","target_displacement"])
        compare_legacy(f,legacy)
        report["checks"]["legacy_m5_equivalence"] = "PASS"
        progress("Equivalência M5",8,9,started)
        path = run/"supervised_multihorizon.parquet"
        f.to_parquet(path,index=False,compression="zstd")
        restored = pd.read_parquet(path)
        pd.testing.assert_frame_equal(f,restored,check_exact=True)
        require(all(hashes(v)==report["inputs"][k] for k,v in INPUTS.items()),
                "Entrada alterada durante execução")
        report["output"] = dict(file=path.name,rows=len(restored),columns=len(restored.columns),
                                **hashes(path))
        report["checks"]["artifact_readback"] = "PASS"
        report["status"] = "PASS"
    except Exception as exc:
        report["error"] = repr(exc)
        raise
    finally:
        report["wall_seconds"] = time.perf_counter()-started
        (run/"report.json").write_text(json.dumps(report,indent=2,ensure_ascii=False,
                                                 allow_nan=False),encoding="utf-8")
        print(f"Relatório: {run/'report.json'}",flush=True)
    progress("Verificação concluída",9,9,started)
    print(json.dumps(report["counts"],indent=2),flush=True)


if __name__ == "__main__":
    main()
