"""PRED-03R: per-horizon reference estimators and probability metrics."""
import warnings
import numpy as np
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import StandardScaler
from sklearn.exceptions import ConvergenceWarning
from baselines import matrix, training_arrays, RidgeBaseline

CLASSES = np.array([-1,0,1])
QUANTILES = np.array([.1,.5,.9])


def directions(y):
    y = np.asarray(y,dtype=float)
    if y.ndim!=1 or not len(y) or not np.isin(y,CLASSES).all():
        raise ValueError("Invalid direction labels")
    return y.astype(int)


def amplitudes(y):
    y = np.asarray(y,dtype=float)
    if y.ndim!=1 or not len(y) or not np.isfinite(y).all() or (y<0).any():
        raise ValueError("Invalid amplitudes")
    return y


def softmax(z):
    z = z-np.max(z,axis=1,keepdims=True)
    e = np.exp(z)
    return e/e.sum(axis=1,keepdims=True)


class DirectionReference:
    def __init__(self, logistic=False):
        self.logistic = logistic

    def fit(self,X,y):
        X,y = training_arrays(X,y)
        y = directions(y)
        self.n_features_ = X.shape[1]
        self.n_ = len(y)
        self.frequency_ = (np.array([(y==k).sum() for k in CLASSES])+1)/(len(y)+3)
        self.present_ = np.unique(y)
        self.model_ = None
        if self.logistic and len(self.present_)>1:
            self.scaler_ = StandardScaler()
            z = self.scaler_.fit_transform(X)
            self.model_ = LogisticRegression(C=1.,solver="lbfgs",max_iter=1000)
            with warnings.catch_warnings():
                warnings.simplefilter("error",ConvergenceWarning)
                self.model_.fit(z,y)
        return self

    def predict(self,X):
        X = matrix(X)
        if X.shape[1]!=self.n_features_:
            raise ValueError("Feature dimension mismatch")
        if self.model_ is None:
            return np.tile(self.frequency_,(len(X),1))
        p = np.zeros((len(X),3))
        p[:,self.model_.classes_.astype(int)+1] = self.model_.predict_proba(self.scaler_.transform(X))
        return (self.n_*p+1)/(self.n_+3)

    def parameters(self):
        out = dict(kind="logistic" if self.logistic else "frequency",
                   classes=CLASSES.tolist(),present=self.present_.tolist(),n=self.n_,
                   frequency=self.frequency_.tolist(),n_features=self.n_features_,
                   fallback=bool(self.logistic and self.model_ is None))
        if self.model_ is not None:
            out.update(mean=self.scaler_.mean_.tolist(),scale=self.scaler_.scale_.tolist(),
                       coef=self.model_.coef_.tolist(),intercept=self.model_.intercept_.tolist(),
                       binary=len(self.present_)==2,C=1.)
        return out


class AmplitudeReference:
    def __init__(self,ridge=False):
        self.ridge = ridge

    def fit(self,X,y):
        X,y = training_arrays(X,y)
        y = amplitudes(y)
        self.n_features_ = X.shape[1]
        self.scale_ = max(float(np.median(y)),1.)
        self.empirical_ = np.quantile(y,QUANTILES,method="linear")
        if self.ridge:
            self.model_ = RidgeBaseline(alpha=1.).fit(X,y/self.scale_)
            residual = y/self.scale_-self.model_.predict(X)
            self.residual_ = np.quantile(residual,QUANTILES,method="linear")
        return self

    def predict(self,X):
        X = matrix(X)
        if X.shape[1]!=self.n_features_:
            raise ValueError("Feature dimension mismatch")
        if not self.ridge:
            return np.tile(self.empirical_,(len(X),1))
        q = np.maximum(0.,(self.model_.predict(X)[:,None]+self.residual_)*self.scale_)
        if not np.isfinite(q).all():
            raise ValueError("Nonfinite quantiles")
        return q

    def parameters(self):
        out = dict(kind="ridge_residual" if self.ridge else "empirical",
                   quantiles=QUANTILES.tolist(),amplitude_scale=self.scale_,
                   empirical=self.empirical_.tolist(),n_features=self.n_features_)
        if self.ridge:
            out.update(ridge=self.model_.parameters(),residual=self.residual_.tolist())
        return out


