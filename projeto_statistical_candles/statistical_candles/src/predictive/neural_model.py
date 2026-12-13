"""PRED-04: small explicit MLP, independent of temporal validation."""
import numpy as np
from baselines import matrix, training_arrays


class NeuralRegressor:
    """50 -> hidden -> 1, configurable hidden activation and linear output, MSE, mini-batch SGD."""

    def __init__(self, hidden=16, learning_rate=0.01, epochs=100,
                 batch_size=128, seed=20261213, activation="tanh"):
        if any(not isinstance(v, int) or v <= 0 for v in
               (hidden, epochs, batch_size)):
            raise ValueError("Positive integer configuration required")
        if not np.isfinite(learning_rate) or learning_rate <= 0:
            raise ValueError("Invalid learning rate")
        if activation not in ("tanh", "sigmoid"):
            raise ValueError("activation must be tanh or sigmoid")
        self.activation = activation
        self.hidden, self.learning_rate = hidden, float(learning_rate)
        self.epochs, self.batch_size, self.seed = epochs, batch_size, seed

    @staticmethod
    def activate(h, activation):
        if activation == "tanh":
            return np.tanh(h)
        if activation == "sigmoid":
            e = np.exp(-np.abs(h))
            return np.where(h >= 0, 1.0/(1.0+e), e/(1.0+e))
        raise ValueError("Unknown activation")

    @staticmethod
    def forward(z, weights, activation="tanh"):
        w1, b1, w2, b2 = weights
        a = NeuralRegressor.activate(z @ w1 + b1, activation)
        return a, (a @ w2 + b2).ravel()

    @staticmethod
    def loss_gradients(z, y, weights, activation="tanh"):
        a, pred = NeuralRegressor.forward(z, weights, activation)
        e = pred - y
        d2 = (2.0 / len(y)) * e[:, None]
        derivative = (1.0 - a*a) if activation == "tanh" else a*(1.0-a)
        d1 = (d2 @ weights[2].T) * derivative
        grads = (z.T @ d1, d1.sum(axis=0), a.T @ d2, d2.sum(axis=0))
        return float(np.mean(e*e)), grads

    def fit(self, X, y, on_epoch=None):
        X, y = training_arrays(X, y)
        mean = X.mean(axis=0)
        scale = X.std(axis=0)
        scale = np.where(scale == 0, 1.0, scale)
        z = (X-mean)/scale
        # Scale target for optimization; predictions returned in original points.
        ym, ys = float(y.mean()), float(y.std())
        ys = ys if ys > 0 else 1.0
        t = (y-ym)/ys
        rng = np.random.default_rng(self.seed)
        def xavier(a,b):
            limit = np.sqrt(6/(a+b))
            return rng.uniform(-limit, limit, size=(a,b))
        weights = (xavier(X.shape[1],self.hidden), np.zeros(self.hidden),
                   xavier(self.hidden,1), np.zeros(1))
        history = []
        for epoch in range(self.epochs):
            order = rng.permutation(len(X))
            for start in range(0,len(X),self.batch_size):
                ix = order[start:start+self.batch_size]
                _, grad = self.loss_gradients(z[ix],t[ix],weights,self.activation)
                weights = tuple(w-self.learning_rate*g for w,g in zip(weights,grad))
            loss, _ = self.loss_gradients(z,t,weights,self.activation)
            if not np.isfinite(loss) or not all(np.isfinite(w).all() for w in weights):
                raise ValueError("Nonfinite training state")
            history.append(loss)
            if on_epoch is not None:
                on_epoch(epoch+1,self.epochs,loss)
        self.mean_, self.scale_ = mean, scale
        self.target_mean_, self.target_scale_ = ym, ys
        self.weights_, self.loss_history_ = weights, history
        return self

    def predict(self,X):
        X = matrix(X)
        if X.shape[1] != len(self.mean_):
            raise ValueError("Feature dimension mismatch")
        _, y = self.forward((X-self.mean_)/self.scale_,self.weights_,self.activation)
        result = y*self.target_scale_+self.target_mean_
        if not np.isfinite(result).all():
            raise ValueError("Nonfinite prediction")
        return result

    def parameters(self):
        return {"architecture":[len(self.mean_),self.hidden,1],
                "activation":self.activation,"output":"linear",
                "mean":self.mean_.tolist(),"scale":self.scale_.tolist(),
                "target_mean":self.target_mean_,"target_scale":self.target_scale_,
                "weights":[w.tolist() for w in self.weights_],
                "learning_rate":self.learning_rate,"epochs":self.epochs,
                "batch_size":self.batch_size,"seed":self.seed}
