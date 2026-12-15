"""PRED-04R functional acceptance; no market input."""
import json
import sys
import time
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4

import numpy as np
from neural_multihorizon import MultihorizonMLP
from build_supervised_dataset import ROOT, hashes, progress, require


def fixture(n=320):
    rng = np.random.default_rng(20261213)
    x = rng.normal(size=(n,50))
    x[:,49] = 7.
    d = np.column_stack([np.where(x[:,h]>.3,1,np.where(x[:,h]<-.3,-1,0))
                         for h in range(5)]).astype(float)
    a = np.column_stack([np.maximum(0.,(h+1)*(4+x[:,h+5])) for h in range(5)])
    m = rng.random((n,5)) > np.linspace(.05,.45,5)
    m[:,0] = True
    m[-1] = False
    d[~m] = np.nan
    a[~m] = np.nan
    return x,d,a,m


def gradient_check(activation):
    rng = np.random.default_rng(77)
    z = rng.normal(size=(7,3))
    d = rng.integers(-1,2,size=(7,5)).astype(float)
    a = rng.uniform(.1,3.,size=(7,5))
    m = rng.random((7,5))>.25
    m[0] = True
    d[~m] = np.nan
    a[~m] = np.nan
    w = tuple(rng.normal(scale=.2,size=s) for s in ((3,4),(4,),(4,30),(30,)))
    counts = m.sum(0)
    fn = lambda: MultihorizonMLP.loss_gradients(z,d,a,m,w,counts,len(z),activation)
    _,g = fn()
    maximum = 0.
    for arr,grad in zip(w,g):
        numeric = np.empty_like(arr)
        for ix in np.ndindex(arr.shape):
            old = arr[ix]
            arr[ix] = old+1e-6
            plus = fn()[0]
            arr[ix] = old-1e-6
            minus = fn()[0]
            arr[ix] = old
            numeric[ix] = (plus-minus)/2e-6
        np.testing.assert_allclose(grad,numeric,rtol=1e-5,atol=1e-7)
        maximum = max(maximum,float(np.max(np.abs(grad-numeric))))
    # The full gradient is the size-weighted average of uneven minibatches.
    parts = [np.arange(3),np.arange(3,7)]
    for j in range(4):
        combined = sum(len(ix)/len(z)*MultihorizonMLP.loss_gradients(
            z[ix],d[ix],a[ix],m[ix],w,counts,len(z),activation)[1][j] for ix in parts)
        np.testing.assert_allclose(combined,g[j],rtol=1e-12,atol=1e-12)
    return maximum


def portable(x,p):
    w1,b1,w2,b2 = map(np.array,p["weights"])
    z = (x-np.array(p["mean"]))/np.array(p["scale"])
    h = z@w1+b1
    h = np.tanh(h) if p["activation"]=="tanh" else 1/(1+np.exp(-h))
    raw = (h@w2+b2).reshape(len(x),5,6)
    logits = raw[:,:,:3]
    exp = np.exp(logits-logits.max(2,keepdims=True))
    probs = exp/exp.sum(2,keepdims=True)
    q = np.cumsum(np.logaddexp(0.,raw[:,:,3:]),axis=2)*np.array(p["amplitude_scale"])[None,:,None]
    return probs,q


def main():
    started = time.perf_counter()
    run = ROOT/"artifacts/predictive/pred04r"/(
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True,exist_ok=False)
    report = dict(unit="PRED-04R",schema=1,status="FAIL",market_rows_used=0,
                  seed=20261213,checks={},python=sys.version,numpy=np.__version__)
    try:
        report["code"] = {k:hashes(Path(__file__).with_name(k)) for k in
            ("check_neural_multihorizon.py","neural_multihorizon.py","neural_model.py",
             "probabilistic_baselines.py","baselines.py","build_supervised_dataset.py")}
        progress("Gradientes",0,5,started)
        report["gradient_max_error"] = {act:gradient_check(act) for act in ("tanh","sigmoid")}
        report["checks"]["gradients_and_batch_weighting"] = "PASS"
        progress("Máscaras",1,5,started)
        x,d,a,m = fixture()
        # A batch without horizon 240 must contribute no gradient to its head.
        z = x[:8,:3]
        w = (np.zeros((3,4)),np.zeros(4),np.zeros((4,30)),np.zeros(30))
        mask = m[:8].copy()
        mask[:,4] = False
        # Ensure all other selected targets were valid in fixture.
        loss,g = MultihorizonMLP.loss_gradients(z,d[:8],a[:8],mask,w,m.sum(0),len(x),"tanh")
        require(np.isfinite(loss) and np.all(g[2][:,24:]==0) and np.all(g[3][24:]==0),
                "Absent horizon gradient")
        report["checks"]["absent_horizon"] = "PASS"
        progress("Treino sintético",2,5,started)
        model = MultihorizonMLP(hidden=16,learning_rate=.05,epochs=100,batch_size=32)
        model.fit(x,d,a,m,on_epoch=lambda e,t,l: progress("Épocas sintéticas",e,t,started)
                  if e==1 or e%20==0 else None)
        history = model.loss_history_
        require(len(history)==100 and np.isfinite(history).all() and history[-1]<history[0],
                "Synthetic loss did not decrease")
        np.testing.assert_allclose(model.mean_,x[m.any(1)].mean(0),rtol=0,atol=1e-12)
        np.testing.assert_allclose(model.amplitude_scale_,
            [max(np.median(a[m[:,h],h]),1.) for h in range(5)],rtol=0,atol=1e-12)
        require(model.scale_[49]==1. and sum(w.size for w in model.weights_)==1326,"Architecture/scale")
        # Changing masked labels and amplitudes must not change learning.
        d2,a2 = d.copy(),a.copy()
        d2[~m],a2[~m] = 999.,-999.
        other = MultihorizonMLP(hidden=16,learning_rate=.05,epochs=100,batch_size=32).fit(x,d2,a2,m)
        for w,v in zip(model.weights_,other.weights_):
            np.testing.assert_array_equal(w,v)
        report["loss_history"] = history
        report["eligible_counts"] = model.counts_.tolist()
        report["checks"]["training_scaling_mask_invariance"] = "PASS"
        progress("Portabilidade",3,5,started)
        test = x[:23]+.01
        for fitted in (model,MultihorizonMLP(activation="sigmoid",epochs=3,batch_size=64).fit(x,d,a,m)):
            p,q = fitted.predict(test)
            require(p.shape==q.shape==(23,5,3) and (p>=0).all() and (q>=0).all()
                    and (np.diff(q,axis=2)>=0).all(),"Output invariants")
            np.testing.assert_allclose(p.sum(2),1.,rtol=0,atol=1e-12)
            portable_p,portable_q = portable(test,json.loads(json.dumps(fitted.parameters(),allow_nan=False)))
            np.testing.assert_allclose(p,portable_p,rtol=1e-12,atol=1e-12)
            np.testing.assert_allclose(q,portable_q,rtol=1e-12,atol=1e-12)
        report["checks"]["portable_probabilities_quantiles"] = "PASS"
        progress("Rejeições",4,5,started)
        bad = m.copy()
        bad[:,4] = False
        for fn in (lambda: model.predict(x[:,:49]),lambda: MultihorizonMLP().fit(x,d,a,bad),
                   lambda: MultihorizonMLP().fit(x,np.full_like(d,2.),a,m)):
            try:
                fn()
            except ValueError:
                pass
            else:
                raise ValueError("Invalid input accepted")
        report["checks"]["invalid_inputs"] = "PASS"
        require(all(hashes(Path(__file__).with_name(k))==v for k,v in report["code"].items()),"Code changed")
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