def direction_metrics(y,p):
    y = directions(y)
    p = np.asarray(p,dtype=float)
    if (p.shape!=(len(y),3) or not np.isfinite(p).all() or
        (p<0).any() or (p>1).any() or not np.allclose(p.sum(1),1,rtol=0,atol=1e-12)):
        raise ValueError("Invalid probabilities")
    k = y+1
    one = np.eye(3)[k]
    safe = np.maximum(p,1e-15)
    safe /= safe.sum(1,keepdims=True)
    pred = p.argmax(1)
    cm = np.zeros((3,3),dtype=int)
    np.add.at(cm,(k,pred),1)
    support = cm.sum(1)
    recalls = [float(cm[j,j]/support[j]) if support[j] else None for j in range(3)]
    calibration = {}
    for j,c in enumerate(CLASSES):
        bins = np.minimum((p[:,j]*10).astype(int),9)
        records = []
        for b in range(10):
            mask = bins==b
            n = int(mask.sum())
            records.append(dict(bin=b,n=n,mean_probability=float(p[mask,j].mean()) if n else None,
                                frequency=float(one[mask,j].mean()) if n else None))
        calibration[str(c)] = records
    return dict(n=len(y),log_loss=float(-np.log(safe[np.arange(len(y)),k]).mean()),
                brier=float(np.mean(np.sum((p-one)**2,axis=1))),
                accuracy=float((pred==k).mean()),confusion=cm.tolist(),
                support=support.tolist(),recall=recalls,
                balanced_accuracy=float(np.mean([v for v in recalls if v is not None])),
                calibration=calibration)


def amplitude_metrics(y,q):
    y = amplitudes(y)
    q = np.asarray(q,dtype=float)
    if q.shape!=(len(y),3) or not np.isfinite(q).all() or (q<0).any():
        raise ValueError("Invalid amplitude quantiles")
    u = y[:,None]-q
    pin = np.maximum(QUANTILES*u,(QUANTILES-1)*u).mean(0)
    e = q[:,1]-y
    return dict(n=len(y),mae=float(np.abs(e).mean()),rmse=float(np.sqrt((e**2).mean())),
                bias=float(e.mean()),pinball=pin.tolist(),mean_pinball=float(pin.mean()),
                coverage=float(((q[:,0]<=y)&(y<=q[:,2])).mean()),
                mean_width=float((q[:,2]-q[:,0]).mean()),
                quantile_frequency=(u<=0).mean(0).tolist(),
                quantile_ties=(u==0).sum(0).tolist(),
                crossings=int((np.diff(q,axis=1)<0).any(1).sum()))


# PRED-05.1, approved contract section 0.16. Historical APIs above unchanged.
HORIZONS = (5, 15, 30, 60, 240)
LEVELS = {
    "displacement": (.05,.10,.25,.50,.75,.90,.95),
    "amplitude": (.10,.50,.90),
    "upper_excursion": (.50,.80,.90),
    "lower_excursion": (.50,.80,.90),
    "efficiency": (.10,.50,.90),
}
TASKS = ("direction", *LEVELS)
BOUNDS = {
    "displacement": (-np.inf,np.inf),
    "amplitude": (0.,np.inf),
    "upper_excursion": (0.,np.inf),
    "lower_excursion": (0.,np.inf),
    "efficiency": (0.,1.),
}


def continuous_target(task,y):
    if task not in LEVELS:
        raise ValueError("Unknown continuous task")
    y=np.asarray(y,dtype=np.float64)
    lo,hi=BOUNDS[task]
    if y.ndim!=1 or not len(y) or not np.isfinite(y).all() or (y<lo).any() or (y>hi).any():
        raise ValueError("Invalid target: "+task)
    return y


