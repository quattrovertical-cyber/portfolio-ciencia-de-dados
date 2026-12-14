"""PRED-04R: explicit masked multitask MLP, independent of WFA."""
import numpy as np
from baselines import matrix
from neural_model import NeuralRegressor
from probabilistic_baselines import QUANTILES, CLASSES

HORIZONS = (5,15,30,60,240)


class MultihorizonMLP(NeuralRegressor):
    """Shared representation; five heads of three logits and three range increments."""

    @staticmethod
    def forward(z, weights, activation="tanh"):
        w1,b1,w2,b2 = weights
        hidden = NeuralRegressor.activate(z@w1+b1,activation)
        raw = (hidden@w2+b2).reshape(len(z),5,6)
        logits = raw[:,:,:3]
        shifted = logits-logits.max(axis=2,keepdims=True)
        logp = shifted-np.log(np.exp(shifted).sum(axis=2,keepdims=True))
        q = np.cumsum(np.logaddexp(0.,raw[:,:,3:]),axis=2)
        return hidden,raw,logp,q

    @staticmethod
    def loss_gradients(z,d,a,mask,weights,counts,total,activation="tanh"):
        # d and a may contain NaN outside mask. Index first, never multiply NaN by zero.
        hidden,raw,logp,q = MultihorizonMLP.forward(z,weights,activation)
        grad = np.zeros_like(raw)
        loss = 0.
        for h in range(5):
            rows = np.flatnonzero(mask[:,h])
            if not len(rows):
                continue
            factor = total/(10.*len(z)*counts[h])
            labels = d[rows,h].astype(int)+1
            lp = logp[rows,h]
            loss -= factor*lp[np.arange(len(rows)),labels].sum()
            dp = np.exp(lp)
            dp[np.arange(len(rows)),labels] -= 1
            grad[rows,h,:3] = factor*dp
            u = a[rows,h,None]-q[rows,h]
            loss += factor*np.maximum(QUANTILES*u,(QUANTILES-1)*u).sum()/3.
            dq = np.where(u>0,-QUANTILES,np.where(u<0,1.-QUANTILES,0.))
            dr = np.cumsum(dq[:,::-1],axis=1)[:,::-1]
            grad[rows,h,3:] = (factor/3.)*dr*NeuralRegressor.activate(raw[rows,h,3:],"sigmoid")
        d2 = grad.reshape(len(z),30)
        derivative = 1.-hidden**2 if activation=="tanh" else hidden*(1.-hidden)
        d1 = (d2@weights[2].T)*derivative
        return float(loss),(z.T@d1,d1.sum(0),hidden.T@d2,d2.sum(0))

    def fit(self,X,direction,amplitude,mask,on_epoch=None):
        X = matrix(X)
        d = np.asarray(direction,dtype=float)
        a = np.asarray(amplitude,dtype=float)
        m = np.asarray(mask)
        if m.dtype!=np.bool_ or any(v.shape!=(len(X),5) for v in (d,a,m)):
            raise ValueError("Expected aligned N x 5 targets and boolean mask")
        if not np.isin(d[m],CLASSES).all() or not np.isfinite(a[m]).all() or (a[m]<0).any():
            raise ValueError("Invalid eligible targets")
        keep = m.any(axis=1)
        X,d,a,m = X[keep],d[keep],a[keep],m[keep]
        counts = m.sum(0)
        if (counts==0).any():
            raise ValueError("Every horizon needs eligible training targets")
        mean = X.mean(0)
        scale = X.std(0)
        scale = np.where(scale==0,1.,scale)
        z = (X-mean)/scale
        s = np.array([max(float(np.median(a[m[:,h],h])),1.) for h in range(5)])
        t = np.full(a.shape,np.nan)
        for h in range(5):
            t[m[:,h],h] = a[m[:,h],h]/s[h]
        rng = np.random.default_rng(self.seed)
        def xavier(n,k):
            lim = np.sqrt(6/(n+k))
            return rng.uniform(-lim,lim,size=(n,k))
        weights = (xavier(X.shape[1],self.hidden),np.zeros(self.hidden),
                   xavier(self.hidden,30),np.zeros(30))
        history = []
        for epoch in range(self.epochs):
            order = rng.permutation(len(X))
            for start in range(0,len(X),self.batch_size):
                ix = order[start:start+self.batch_size]
                _,g = self.loss_gradients(z[ix],d[ix],t[ix],m[ix],weights,counts,len(X),self.activation)
                weights = tuple(w-self.learning_rate*v for w,v in zip(weights,g))
            loss,_ = self.loss_gradients(z,d,t,m,weights,counts,len(X),self.activation)
            if not np.isfinite(loss) or not all(np.isfinite(w).all() for w in weights):
                raise ValueError("Nonfinite training state")
            history.append(loss)
            if on_epoch is not None:
                on_epoch(epoch+1,self.epochs,loss)
        self.mean_,self.scale_,self.amplitude_scale_ = mean,scale,s
        self.weights_,self.loss_history_,self.counts_ = weights,history,counts
        self.training_rows_ = len(X)
        return self

    def predict(self,X):
        X = matrix(X)
        if X.shape[1]!=len(self.mean_):
            raise ValueError("Feature dimension mismatch")
        _,_,lp,q = self.forward((X-self.mean_)/self.scale_,self.weights_,self.activation)
        p = np.exp(lp)
        q = q*self.amplitude_scale_[None,:,None]
        if not np.isfinite(p).all() or not np.isfinite(q).all():
            raise ValueError("Nonfinite prediction")
        return p,q

    def parameters(self):
        return dict(architecture=[len(self.mean_),self.hidden,30],horizons=list(HORIZONS),
                    classes=CLASSES.tolist(),quantiles=QUANTILES.tolist(),activation=self.activation,
                    output="per_horizon_3_logits_3_softplus_increments",
                    mean=self.mean_.tolist(),scale=self.scale_.tolist(),
                    amplitude_scale=self.amplitude_scale_.tolist(),
                    weights=[w.tolist() for w in self.weights_],
                    training_rows=self.training_rows_,eligible_counts=self.counts_.tolist(),
                    learning_rate=self.learning_rate,epochs=self.epochs,
                    batch_size=self.batch_size,seed=self.seed)


