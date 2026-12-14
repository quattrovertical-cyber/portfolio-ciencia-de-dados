"""PRED-05.1: synthetic-only validation of the revised marginal references."""
from datetime import datetime, timezone
from uuid import uuid4
import time
import numpy as np
import pyarrow as pa
from probabilistic_baselines import (
    HORIZONS, LEVELS, TASKS, BOUNDS, QuantileReference, DirectionReference,
    fit_horizon_references, quantile_metrics, direction_metrics, AmplitudeReference,
)
from build_multihorizon_dataset import DATA, require, atomic_table, progress, sha256

OUT=DATA/"pred05_1_reference_validation"
SEED=20261213


def fixture():
    rng=np.random.default_rng(SEED)
    x=rng.normal(size=(640,50))
    xt=x[:480].copy()
    xv=x[480:].copy()
    rows=[]
    started=time.perf_counter()
    for number,h in enumerate(HORIZONS,1):
        d=np.sqrt(h)*(2*x[:,0]-x[:,1]+rng.normal(0,.2,len(x)))
        d[::17]=0.
        y=dict(direction=np.sign(d), displacement=d,
               amplitude=np.abs(d)+np.sqrt(h),
               upper_excursion=np.maximum(d,0)+.2,
               lower_excursion=np.maximum(-d,0)+.2,
               efficiency=np.clip(np.abs(d)/(np.abs(d)+np.sqrt(h)),0,1))
        # Distinct per-horizon IS populations, including missing long-horizon support.
        m=np.arange(len(xt))%(number+3)!=0
        train={k:v[:len(xt)][m] for k,v in y.items()}
        models=fit_horizon_references(xt[m],train)
        for kind,group in models.items():
            outputs=0
            for task in TASKS:
                model=group[task]
                q=model.predict(xv)
                actual=y[task][len(xt):]
                require(np.isfinite(q).all(),"Nonfinite output")
                outputs+=q.shape[1]
                if task=="direction":
                    require(np.allclose(q.sum(1),1,rtol=0,atol=1e-12),"Probability mass")
                    metric=direction_metrics(actual,q)
                    loss=metric["log_loss"]
                    require(np.isfinite(loss),"Log loss")
                else:
                    lo,hi=BOUNDS[task]
                    require(q.shape==(len(xv),len(LEVELS[task])) and
                            (q>=lo).all() and (q<=hi).all() and
                            (np.diff(q,axis=1)>=0).all(),"Quantile domain/order")
                    metric=quantile_metrics(task,actual,q)
                    loss=metric["mean_pinball"]
                    require(np.isfinite(loss),"Pinball")
                    require(np.all(np.array(metric["frequency_lt"])<=np.array(metric["frequency_le"])),
                            "Tie frequencies")
                    if kind=="unconditional":
                        expected=np.quantile(train[task],LEVELS[task],method="linear")
                        require(np.array_equal(q,np.tile(expected,(len(xv),1))),"Empirical equivalence")
                    if task=="amplitude":
                        old=AmplitudeReference(ridge=(kind=="conditional")).fit(xt[m],train[task])
                        require(np.allclose(q,old.predict(xv),rtol=0,atol=1e-12),"Historical amplitude equivalence")
                    if kind=="conditional":
                        p=model.parameters()
                        r=p["ridge"]
                        z=(xv-np.asarray(r["mean"]))/np.asarray(r["scale"])
                        manual=np.clip((z@np.asarray(r["coef"])[:,None]+r["intercept"]+
                                        np.asarray(p["residual"]))*p["scale"],lo,hi)
                        require(np.allclose(q,manual,rtol=0,atol=1e-10),"Portable Ridge")
                rows.append(dict(h=h,kind=kind,task=task,n_is=int(m.sum()),
                                 n_fixture=len(xv),outputs=q.shape[1],loss=loss,status="PASS"))
            require(outputs==22,"Output dimension")
        progress("Referencias sinteticas",number,len(HORIZONS),started)
    # Directed edge tests: degenerate classes, absent neutral, signed target, ties.
    for labels in (np.ones(40),np.tile([-1,1],20)):
        p=DirectionReference(logistic=True).fit(xt[:40],labels).predict(xv)
        require((p>0).all() and np.allclose(p.sum(1),1,rtol=0,atol=1e-12),"Class fallback")
    q=QuantileReference("displacement").fit(xt[:40],-np.ones(40)).predict(xv)
    require((q==-1).all(),"Signed target")
    metrics=quantile_metrics("displacement",-np.ones(len(xv)),q)
    require(metrics["frequency_lt"]==[0.]*7 and metrics["frequency_le"]==[1.]*7,"Exact ties")
    for task,y in (("amplitude",-np.ones(40)),("efficiency",np.full(40,1.1))):
        try: QuantileReference(task).fit(xt[:40],y)
        except ValueError: pass
        else: raise ValueError("Invalid target accepted")
    require(len(rows)==60,"Fixture coverage")
    return rows


def main():
    started=time.perf_counter()
    run=OUT/(datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")+"_"+uuid4().hex[:8])
    run.mkdir(parents=True,exist_ok=False)
    status="FAIL"; error=""; checks=0
    try:
        rows=fixture()
        atomic_table(pa.Table.from_pylist(rows),run/"checks.parquet")
        checks=len(rows)
        status="PASS"
    except Exception as exc:
        error=repr(exc)
        raise
    finally:
        from pathlib import Path
        root=Path(__file__).resolve().parent
        ids=[dict(file=k,sha256=sha256(root/k)) for k in
             ("validate_fan_references.py","probabilistic_baselines.py","baselines.py")]
        atomic_table(pa.Table.from_pylist(ids),run/"identity.parquet")
        atomic_table(pa.Table.from_pylist([dict(status=status,error=error,checks=checks,
            seed=SEED,scope="synthetic_only",elapsed_seconds=time.perf_counter()-started)]),run/"report.parquet")
        print(run,status,flush=True)


if __name__=="__main__":
    main()
