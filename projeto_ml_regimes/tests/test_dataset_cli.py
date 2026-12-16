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
            config.write_text(f'''[run]\ninput_path = "{csv_path.as_posix()}"\norigin = "dataset test"\n\n[fold]\ncutoff = "2026-01-05T00:00:00+00:00"\n''', encoding="utf-8")
            completed = subprocess.run(["uv", "run", "projeto-ml-regimes", "dataset", "--config", str(config)], cwd=PROJECT_ROOT, capture_output=True, text=True, check=False)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(set(result["targets"]), {"15m", "30m", "1h", "4h", "D1", "W1"})
            self.assertTrue(Path(result["artifact"]["record_path"]).is_file())
            self.assertEqual(result["rejections"], [])

    def _write_market(self, path: Path) -> None:
        rows=[]; start=datetime(2026,1,5,2,0)
        for minute in range(241):
            point=start+timedelta(minutes=minute); price=100+minute
            rows.append((point.strftime("%Y.%m.%d"),point.strftime("%H:%M"),price,price+1,price-1,price,1,0,1))
        for day in range(1,6):
            point=start+timedelta(days=day); price=400+day
            rows.append((point.strftime("%Y.%m.%d"),point.strftime("%H:%M"),price,price+1,price-1,price,1,0,1))
        with path.open("w", newline="", encoding="utf-8") as file:
            writer=csv.writer(file); writer.writerow(HEADERS); writer.writerows(rows)