# PRED-05.1: approved 110-output marginal fan; historical class unchanged.
from probabilistic_baselines import LEVELS, continuous_target

FAN_TASKS = tuple(LEVELS)
FAN_SLICES = dict(displacement=slice(3,10), amplitude=slice(10,13),
                  upper_excursion=slice(13,16), lower_excursion=slice(16,19),
                  efficiency=slice(19,22))
MONOTONE = ("amplitude","upper_excursion","lower_excursion")


class FanMLP(NeuralRegressor):
    """Explicit masked 50 -> 16 -> 110 MLP; no data access or WFA orchestration."""

    @staticmethod
    def forward(z,weights,scales,activation="tanh"):
        w1,b1,w2,b2=weights
        hidden=NeuralRegressor.activate(z@w1+b1,activation)
        raw=(hidden@w2+b2).reshape(len(z),5,22)
        logits=raw[:,:,:3]
        shifted=logits-logits.max(axis=2,keepdims=True)
        lp=shifted-np.log(np.exp(shifted).sum(axis=2,keepdims=True))
        outputs={}; caches={}
        for task in FAN_TASKS:
            v=raw[:,:,FAN_SLICES[task]]
            inc=np.logaddexp(0.,v)
            derivative=NeuralRegressor.activate(v,"sigmoid")
            if task in ("displacement","efficiency"):
                inc[:,:,0]=v[:,:,0]
                derivative[:,:,0]=1.
            q=np.cumsum(inc,axis=2)
            if task=="efficiency":
                q=NeuralRegressor.activate(q,"sigmoid")
                link=q*(1.-q)
            else:
                link=np.ones_like(q)
            s=np.asarray(scales[task])[None,:,None]
            physical=q*s
            owner=None
            if task in MONOTONE:
                owner=np.broadcast_to(np.arange(5)[None,:,None],physical.shape).copy()
                physical=physical.copy()
                for h in range(1,5):
                    take=physical[:,h-1]>=physical[:,h]
                    physical[:,h]=np.where(take,physical[:,h-1],physical[:,h])
                    owner[:,h]=np.where(take,owner[:,h-1],owner[:,h])
            outputs[task]=physical
            caches[task]=(derivative,link,s,owner)
        return hidden,raw,lp,outputs,caches

    @staticmethod
    def loss_gradients(z,d,targets,mask,weights,scales,counts,total,activation="tanh"):
        hidden,raw,lp,outputs,caches=FanMLP.forward(z,weights,scales,activation)
        grad=np.zeros_like(raw)
        qgrad={task:np.zeros_like(q) for task,q in outputs.items()}
        loss=0.
        for h in range(5):
            rows=np.flatnonzero(mask[:,h])
            if not len(rows):
                continue
            factor=total/(30.*len(z)*counts[h])
            labels=d[rows,h].astype(int)+1
            logp=lp[rows,h]
            loss-=factor*logp[np.arange(len(rows)),labels].sum()
            dp=np.exp(logp)
            dp[np.arange(len(rows)),labels]-=1.
            grad[rows,h,:3]=factor*dp
            for task in FAN_TASKS:
                levels=np.asarray(LEVELS[task])
                scale=scales[task][h]
                u=(targets[task][rows,h,None]-outputs[task][rows,h])/scale
                loss+=factor*np.maximum(levels*u,(levels-1.)*u).sum()/len(levels)
                qgrad[task][rows,h]=factor*np.where(u>0,-levels,np.where(u<0,1.-levels,0.))/(len(levels)*scale)
        for task in FAN_TASKS:
            derivative,link,s,owner=caches[task]
            g=qgrad[task]
            if owner is not None:
                routed=np.zeros_like(g)
                i=np.arange(len(z))[:,None]
                j=np.arange(g.shape[2])[None,:]
                for h in range(5):
                    np.add.at(routed,(i,owner[:,h],j),g[:,h])
                g=routed
            g=g*s*link
            grad[:,:,FAN_SLICES[task]]=np.cumsum(g[:,:,::-1],axis=2)[:,:,::-1]*derivative
        d2=grad.reshape(len(z),110)
        derivative=1.-hidden**2 if activation=="tanh" else hidden*(1.-hidden)
        d1=(d2@weights[2].T)*derivative
        return float(loss),(z.T@d1,d1.sum(0),hidden.T@d2,d2.sum(0))

    def fit(self,X,direction,targets,mask,on_epoch=None):
        X=matrix(X)
        d=np.asarray(direction,dtype=float)
        m=np.asarray(mask)
        if X.shape[1]!=50 or m.dtype!=np.bool_ or m.shape!=(len(X),5) or d.shape!=m.shape or set(targets)!=set(FAN_TASKS):
            raise ValueError("Invalid fan cohort")
        y={k:np.asarray(v,dtype=float) for k,v in targets.items()}
        if any(v.shape!=m.shape for v in y.values()) or not np.isin(d[m],CLASSES).all():
            raise ValueError("Invalid eligible targets")
        for task,v in y.items():
            continuous_target(task,v[m])
        keep=m.any(1)
        X,d,m=X[keep],d[keep],m[keep]
        y={k:v[keep] for k,v in y.items()}
        counts=m.sum(0)
        if (counts==0).any():
            raise ValueError("Every horizon requires eligible training targets")
        mean=X.mean(0)
        scale=X.std(0)
        scale=np.where(scale==0,1.,scale)
        z=(X-mean)/scale
        scales={k:np.array([1. if k=="efficiency" else max(float(np.median(np.abs(v[m[:,h],h]))),1.) for h in range(5)]) for k,v in y.items()}
        rng=np.random.default_rng(self.seed)
        def xavier(n,k):
            lim=np.sqrt(6/(n+k))
            return rng.uniform(-lim,lim,size=(n,k))
        weights=(xavier(50,self.hidden),np.zeros(self.hidden),
                 xavier(self.hidden,110),np.zeros(110))
        history=[]
        for epoch in range(self.epochs):
            order=rng.permutation(len(X))
            for start in range(0,len(X),self.batch_size):
                ix=order[start:start+self.batch_size]
                _,g=self.loss_gradients(z[ix],d[ix],{k:v[ix] for k,v in y.items()},m[ix],weights,scales,counts,len(X),self.activation)
                weights=tuple(w-self.learning_rate*v for w,v in zip(weights,g))
            # Bounded diagnostic batches, weighted by their actual size.
            loss=0.
            for start in range(0,len(X),self.batch_size):
                ix=slice(start,start+self.batch_size)
                b=len(z[ix])
                value,_=self.loss_gradients(z[ix],d[ix],{k:v[ix] for k,v in y.items()},m[ix],weights,scales,counts,len(X),self.activation)
                loss+=value*b/len(X)
            if not np.isfinite(loss) or not all(np.isfinite(w).all() for w in weights):
                raise ValueError("Nonfinite training state")
            history.append(loss)
            if on_epoch is not None:
                on_epoch(epoch+1,self.epochs,loss)
        self.mean_,self.scale_,self.target_scales_=mean,scale,scales
        self.weights_,self.loss_history_,self.counts_=weights,history,counts
        self.training_rows_=len(X)
        return self

    def predict(self,X):
        X=matrix(X)
        if X.shape[1]!=len(self.mean_):
            raise ValueError("Feature dimension mismatch")
        _,_,lp,q,_=self.forward((X-self.mean_)/self.scale_,self.weights_,self.target_scales_,self.activation)
        p=np.exp(lp)
        if not np.isfinite(p).all() or not all(np.isfinite(v).all() for v in q.values()):
            raise ValueError("Nonfinite prediction")
        return p,q

    def parameters(self):
        return dict(architecture=[50,self.hidden,110],horizons=list(HORIZONS),
                    classes=CLASSES.tolist(),levels={k:list(v) for k,v in LEVELS.items()},
                    activation=self.activation,mean=self.mean_.tolist(),scale=self.scale_.tolist(),
                    target_scales={k:v.tolist() for k,v in self.target_scales_.items()},
                    weights=[w.tolist() for w in self.weights_],
                    training_rows=self.training_rows_,eligible_counts=self.counts_.tolist(),
                    learning_rate=self.learning_rate,epochs=self.epochs,batch_size=self.batch_size,seed=self.seed)
