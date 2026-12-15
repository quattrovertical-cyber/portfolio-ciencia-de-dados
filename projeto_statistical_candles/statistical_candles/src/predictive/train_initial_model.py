"""PRED-04: first approved market fit, development prefix only; no WFA."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import json
import time
import sys

import numpy as np
import pandas as pd
import pyarrow
import sklearn
from baselines import ZeroBaseline, RidgeBaseline, regression_metrics
from neural_model import NeuralRegressor
from build_supervised_dataset import X, hashes, progress, require

ROOT = Path(__file__).resolve().parents[2]
DATA = ROOT / "artifacts/predictive/pred02/20261213T195014Z_5b355a4f/supervised.parquet"
EXPECTED = {"git_blob": "25f5f8cbbd1dd995cc03edc7e40dfff55f9606c0",
            "sha256": "109cafab14d0694723e849bfa7482f25a7e5da7b441da1daebf33e42599d08b9"}
CONFIG = dict(hidden=16, learning_rate=0.01, epochs=100, batch_size=128,
              seed=20261213, activation="tanh")
TARGET = "target_displacement"
KEYS = ["window_id", "start_index", "end_index", "target_index",
        "prediction_time", "target_time"]


def activation_check():
    # Localized regression check for the newly configurable activation.
    rng = np.random.default_rng(20261213)
    z, y = rng.normal(size=(7, 3)), rng.normal(size=7)
    w = (rng.normal(size=(3,4)), rng.normal(size=4),
         rng.normal(size=(4,1)), rng.normal(size=1))
    errors = {}
    for activation in ("tanh", "sigmoid"):
        _, grads = NeuralRegressor.loss_gradients(z, y, w, activation)
        err = 0.0
        for param, grad in zip(w, grads):
            for ix in np.ndindex(param.shape):
                orig = param[ix]
                param[ix] = orig + 1e-6
                plus, _ = NeuralRegressor.loss_gradients(z,y,w,activation)
                param[ix] = orig - 1e-6
                minus, _ = NeuralRegressor.loss_gradients(z,y,w,activation)
                param[ix] = orig
                num = (plus-minus)/2e-6
                err = max(err, abs(num-grad[ix]))
                require(np.isclose(num,grad[ix],rtol=1e-5,atol=1e-7),
                        f"Gradient mismatch: {activation}")
        errors[activation] = err
    np.testing.assert_array_equal(NeuralRegressor.activate(
        np.array([-1000., 0., 1000.]), "sigmoid"), [0., 0.5, 1.])
    # Preserve default tanh forward and gradients against the accepted equations.
    a = np.tanh(z @ w[0] + w[1])
    pred = (a @ w[2] + w[3]).ravel()
    d2 = (2.0/len(y))*(pred-y)[:,None]
    d1 = (d2 @ w[2].T)*(1.0-a*a)
    expected = (z.T@d1,d1.sum(axis=0),a.T@d2,d2.sum(axis=0))
    loss, grads = NeuralRegressor.loss_gradients(z,y,w)
    np.testing.assert_array_equal(loss,np.mean((pred-y)**2))
    for g, e in zip(grads,expected):
        np.testing.assert_array_equal(g,e)
    # Verify the sigmoid choice propagates through fit, predict and export.
    candidate = NeuralRegressor(hidden=4,epochs=2,batch_size=4,activation="sigmoid")
    candidate.fit(z,y)
    params = candidate.parameters()
    require(params["activation"] == "sigmoid","Activation not exported")
    w1,b1,w2,b2 = map(np.asarray,params["weights"])
    h = ((z-np.asarray(params["mean"]))/np.asarray(params["scale"])) @ w1+b1
    manual = ((1/(1+np.exp(-h))) @ w2+b2).ravel()*params["target_scale"]+params["target_mean"]
    np.testing.assert_allclose(candidate.predict(z),manual,rtol=1e-12,atol=1e-12)
    return errors


def write_json(path, value):
    path.write_text(json.dumps(value,indent=2,ensure_ascii=False,allow_nan=False),
                    encoding="utf-8")
    require(json.loads(path.read_text(encoding="utf-8")) == value,
            f"JSON readback failed: {path.name}")


def main():
    started = time.perf_counter()
    run = ROOT / "artifacts/predictive/pred04_market" / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True, exist_ok=False)
    report = {"unit":"PRED-04","schema":1,"status":"FAIL","scope":"market_development_only",
              "train_interval":[0,8000],"diagnostic_interval":[8000,10000],
              "future_oos_minimum_start":10000,"configuration":CONFIG,"ridge_alpha":1.0,
              "feature_columns":X,"target_column":TARGET,"checks":{},
              "python":sys.version,"numpy":np.__version__,"pandas":pd.__version__,
              "pyarrow":pyarrow.__version__,"sklearn":sklearn.__version__}
    try:
        progress("Preparação",0,5,started)
        report["code"] = {name:hashes(Path(__file__).with_name(name)) for name in
                          ("train_initial_model.py","neural_model.py","baselines.py",
                           "build_supervised_dataset.py")}
        report["activation_gradient_errors"] = activation_check()
        report["checks"]["activation"] = "PASS"
        report["input"] = hashes(DATA)
        require(report["input"] == EXPECTED,"Dataset identity mismatch")
        # Filter before materializing values; do not expose future targets to modeling.
        data = pd.read_parquet(DATA,columns=KEYS+X+[TARGET],
                               filters=[("target_index","<",10000)])
        require(data["window_id"].is_unique and data["end_index"].is_monotonic_increasing,
                "Invalid order/keys")
        require(((data.end_index-data.start_index)==14).all() and
                ((data.target_index-data.end_index)==5).all() and
                (data.start_index>=0).all() and (data.target_index<10000).all(),
                "Invalid temporal support")
        require((pd.to_datetime(data.target_time)-pd.to_datetime(data.prediction_time)
                 ==pd.Timedelta(minutes=5)).all(),"Invalid time horizon")
        require(np.isfinite(data[X+[TARGET]].to_numpy(dtype=np.float64)).all(),
                "Nonfinite development data")
        train = data.loc[(data.start_index>=0)&(data.target_index<8000)].copy()
        diag = data.loc[(data.start_index>=8000)&(data.target_index<10000)].copy()
        require(len(train)>0 and len(diag)>0 and train.target_index.max()<diag.start_index.min(),
                "Invalid development partitions")
        report["counts"] = {"prefix_eligible":len(data),"train":len(train),
                            "diagnostic":len(diag),"purged_crossing":len(data)-len(train)-len(diag)}
        report["actual_support"] = {
            "train":[int(train.start_index.min()),int(train.target_index.max())],
            "diagnostic":[int(diag.start_index.min()),int(diag.target_index.max())]}
        report["checks"]["causal_partitions"] = "PASS"
        xt,yt = train[X].to_numpy(dtype=np.float64),train[TARGET].to_numpy(dtype=np.float64)
        xd,yd = diag[X].to_numpy(dtype=np.float64),diag[TARGET].to_numpy(dtype=np.float64)
        progress("Entradas e partições",1,5,started)
        zero = ZeroBaseline().fit(xt,yt)
        ridge = RidgeBaseline(alpha=1.0).fit(xt,yt)
        progress("Baselines ajustados",2,5,started)
        model = NeuralRegressor(**CONFIG)
        train_start = time.perf_counter()
        def callback(done,total,loss):
            if done==1 or done%10==0 or done==total:
                progress(f"Treino MLP (épocas, MSE={loss:.6f})",done,total,train_start)
        model.fit(xt,yt,on_epoch=callback)
        require(len(model.loss_history_)==CONFIG["epochs"],"Epoch count mismatch")
        progress("Rede treinada",3,5,started)
        models = {"zero":zero,"ridge":ridge,"neural":model}
        frames = []
        report["metrics"] = {}
        for label,frame,x,y in (("train",train,xt,yt),("diagnostic",diag,xd,yd)):
            result = frame[KEYS+[TARGET]].copy()
            result["partition"] = label
            report["metrics"][label] = {}
            for name, estimator in models.items():
                pred = estimator.predict(x)
                result["prediction_"+name] = pred
                report["metrics"][label][name] = regression_metrics(y,pred)
            frames.append(result)
        params = model.parameters()
        w1,b1,w2,b2 = map(np.asarray,params["weights"])
        manual = (np.tanh(((xd-np.asarray(params["mean"]))/np.asarray(params["scale"]))
                  @w1+b1)@w2+b2).ravel()*params["target_scale"]+params["target_mean"]
        np.testing.assert_allclose(manual,model.predict(xd),rtol=1e-12,atol=1e-12)
        report["checks"]["finite_fit_and_portable_forward"] = "PASS"
        write_json(run/"parameters.json",{"feature_columns":X,"target_column":TARGET,
                   "neural":params,"ridge":ridge.parameters(),"zero":{"prediction":0.0}})
        write_json(run/"loss_history.json",{"mse_standardized_target":model.loss_history_})
        predictions = pd.concat(frames,ignore_index=True)
        predictions.to_parquet(run/"predictions.parquet",index=False,compression="zstd")
        pd.testing.assert_frame_equal(predictions,pd.read_parquet(run/"predictions.parquet"),
                                      check_exact=True)
        require(hashes(DATA)==EXPECTED,"Input changed during execution")
        report["artifacts"] = {name:hashes(run/name) for name in
                               ("parameters.json","loss_history.json","predictions.parquet")}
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
    print(json.dumps(report["metrics"],indent=2),flush=True)


if __name__ == "__main__":
    main()
