"""External verification of fold-cutoff dataset targets."""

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


class DatasetCliTests(unittest.TestCase):
    """Verify one complete fold-cutoff target dataset through the CLI."""

    def test_dataset_builds_all_horizons_at_fold_cutoff(self) -> None:
        """A multi-date MT5 fixture yields 15m through W1 targets and an artifact."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); csv_path = root / "market.csv"; self._write_market(csv_path)
            config = root / "dataset.toml"
            config.write_text(f'''[run]\ninput_path = "{csv_path.as_posix()}"\norigin = "dataset test"\n\n[fold]\nis_start = "2026-01-04T00:00:00+00:00"\ncutoff = "2026-01-05T00:00:00+00:00"\noos_end = "2026-01-12T00:00:00+00:00"\n''', encoding="utf-8")
            completed = subprocess.run(["uv", "run", "projeto-ml-regimes", "dataset", "--config", str(config)], cwd=PROJECT_ROOT, capture_output=True, text=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(set(result["targets"]), {"15m", "30m", "1h", "4h", "D1", "W1"})
            self.assertEqual(result["targets"]["15m"]["upper_excursion"], 16.0)
            self.assertEqual(result["targets"]["15m"]["lower_excursion"], 0.0)
            self.assertEqual(result["targets"]["15m"]["amplitude"], 16.0)
            self.assertTrue(Path(result["artifact"]["record_path"]).is_file())
            self.assertEqual(result["rejections"], [])

    def test_dataset_rejects_horizon_with_internal_gap(self) -> None:
        """A missing M1 bar rejects only the unsupported short horizons."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); csv_path = root / "market.csv"; self._write_market(csv_path, skipped_minutes={10})
            result = self._run_dataset(root, csv_path)
            rejected = {item["horizon"]: item["reason"] for item in result["rejections"]}
            self.assertEqual(rejected["15m"], "gap_or_insufficient_support")
            self.assertEqual(rejected["30m"], "gap_or_insufficient_support")
            self.assertNotIn("15m", result["targets"])

    def test_dataset_rejects_targets_beyond_oos_boundary(self) -> None:
        """A fold never emits targets whose endpoint is after its OOS limit."""
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); csv_path = root / "market.csv"; self._write_market(csv_path)
            result = self._run_dataset(root, csv_path, oos_end="2026-01-05T00:14:00+00:00")
            rejected = {item["horizon"]: item["reason"] for item in result["rejections"]}
            self.assertEqual(rejected["15m"], "outside_oos")
            self.assertEqual(rejected["W1"], "outside_oos")
            self.assertEqual(result["targets"], {})

    def _run_dataset(self, root: Path, csv_path: Path, oos_end: str = "2026-01-12T00:00:00+00:00") -> dict[str, object]:
        """Run the public CLI for a generated market fixture and return its record."""
        config = root / "dataset.toml"
        config.write_text(f'''[run]\ninput_path = "{csv_path.as_posix()}"\norigin = "dataset test"\n\n[fold]\nis_start = "2026-01-04T00:00:00+00:00"\ncutoff = "2026-01-05T00:00:00+00:00"\noos_end = "{oos_end}"\n''', encoding="utf-8")
        completed = subprocess.run(["uv", "run", "projeto-ml-regimes", "dataset", "--config", str(config)], cwd=PROJECT_ROOT, capture_output=True, text=True, check=False)
        self.assertEqual(completed.returncode, 0, completed.stderr)
        return json.loads(completed.stdout)

    def _write_market(self, path: Path, skipped_minutes: set[int] | None = None) -> None:
        """Write a continuous broker-time M1 fixture, optionally with known gaps."""
        skipped_minutes = skipped_minutes or set()
        rows=[]; start=datetime(2026,1,5,2,0)
        for minute in range(5 * 24 * 60 + 1):
            if minute in skipped_minutes:
                continue
            point=start+timedelta(minutes=minute); price=100+minute
            rows.append((point.strftime("%Y.%m.%d"),point.strftime("%H:%M"),price,price+1,price-1,price,1,0,1))
        with path.open("w", newline="", encoding="utf-8") as file:
            writer=csv.writer(file); writer.writerow(HEADERS); writer.writerows(rows)
