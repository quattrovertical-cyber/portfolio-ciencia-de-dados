"""PRED-03: reusable reference estimators; no data loading or WFA orchestration."""
import numpy as np
from sklearn.linear_model import Ridge
from sklearn.preprocessing import StandardScaler


def matrix(X):
    X = np.asarray(X, dtype=np.float64)
    if X.ndim != 2 or X.shape[0] == 0 or X.shape[1] == 0 or not np.isfinite(X).all():
        raise ValueError("Expected nonempty finite feature matrix")
    return X


def training_arrays(X, y):
    X = matrix(X)
    y = np.asarray(y, dtype=np.float64)
    if y.shape != (len(X),) or not np.isfinite(y).all():
        raise ValueError("Expected finite one-dimensional target aligned with X")
    return X, y


class ZeroBaseline:
    """Predict zero displacement; fit records only the feature dimension."""

    def fit(self, X, y):
        X, y = training_arrays(X, y)
        self.n_features_ = X.shape[1]
        return self

    def predict(self, X):
        X = matrix(X)
        if X.shape[1] != self.n_features_:
            raise ValueError("Feature dimension mismatch")
        return np.zeros(len(X), dtype=np.float64)


class RidgeBaseline:
    """Linear L2-regularized regression with training-only standardization."""

    def __init__(self, alpha=1.0):
        self.alpha = float(alpha)
        if not np.isfinite(self.alpha) or self.alpha <= 0:
            raise ValueError("alpha must be finite and positive")

    def fit(self, X, y):
        X, y = training_arrays(X, y)
        scaler = StandardScaler()
        z = scaler.fit_transform(X)
        model = Ridge(alpha=self.alpha, fit_intercept=True, solver="svd")
        model.fit(z, y)
        self.scaler_ = scaler
        self.model_ = model
        self.n_features_ = X.shape[1]
        return self

    def predict(self, X):
        X = matrix(X)
        if X.shape[1] != self.n_features_:
            raise ValueError("Feature dimension mismatch")
        result = self.model_.predict(self.scaler_.transform(X))
        if not np.isfinite(result).all():
            raise ValueError("Nonfinite prediction")
        return result

    def parameters(self):
        """Portable numeric representation: predict with standardized inputs."""
        return {"alpha": self.alpha, "mean": self.scaler_.mean_.tolist(),
                "scale": self.scaler_.scale_.tolist(),
                "coef": self.model_.coef_.tolist(),
                "intercept": float(self.model_.intercept_)}


def regression_metrics(y, prediction):
    y = np.asarray(y, dtype=np.float64)
    prediction = np.asarray(prediction, dtype=np.float64)
    if y.ndim != 1 or y.shape != prediction.shape or not len(y):
        raise ValueError("Invalid metric arrays")
    if not np.isfinite(y).all() or not np.isfinite(prediction).all():
        raise ValueError("Nonfinite metric input")
    error = prediction - y
    correct = int(np.count_nonzero(np.sign(prediction) == np.sign(y)))
    return {"n": len(y), "mae": float(np.mean(np.abs(error))),
            "rmse": float(np.sqrt(np.mean(error**2))),
            "bias": float(np.mean(error)),
            "direction_correct": correct,
            "direction_accuracy": correct / len(y),
            "actual_zero": int(np.count_nonzero(y == 0)),
            "predicted_zero": int(np.count_nonzero(prediction == 0)),
            "both_zero": int(np.count_nonzero((y == 0) & (prediction == 0)))}
