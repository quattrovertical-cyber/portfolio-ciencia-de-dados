"""PRED-03R functional acceptance, synthetic inputs only."""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import numpy as np
import sklearn
from probabilistic_baselines import (
    DirectionReference, AmplitudeReference, direction_metrics, amplitude_metrics, softmax
)
from build_supervised_dataset import ROOT, hashes, progress, require


def portable_direction(x, p):
    if "coef" not in p:
        return np.tile(p["frequency"], (len(x),1))
    z = (x-np.array(p["mean"]))/np.array(p["scale"])
    logits = z@np.array(p["coef"]).T+np.array(p["intercept"])
    if p["binary"]:
        logits = np.column_stack((np.zeros(len(x)),logits[:,0]))
    prob = np.zeros((len(x),3))
    prob[:,np.array(p["present"])+1] = softmax(logits)
    return (p["n"]*prob+1)/(p["n"]+3)


def portable_amplitude(x,p):
    if "ridge" not in p:
        return np.tile(p["empirical"],(len(x),1))
    r = p["ridge"]
    z = (x-np.array(r["mean"]))/np.array(r["scale"])
    prediction = z@np.array(r["coef"])+r["intercept"]
    return np.maximum(0.,(prediction[:,None]+np.array(p["residual"]))*p["amplitude_scale"])


def main():
    started = time.perf_counter()
    run = ROOT/"artifacts/predictive/pred03r"/(
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True,exist_ok=False)
    report = dict(unit="PRED-03R",schema=1,status="FAIL",market_rows_used=0,
                  seed=20261213,checks={},python=sys.version,numpy=np.__version__,
                  sklearn=sklearn.__version__)
    try:
        report["code"] = {k:hashes(Path(__file__).with_name(k)) for k in
            ("check_probabilistic_baselines.py","probabilistic_baselines.py",
             "baselines.py","build_supervised_dataset.py")}
        rng = np.random.default_rng(20261213)
        x = rng.normal(size=(512,50))
        x[:,49] = 7.
        y = np.where(x[:,0]>.4,1,np.where(x[:,0]<-.4,-1,0))
        a = np.maximum(0.,8+3*x[:,1]+rng.normal(size=512))
        train,test = x[:384],x[384:]
        progress("Referências direcionais",0,5,started)
        for logistic in (False,True):
            model = DirectionReference(logistic).fit(train,y[:384])
            p = model.predict(test)
            require(np.all(p>0),"Probabilidades não positivas")
            np.testing.assert_allclose(p,portable_direction(test,model.parameters()),rtol=1e-12,atol=1e-12)
            if logistic:
                np.testing.assert_allclose(model.scaler_.mean_,train.mean(0),rtol=0,atol=1e-12)
                require(model.scaler_.scale_[49]==1,"Escala constante inválida")
            else:
                np.testing.assert_allclose(p[0],(np.bincount(y[:384]+1,minlength=3)+1)/387)
            report.setdefault("synthetic_direction",{})[str(logistic)] = direction_metrics(y[384:],p)
        report["checks"]["direction_and_portable"] = "PASS"
        progress("Classes ausentes",1,5,started)
        for labels in (np.where(y[:384]==1,1,-1),np.ones(384,dtype=int)):
            model = DirectionReference(True).fit(train,labels)
            p = model.predict(test)
            np.testing.assert_allclose(p,portable_direction(test,model.parameters()),rtol=1e-12,atol=1e-12)
            require(np.all(p>0) and np.allclose(p.sum(1),1),"Probabilidade de classe ausente inválida")
            require(model.parameters()["fallback"]==bool(len(np.unique(labels))==1),"Fallback inválido")
        report["checks"]["missing_classes"] = "PASS"
        progress("Referências de amplitude",2,5,started)
        for ridge in (False,True):
            model = AmplitudeReference(ridge).fit(train,a[:384])
            q = model.predict(test)
            require((q>=0).all() and (np.diff(q,axis=1)>=0).all(),"Quantis inválidos")
            np.testing.assert_allclose(q,portable_amplitude(test,model.parameters()),rtol=1e-12,atol=1e-12)
            if ridge:
                np.testing.assert_allclose(model.model_.scaler_.mean_,train.mean(0),rtol=0,atol=1e-12)
            else:
                np.testing.assert_allclose(q[0],np.quantile(a[:384],[.1,.5,.9],method="linear"))
            report.setdefault("synthetic_amplitude",{})[str(ridge)] = amplitude_metrics(a[384:],q)
        report["checks"]["amplitude_and_portable"] = "PASS"
        progress("Métricas",3,5,started)
        d = direction_metrics([-1,0,1],np.eye(3))
        require(d["accuracy"]==1 and d["brier"]==0 and d["log_loss"]<1e-12,"Métricas direção")
        require(d["confusion"]==np.eye(3,dtype=int).tolist(),"Confusão")
        d = direction_metrics([-1],[[.5,.5,0.]])
        require(d["accuracy"]==1 and d["recall"]==[1.,None,None] and
                abs(d["brier"]-.5)<1e-12 and abs(d["log_loss"]-np.log(2))<1e-12,"Empate ou Brier")
        q = amplitude_metrics([1.,3.],[[0.,1.,2.],[1.,2.,3.]])
        require(q["coverage"]==1 and q["mae"]==.5 and q["bias"]==-.5 and
                q["quantile_ties"]==[0,1,1] and q["crossings"]==0,"Métricas amplitude")
        np.testing.assert_allclose(q["pinball"],[.15,.25,.05],atol=1e-12,rtol=0)
        report["checks"]["metric_fixtures"] = "PASS"
        progress("Rejeições",4,5,started)
        for fn in (lambda: DirectionReference().fit(train,np.full(384,2)),
                   lambda: AmplitudeReference().fit(train,np.full(384,-1)),
                   lambda: model.predict(test[:,:49]),
                   lambda: direction_metrics([1],[[.5,.5,.5]])):
            try:
                fn()
            except ValueError:
                pass
            else:
                raise ValueError("Entrada inválida aceita")
        report["checks"]["invalid_inputs"] = "PASS"
        require(all(hashes(Path(__file__).with_name(k))==v for k,v in report["code"].items()),"Código alterado")
        report["status"] = "PASS"
    except Exception as exc:
        report["error"] = repr(exc)
        raise
    finally:
        report["wall_seconds"] = time.perf_counter()-started
        path = run/"report.json"
        path.write_text(json.dumps(report,indent=2,ensure_ascii=False,allow_nan=False),encoding="utf-8")
        print(f"Relatório: {path}",flush=True)
    progress("Verificação concluída",5,5,started)


if __name__=="__main__":
    main()
