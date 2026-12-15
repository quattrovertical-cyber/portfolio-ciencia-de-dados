"""PRED-03 functional check on synthetic data only; no market OOS consumed."""
from datetime import datetime, timezone
from pathlib import Path
from uuid import uuid4
import json
import time
import sys

import numpy as np
import sklearn
from baselines import ZeroBaseline, RidgeBaseline, regression_metrics
from build_supervised_dataset import progress, hashes

ROOT = Path(__file__).resolve().parents[2]


def check(condition, message):
    if not condition:
        raise ValueError(message)


def main():
    started = time.perf_counter()
    run = ROOT / "artifacts/predictive/pred03" / (
        datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "_" + uuid4().hex[:8])
    run.mkdir(parents=True, exist_ok=False)
    report = {"unit": "PRED-03", "schema": 1, "status": "FAIL",
              "scope": "synthetic_only", "market_rows_used": 0,
              "python": sys.version, "numpy": np.__version__,
              "sklearn": sklearn.__version__, "checks": {}}
    try:
        progress("Preparação", 0, 4, started)
        report["code"] = {name: hashes(Path(__file__).with_name(name))
                          for name in ("baselines.py", "check_baselines.py",
                                       "build_supervised_dataset.py")}
        rng = np.random.default_rng(20261213)
        X = rng.normal(size=(200, 50))
        X[:, -1] = 3.0
        X[:, -2] = X[:, 0]
        y = 2 * X[:, 0] - X[:, 1] + 4
        train, test = X[:150], X[150:]
        train_y, test_y = y[:150], y[150:]
        zero = ZeroBaseline().fit(train, train_y)
        z = zero.predict(test)
        check(np.array_equal(z, np.zeros(50)), "Zero baseline incorrect")
        report["checks"]["zero"] = "PASS"
        progress("Referência zero", 1, 4, started)
        ridge = RidgeBaseline(alpha=1.0).fit(train, train_y)
        pred = ridge.predict(test)
        params = ridge.parameters()
        manual = ((test - np.asarray(params["mean"])) /
                  np.asarray(params["scale"])) @ np.asarray(params["coef"]) + params["intercept"]
        np.testing.assert_allclose(pred, manual, rtol=1e-12, atol=1e-12)
        np.testing.assert_allclose(params["mean"], train.mean(axis=0), rtol=1e-12, atol=1e-12)
        check(params["scale"][-1] == 1.0, "Constant column scaling incorrect")
        # Verify Ridge against the analytical regularized normal equations.
        train_z = (train - np.asarray(params["mean"])) / np.asarray(params["scale"])
        centered = train_z - train_z.mean(axis=0)
        reference = np.linalg.solve(centered.T @ centered + np.eye(50),
                                    centered.T @ (train_y - train_y.mean()))
        np.testing.assert_allclose(params["coef"], reference, rtol=1e-9, atol=1e-10)
        before = ridge.parameters()
        ridge.predict(test + 1000)
        check(before == ridge.parameters(), "Prediction mutated fitted parameters")
        report["checks"]["ridge_and_train_only_scaler"] = "PASS"
        progress("Referência Ridge", 2, 4, started)
        report["metrics"] = {"zero": regression_metrics(test_y, z),
                             "ridge": regression_metrics(test_y, pred)}
        check(report["metrics"]["ridge"]["mae"] < report["metrics"]["zero"]["mae"],
              "Synthetic linear signal not recovered")
        known = regression_metrics(np.array([-1., 0., 2.]), np.array([0., 0., 1.]))
        check(np.isclose(known["mae"], 2/3) and np.isclose(known["rmse"], np.sqrt(2/3))
              and known["bias"] == 0 and known["both_zero"] == 1
              and known["direction_correct"] == 2, "Metric check failed")
        report["checks"]["metrics"] = "PASS"
        progress("Métricas", 3, 4, started)
        try:
            ridge.predict(np.ones((2, 49)))
        except ValueError:
            report["checks"]["wrong_dimension_rejected"] = "PASS"
        else:
            raise ValueError("Invalid dimension accepted")
        report["parameters"] = params
        report["status"] = "PASS"
    except Exception as exc:
        report["error"] = repr(exc)
        raise
    finally:
        report["wall_seconds"] = time.perf_counter() - started
        path = run / "report.json"
        path.write_text(json.dumps(report, indent=2, allow_nan=False), encoding="utf-8")
        check(json.loads(path.read_text(encoding="utf-8")) == report, "Report readback failed")
        print(f"Relatório: {path}", flush=True)
    progress("Verificação concluída", 4, 4, started)


if __name__ == "__main__":
    main()