class QuantileReference:
    """Empirical or Ridge residual quantiles, fitted solely on admitted IS rows."""
    def __init__(self,task,ridge=False):
        if task not in LEVELS:
            raise ValueError("Unknown task")
        self.task=task
        self.ridge=bool(ridge)
        self.levels=np.asarray(LEVELS[task])

    def fit(self,X,y):
        X,y=training_arrays(X,y)
        y=continuous_target(self.task,y)
        self.n_features_=X.shape[1]
        self.n_=len(y)
        self.scale_=1. if self.task=="efficiency" else max(float(np.median(np.abs(y))),1.)
        self.empirical_=np.quantile(y,self.levels,method="linear")
        if self.ridge:
            self.model_=RidgeBaseline(alpha=1.).fit(X,y/self.scale_)
            self.residual_=np.quantile(y/self.scale_-self.model_.predict(X),self.levels,method="linear")
        return self

    def predict(self,X):
        X=matrix(X)
        if X.shape[1]!=self.n_features_:
            raise ValueError("Feature dimension mismatch")
        q=(self.model_.predict(X)[:,None]+self.residual_)*self.scale_ if self.ridge else np.tile(self.empirical_,(len(X),1))
        q=np.clip(q,*BOUNDS[self.task])
        if not np.isfinite(q).all() or (np.diff(q,axis=1)<0).any():
            raise ValueError("Invalid reference quantiles")
        return q

    def parameters(self):
        result=dict(task=self.task,kind="ridge_residual" if self.ridge else "empirical",
                    levels=self.levels.tolist(),scale=self.scale_,n=self.n_,
                    n_features=self.n_features_,empirical=self.empirical_.tolist())
        if self.ridge:
            result.update(ridge=self.model_.parameters(),residual=self.residual_.tolist())
        return result


def quantile_metrics(task,y,q):
    """Marginal metrics; ties are explicit, inversions are not repaired."""
    y=continuous_target(task,y)
    levels=np.asarray(LEVELS[task])
    q=np.asarray(q,dtype=float)
    lo,hi=BOUNDS[task]
    if q.shape!=(len(y),len(levels)) or not np.isfinite(q).all() or (q<lo).any() or (q>hi).any():
        raise ValueError("Invalid quantile predictions")
    u=y[:,None]-q
    pin=np.maximum(levels*u,(levels-1)*u).mean(axis=0)
    med=list(LEVELS[task]).index(.50)
    err=q[:,med]-y
    intervals=[]
    for lower,upper in ((.25,.75),(.10,.90),(.05,.95)):
        if lower in LEVELS[task] and upper in LEVELS[task]:
            l=q[:,list(LEVELS[task]).index(lower)]
            r=q[:,list(LEVELS[task]).index(upper)]
            intervals.append(dict(lower=lower,upper=upper,
                coverage=float(((y>=l)&(y<=r)).mean()),
                below=float((y<l).mean()),above=float((y>r).mean()),
                width=float((r-l).mean())))
    return dict(n=len(y),levels=levels.tolist(),pinball=pin.tolist(),
                mean_pinball=float(pin.mean()),mae=float(np.abs(err).mean()),
                rmse=float(np.sqrt(np.mean(err**2))),bias=float(err.mean()),
                frequency_lt=(u<0).mean(0).tolist(),frequency_le=(u<=0).mean(0).tolist(),
                ties=(u==0).sum(0).tolist(),crossings=int((np.diff(q,axis=1)<0).any(1).sum()),
                intervals=intervals)


def fit_horizon_references(X,targets):
    """Exactly one horizon's eligible IS cohort, supplied by the causal reader.
    No path loading, splitting, horizon intersection or OOS access.
    """
    X=matrix(X)
    if X.shape[1]!=50 or set(targets)!=set(TASKS):
        raise ValueError("Invalid reference cohort")
    result={}
    for kind,conditional in (("unconditional",False),("conditional",True)):
        models={"direction":DirectionReference(logistic=conditional).fit(X,targets["direction"])}
        for task in LEVELS:
            models[task]=QuantileReference(task,ridge=conditional).fit(X,targets[task])
        result[kind]=models
    return result
