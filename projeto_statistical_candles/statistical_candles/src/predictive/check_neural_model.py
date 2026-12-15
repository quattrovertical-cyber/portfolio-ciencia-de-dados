"""One functional check of explicit backpropagation; no market data."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import json
import time
import sys
import numpy as np
from neural_model import NeuralRegressor
from build_supervised_dataset import progress, hashes
from baselines import regression_metrics

ROOT = Path(__file__).resolve().parents[2]

def require(condition, message):
    if not condition:
        raise ValueError(message)

def main():
    started = time.perf_counter()
    run = ROOT / "artifacts/predictive/pred04" / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True, exist_ok=False)
    report = {"unit":"PRED-04","schema":1,"status":"FAIL","scope":"synthetic_only",
              "market_rows_used":0,"checks":{},"python":sys.version,"numpy":np.__version__}
    try:
        progress("Preparação",0,4,started)
        report["code"] = {name:hashes(Path(__file__).with_name(name)) for name in
                          ("neural_model.py","check_neural_model.py","baselines.py",
                           "build_supervised_dataset.py")}
        rng = np.random.default_rng(20261213)
        z = rng.normal(size=(7,3))
        y = rng.normal(size=7)
        weights = (rng.normal(size=(3,4)),rng.normal(size=4),
                   rng.normal(size=(4,1)),rng.normal(size=1))
        _, gradients = NeuralRegressor.loss_gradients(z,y,weights)
        max_error = 0.0
        for w,g in zip(weights,gradients):
            for ix in np.ndindex(w.shape):
                orig = w[ix]
                w[ix] = orig + 1e-6
                plus,_ = NeuralRegressor.loss_gradients(z,y,weights)
                w[ix] = orig - 1e-6
                minus,_ = NeuralRegressor.loss_gradients(z,y,weights)
                w[ix] = orig
                numerical = (plus-minus)/2e-6
                max_error = max(max_error,abs(numerical-g[ix]))
                require(np.isclose(numerical,g[ix],rtol=1e-5,atol=1e-7),
                        "Gradient mismatch")
        report["gradient_max_abs_error"] = max_error
        report["checks"]["backpropagation"] = "PASS"
        progress("Gradientes",1,4,started)
        X = rng.normal(size=(512,50))
        X[:,-1] = 3
        target = 2*np.tanh(X[:,0]) + X[:,1] - 0.5*X[:,2]
        tr,te = X[:384],X[384:]
        yt,yv = target[:384],target[384:]
        cfg = dict(hidden=16,learning_rate=0.03,epochs=150,batch_size=64,seed=20261213)
        model = NeuralRegressor(**cfg)
        train_start = time.perf_counter()
        def callback(done,total,loss):
            if done == 1 or done % 15 == 0 or done == total:
                progress("Treinamento sintético (épocas)",done,total,train_start)
        model.fit(tr,yt,on_epoch=callback)
        require(model.loss_history_[-1] < model.loss_history_[0]*0.25,
                "Synthetic training loss did not decrease sufficiently")
        np.testing.assert_allclose(model.mean_,tr.mean(axis=0),rtol=0,atol=0)
        require(model.scale_[-1] == 1.0,"Constant feature scaling")
        report["checks"]["training_and_scaling"] = "PASS"
        report["loss_first"],report["loss_last"] = model.loss_history_[0],model.loss_history_[-1]
        report["configuration"] = cfg
        progress("Aprendizagem",2,4,started)
        pred = model.predict(te)
        p = model.parameters()
        w1,b1,w2,b2 = map(np.asarray,p["weights"])
        manual = (np.tanh(((te-np.asarray(p["mean"]))/np.asarray(p["scale"])) @ w1+b1)
                  @ w2+b2).ravel()*p["target_scale"]+p["target_mean"]
        np.testing.assert_allclose(pred,manual,rtol=1e-12,atol=1e-12)
        require(p == model.parameters(),"Prediction changed parameters")
        report["checks"]["portable_forward"] = "PASS"
        report["metrics"] = {"neural":regression_metrics(yv,pred),
                             "zero":regression_metrics(yv,np.zeros(len(yv)))}
        require(report["metrics"]["neural"]["mae"] < report["metrics"]["zero"]["mae"],
                "Synthetic signal not learned")
        progress("Previsão",3,4,started)
        try:
            model.predict(np.ones((2,49)))
        except ValueError:
            report["checks"]["wrong_dimension_rejected"] = "PASS"
        else:
            raise ValueError("Wrong dimension accepted")
        report["status"] = "PASS"
    except Exception as exc:
        report["error"] = repr(exc)
        raise
    finally:
        report["wall_seconds"] = time.perf_counter()-started
        path=run/"report.json"
        path.write_text(json.dumps(report,indent=2,allow_nan=False),encoding="utf-8")
        require(json.loads(path.read_text(encoding="utf-8")) == report,"Report readback")
        print(f"Relatório: {path}",flush=True)
    progress("Verificação concluída",4,4,started)

if __name__ == "__main__":
    main()
