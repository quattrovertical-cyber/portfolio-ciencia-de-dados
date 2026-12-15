"""PRED-04R: first market fit, strictly limited to development support."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import json
import sys
import time
import numpy as np
import pandas as pd
import pyarrow
import sklearn
from build_supervised_dataset import ROOT, X, hashes, progress, require
from neural_multihorizon import MultihorizonMLP, HORIZONS
from probabilistic_baselines import DirectionReference, AmplitudeReference, direction_metrics, amplitude_metrics
from check_neural_multihorizon import portable
from check_probabilistic_baselines import portable_direction, portable_amplitude

DATA = ROOT/"artifacts/predictive/pred02r/20261213T205614Z_9b1512f9/supervised_multihorizon.parquet"
EXPECTED = dict(git_blob="765c33d04d496b9027c8567f80f27d603c21656f",
                sha256="f52124ee28971dfb3a38d10d4008632d2c0af98d6ba0efff8d6696408621dd32")
CONFIG = dict(hidden=16,learning_rate=.01,epochs=100,batch_size=128,
              seed=20261213,activation="tanh")
KEYS = ["window_id","start_index","end_index","prediction_time"]
DEV_COUNTS = [9848,9768,9648,9408,7968]
APPROVED_CODE = {
    "neural_multihorizon.py": ("d838c18ec450a5adc9d4c2f2da23191e09eba815","1596bb2adcfca3efaf4fc48236f968e028af3b38"),
    "check_neural_multihorizon.py": ("709094a2cbdd36957cbb0b6d47d808c6f123e144","b4f8a292299065bc5fec93bd1b504d03712f10b1"),
    "neural_model.py": ("b764d84ef1f6805f79d41979909f14206363606e","95c19c14a15672f0e48c2995ba3b8e669ef25a11"),
    "probabilistic_baselines.py": ("ae8e90adb94f15e6525b4abd33f51ca075b2f0db","7c37d900a2d530d0d9ae5d35ffa9f15e1badb835"),
    "check_probabilistic_baselines.py": ("1a9ba36a0d1fefd2c38036a462530b9da3f3c0f7","e98ed3bab18c851261738badcffc2d4d1c0a70ff"),
    "baselines.py": ("6d841ad22dec8b683f273300569e3ebe1c5fd371","8154ec01f463d5dc19af69309596d0d93293a75e"),
    "build_supervised_dataset.py": ("5808756906507bf5680a5c64b52e732415429bb6","54573bd90b16d9b5dc0ad7573a2abc4502c02639")
}


def write_json(path,value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False),encoding="utf-8")
    require(json.loads(path.read_text(encoding="utf-8"))==value,"JSON readback failed")


def load_partitions():
    # Read only eligible targets with complete development support, per horizon.
    # Do not materialize longer-horizon targets beyond the prefix on short-horizon rows.
    base = pd.read_parquet(DATA,columns=KEYS+X,filters=[("end_index","<",10000)])
    require(base.window_id.is_unique and base.end_index.is_unique and
            base.end_index.is_monotonic_increasing and
            (base.start_index>=0).all() and (base.end_index<10000).all() and
            (base.end_index-base.start_index==14).all(),"Invalid development keys")
    require(np.isfinite(base[X].to_numpy(dtype=float)).all(),"Nonfinite features")
    base = base.set_index("window_id",drop=False)
    d = np.full((len(base),5),np.nan)
    a = np.full_like(d,np.nan)
    masks = {k:np.zeros(d.shape,dtype=bool) for k in ("train","diagnostic")}
    counts = {}
    for j,h in enumerate(HORIZONS):
        ti,tt,di,am = [f"{k}_{h}" for k in ("target_index","target_time","direction","amplitude")]
        v = pd.read_parquet(DATA,columns=KEYS+[ti,tt,di,am,f"eligible_{h}"],
                            filters=[(ti,"<",10000),(f"eligible_{h}","==",True)])
        require(len(v)==DEV_COUNTS[j] and v.window_id.is_unique,"Development coverage mismatch")
        ix = base.index.get_indexer(v.window_id)
        require((ix>=0).all(),"Missing feature keys")
        for k in KEYS:
            require(np.array_equal(base.iloc[ix][k].to_numpy(),v[k].to_numpy()),"Key mismatch")
        require((v[ti]-v.end_index==h).all() and (v[ti]<10000).all() and
                (v[tt]-v.prediction_time==pd.Timedelta(minutes=h)).all(),"Invalid target support")
        yd = v[di].to_numpy(dtype=float)
        ya = v[am].to_numpy(dtype=float)
        require(np.isin(yd,[-1,0,1]).all() and np.isfinite(ya).all() and (ya>=0).all(),"Invalid targets")
        train = (v[ti]<8000).to_numpy(dtype=bool)
        diag = (v.start_index>=8000).to_numpy(dtype=bool)
        require(train.any() and diag.any() and not (train&diag).any(),"Invalid split")
        for label,keep in (("train",train),("diagnostic",diag)):
            masks[label][ix[keep],j] = True
            d[ix[keep],j],a[ix[keep],j] = yd[keep],ya[keep]
        counts[str(h)] = dict(prefix=len(v),train=int(train.sum()),diagnostic=int(diag.sum()),
                              purged_crossing=int((~(train|diag)).sum()),
                              train_support=[int(v.loc[train,"start_index"].min()),int(v.loc[train,ti].max())],
                              diagnostic_support=[int(v.loc[diag,"start_index"].min()),int(v.loc[diag,ti].max())])
    require(not (masks["train"].any(1)&masks["diagnostic"].any(1)).any(),"Row overlap")
    return base.reset_index(drop=True),d,a,masks,counts


def main():
    started = time.perf_counter()
    run = ROOT/"artifacts/predictive/pred04r_market"/(
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True,exist_ok=False)
    report = dict(unit="PRED-04R",schema=1,status="FAIL",scope="market_development_only",
                  configuration=CONFIG,train_interval=[0,8000],diagnostic_interval=[8000,10000],
                  future_oos_minimum_start=10000,horizons=list(HORIZONS),feature_columns=X,
                  checks={},python=sys.version,numpy=np.__version__,pandas=pd.__version__,
                  pyarrow=pyarrow.__version__,sklearn=sklearn.__version__)
    try:
        progress("Identidades",0,5,started)
        report["input"] = hashes(DATA)
        require(report["input"]==EXPECTED,"Dataset identity mismatch")
        report["code"] = {k:hashes(Path(__file__).with_name(k)) for k in
                          ("train_multihorizon_initial.py",*APPROVED_CODE)}
        require(all(report["code"][k]["git_blob"] in v for k,v in APPROVED_CODE.items()),
                "Approved code identity mismatch")
        report["checks"]["identity"] = "PASS"
        base,d,a,masks,report["counts"] = load_partitions()
        x = base[X].to_numpy(dtype=float)
        tr = masks["train"]
        keep = tr.any(1)
        report["training_rows"] = int(keep.sum())
        report["diagnostic_rows"] = int(masks["diagnostic"].any(1).sum())
        report["checks"]["causal_partitions"] = "PASS"
        progress("Partições verificadas",1,5,started)
        model = MultihorizonMLP(**CONFIG)
        training_started = time.perf_counter()
        model.fit(x[keep],d[keep],a[keep],tr[keep],
                  on_epoch=lambda e,t,l:progress(f"MLP épocas, perda={l:.6f}",e,t,training_started)
                  if e==1 or e%10==0 or e==t else None)
        require(len(model.loss_history_)==100 and np.isfinite(model.loss_history_).all()
                and sum(w.size for w in model.weights_)==1326,"Invalid training state")
        np.testing.assert_array_equal(model.counts_,tr.sum(0))
        np.testing.assert_allclose(model.mean_,x[keep].mean(0),rtol=0,atol=1e-12)
        np.testing.assert_allclose(model.amplitude_scale_,
            [max(np.median(a[tr[:,j],j]),1.) for j in range(5)],rtol=0,atol=1e-12)
        params = dict(feature_columns=X,neural=model.parameters(),references={})
        progress("MLP treinada",2,5,started)
        report["metrics"] = {k:{} for k in masks}
        frames = []
        for j,h in enumerate(HORIZONS):
            k = str(h)
            sel = tr[:,j]
            refs = {"frequency":DirectionReference().fit(x[sel],d[sel,j]),
                    "logistic":DirectionReference(True).fit(x[sel],d[sel,j]),
                    "empirical":AmplitudeReference().fit(x[sel],a[sel,j]),
                    "ridge":AmplitudeReference(True).fit(x[sel],a[sel,j])}
            params["references"][k] = {name:m.parameters() for name,m in refs.items()}
            for label,mask in masks.items():
                ix = mask[:,j]
                xx,yd,ya = x[ix],d[ix,j],a[ix,j]
                p,q = model.predict(xx)
                pp,qq = portable(xx,params["neural"])
                np.testing.assert_allclose(p,pp,rtol=1e-12,atol=1e-12)
                np.testing.assert_allclose(q,qq,rtol=1e-12,atol=1e-12)
                dp = {"neural":p[:,j]}
                aq = {"neural":q[:,j]}
                for name in ("frequency","logistic"):
                    dp[name] = refs[name].predict(xx)
                    np.testing.assert_allclose(dp[name],portable_direction(xx,params["references"][k][name]),rtol=1e-12,atol=1e-12)
                for name in ("empirical","ridge"):
                    aq[name] = refs[name].predict(xx)
                    np.testing.assert_allclose(aq[name],portable_amplitude(xx,params["references"][k][name]),rtol=1e-12,atol=1e-12)
                result = base.loc[ix,KEYS].copy()
                result["partition"],result["horizon"] = label,h
                result["target_index"] = result.end_index+h
                result["target_time"] = result.prediction_time+pd.Timedelta(minutes=h)
                result["direction"],result["amplitude"] = yd.astype(np.int8),ya
                for name,values in dp.items():
                    for c,col in enumerate(("down","neutral","up")):
                        result[f"{name}_p_{col}"] = values[:,c]
                for name,values in aq.items():
                    require((np.diff(values,axis=1)>=0).all(),"Crossed quantiles")
                    for c,col in enumerate(("q10","q50","q90")):
                        result[f"{name}_{col}"] = values[:,c]
                report["metrics"][label][k] = dict(
                    direction={name:direction_metrics(yd,v) for name,v in dp.items()},
                    amplitude={name:amplitude_metrics(ya,v) for name,v in aq.items()})
                frames.append(result)
            progress("Referências e métricas por horizonte",j+1,5,started)
        report["cross_horizon_quantile_inversions"] = {}
        for label,mask in masks.items():
            valid = mask.any(1)
            _,q = model.predict(x[valid])
            mm = mask[valid]
            report["cross_horizon_quantile_inversions"][label] = [
                dict(short=HORIZONS[j],long=HORIZONS[j+1],common=int((mm[:,j]&mm[:,j+1]).sum()),
                     counts=(q[mm[:,j]&mm[:,j+1],j]>q[mm[:,j]&mm[:,j+1],j+1]).sum(0).tolist())
                for j in range(4)]
        report["checks"]["finite_fit_comparable_metrics_portable"] = "PASS"
        progress("Métricas verificadas",3,5,started)
        predictions = pd.concat(frames,ignore_index=True)
        require(not predictions.duplicated(["window_id","horizon"]).any()
                and (predictions.target_index<10000).all(),"Invalid prediction keys")
        require(len(predictions)==sum(v["train"]+v["diagnostic"] for v in report["counts"].values()),
                "Prediction coverage mismatch")
        write_json(run/"parameters.json",params)
        write_json(run/"loss_history.json",dict(weighted_multitask_loss=model.loss_history_))
        predictions.to_parquet(run/"predictions.parquet",index=False,compression="zstd")
        pd.testing.assert_frame_equal(predictions,pd.read_parquet(run/"predictions.parquet"),check_exact=True)
        require(hashes(DATA)==EXPECTED and all(hashes(Path(__file__).with_name(k))==v
                for k,v in report["code"].items()),"Input or code changed")
        report["artifacts"] = {k:hashes(run/k) for k in
                               ("parameters.json","loss_history.json","predictions.parquet")}
        report["prediction_rows"] = len(predictions)
        report["checks"]["artifact_readback"] = "PASS"
        progress("Artefatos verificados",4,5,started)
        report["status"] = "PASS"
    except Exception as exc:
        report["error"] = repr(exc)
        raise
    finally:
        report["wall_seconds"] = time.perf_counter()-started
        write_json(run/"report.json",report)
        print(f"Relatório: {run/'report.json'}",flush=True)
    progress("Concluído",5,5,started)


if __name__=="__main__":
    main()
