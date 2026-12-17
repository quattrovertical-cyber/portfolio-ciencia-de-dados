"""External verification of causal walk-forward analysis through the CLI."""

from __future__ import annotations

import csv
import json
import subprocess
import tempfile
import unittest
from datetime import datetime, timedelta
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
HEADERS = ["<DATE>", "<TIME>", "<OPEN>", "<HIGH>", "<LOW>", "<CLOSE>", "<TICKVOL>", "<VOL>", "<SPREAD>"]


class WfaCliTests(unittest.TestCase):
    """Verify the observable causal WFA protocol on a synthetic MT5 fixture."""

    def test_rolling_fold_trains_on_realized_is_targets_and_freezes_oos_predictions(self) -> None:
        """Rolling 21/5 emits one frozen empirical and linear forecast per horizon."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "synthetic-market.csv"
            self._write_synthetic_market(csv_path, trading_dates=31)
            config_path = root / "wfa.toml"
            config_path.write_text(
                f'''[run]\nfixture = "synthetic-wfa/v1"\ninput_path = "{csv_path.as_posix()}"\norigin = "synthetic WFA fixture"\n\n[wfa]\ngeometry = "rolling"\n''',
                encoding="utf-8",
            )

            completed = subprocess.run(
                ["uv", "run", "projeto-ml-regimes", "wfa", "--config", str(config_path)],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            fold = result["folds"][0]
            self.assertEqual(fold["is"]["trading_date_count"], 21)
            self.assertEqual(fold["oos"]["trading_date_count"], 5)
            self.assertLessEqual(fold["training"]["latest_target_end"], fold["cutoff"])
            self.assertEqual({prediction["model"] for prediction in fold["predictions"]}, {"empirical", "linear", "boosting", "fanmlp"})
            self.assertEqual({prediction["horizon"] for prediction in fold["predictions"]}, {"15m", "30m", "1h", "4h", "D1", "W1"})
            self.assertTrue(all(prediction["origin"] == fold["cutoff"] and prediction["status"] == "frozen" for prediction in fold["predictions"]))
            self.assertTrue(all(set(prediction["continuous_targets"]) == {"signed_displacement", "amplitude", "upper_excursion", "lower_excursion", "directional_efficiency"} for prediction in fold["predictions"]))
            reference_predictions = [prediction for prediction in fold["predictions"] if prediction["model"] != "fanmlp"]
            self.assertTrue(all(set(prediction["continuous_targets"]["signed_displacement"]["quantiles"]) == {"0.1", "0.5", "0.9"} for prediction in reference_predictions))
            calibrated_predictions = [prediction for prediction in fold["predictions"] if prediction["model"] in {"linear", "boosting"}]
            self.assertTrue(all(prediction["calibration_latest_target_end"] <= fold["cutoff"] for prediction in calibrated_predictions))
            self.assertEqual({association["horizon"] for association in fold["target_associations"]}, {"15m", "30m", "1h", "4h", "D1", "W1"})
            self.assertTrue(all(association["status"] == "realized_after_freeze" for association in fold["target_associations"]))
            self.assertEqual(fold["rejections"], [])
            fanmlp_predictions = [prediction for prediction in fold["predictions"] if prediction["model"] == "fanmlp"]
            self.assertEqual({prediction["feature_variant"] for prediction in fanmlp_predictions}, {"base_50", "volume_51", "temporal_56", "temporal_volume_57"})
            self.assertEqual(len(fanmlp_predictions), 4 * 6)
            self.assertTrue(all(prediction["output_component_count"] == 132 for prediction in fanmlp_predictions))
            self.assertTrue(all(prediction["feature_width"] in {50, 51, 56, 57} for prediction in fanmlp_predictions))
            self.assertTrue(all(set(prediction["continuous_targets"]["signed_displacement"]["quantiles"]) == {"0.05", "0.1", "0.25", "0.5", "0.75", "0.9", "0.95"} for prediction in fanmlp_predictions))

    def test_anchored_cycle_uses_observed_21_42_and_63_date_windows(self) -> None:
        """Anchored WFA grows only through its declared observed-date cycle."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "synthetic-market.csv"
            self._write_synthetic_market(csv_path, trading_dates=68)
            config_path = root / "wfa.toml"
            config_path.write_text(
                f'''[run]\nfixture = "synthetic-wfa/v1"\ninput_path = "{csv_path.as_posix()}"\norigin = "synthetic WFA fixture"\n\n[wfa]\ngeometry = "anchored"\n''',
                encoding="utf-8",
            )

            completed = subprocess.run(
                ["uv", "run", "projeto-ml-regimes", "wfa", "--config", str(config_path)],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual([fold["is"]["trading_date_count"] for fold in result["folds"]], [21, 42, 63])
            self.assertTrue(all(fold["oos"]["trading_date_count"] == 5 for fold in result["folds"]))

    def test_wfa_exposes_missing_w1_support_as_a_rejection(self) -> None:
        """A gap inside an OOS target path is visible instead of silently omitted."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            csv_path = root / "synthetic-market.csv"
            self._write_synthetic_market(csv_path, trading_dates=31, skipped_minutes={21 * 24 * 60 + 12 * 60})
            config_path = root / "wfa.toml"
            config_path.write_text(
                f'''[run]\nfixture = "synthetic-wfa/v1"\ninput_path = "{csv_path.as_posix()}"\norigin = "synthetic WFA fixture"\n\n[wfa]\ngeometry = "rolling"\n''',
                encoding="utf-8",
            )
            completed = subprocess.run(
                ["uv", "run", "projeto-ml-regimes", "wfa", "--config", str(config_path)],
                cwd=PROJECT_ROOT,
                capture_output=True,
                text=True,
                check=False,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            first_fold = json.loads(completed.stdout)["folds"][0]
            self.assertEqual(first_fold["status"], "rejected")
            self.assertEqual(first_fold["rejections"], [{"reason": "gap_in_fold"}])

    def _write_synthetic_market(self, path: Path, trading_dates: int, skipped_minutes: set[int] | None = None) -> None:
        """Write continuous M1 prices with changing directions for WFA-only tests."""
        start = datetime(2026, 4, 6, 3, 0)
        rows = []
        skipped_minutes = skipped_minutes or set()
        for minute in range(trading_dates * 24 * 60):
            if minute in skipped_minutes:
                continue
            point = start + timedelta(minutes=minute)
            phase = minute % 60
            close = 100 + (phase if phase <= 30 else 60 - phase)
            rows.append((point.strftime("%Y.%m.%d"), point.strftime("%H:%M"), close, close + 1, close - 1, close, 1, 0, 1))
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(HEADERS)
            writer.writerows(rows)


if __name__ == "__main__":
    unittest.main()
