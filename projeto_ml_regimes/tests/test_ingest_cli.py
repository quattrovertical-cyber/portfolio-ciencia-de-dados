"""External verification of the MT5 ingestion seam."""

from __future__ import annotations

import csv
import json
import subprocess
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]
HEADERS = ["<DATE>", "<TIME>", "<OPEN>", "<HIGH>", "<LOW>", "<CLOSE>", "<TICKVOL>", "<VOL>", "<SPREAD>"]


class IngestCliTests(unittest.TestCase):
    """Verify MT5-compatible input through the public CLI seam."""

    def test_ingest_normalizes_valid_mt5_csv_and_records_identity(self) -> None:
        """A valid local input returns UTC coverage, gap count and identity."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "us500.csv"
            self._write_rows(path, [("2026.01.05", "00:00", "100", "102", "99", "101", "10", "0", "2"), ("2026.01.05", "00:02", "101", "103", "100", "102", "12", "0", "2")])
            completed = self._ingest(path)
            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(result["status"], "accepted")
            self.assertEqual(result["market_data"]["timestamp_timezone"], "UTC")
            self.assertEqual(len(result["market_data"]["gaps"]), 1)
            self.assertEqual(result["market_data"]["bars"][0]["timestamp"], "2026-01-04T22:00:00+00:00")
            self.assertEqual(result["market_data"]["bars"][0]["tick_volume"], 10)
            self.assertEqual(result["input_identity"]["row_count"], 2)
            self.assertEqual(result["input_identity"]["adapter"], "tickmill-mt5-csv")

    def test_ingest_rejects_unordered_bars(self) -> None:
        """Bars out of chronological order are rejected at the contract seam."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "unordered.csv"
            self._write_rows(path, [("2026.01.05", "00:02", "101", "103", "100", "102", "12", "0", "2"), ("2026.01.05", "00:00", "100", "102", "99", "101", "10", "0", "2")])
            completed = self._ingest(path)
            self.assertEqual(completed.returncode, 2)
            self.assertIn("strictly ordered", json.loads(completed.stderr)["reason"])

    def test_ingest_uses_tickmill_dst_offset_after_march_transition(self) -> None:
        """Tickmill server time uses GMT+3 after the documented March transition."""
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / "dst.csv"
            self._write_rows(path, [("2026.03.09", "00:00", "100", "102", "99", "101", "10", "0", "2")])
            result = json.loads(self._ingest(path).stdout)
            self.assertEqual(result["market_data"]["bars"][0]["timestamp"], "2026-03-08T21:00:00+00:00")

    def _ingest(self, path: Path) -> subprocess.CompletedProcess[str]:
        return subprocess.run(["uv", "run", "projeto-ml-regimes", "ingest", "--input", str(path), "--origin", "test fixture"], cwd=PROJECT_ROOT, check=False, capture_output=True, text=True)

    def _write_rows(self, path: Path, rows: list[tuple[str, ...]]) -> None:
        with path.open("w", newline="", encoding="utf-8") as file:
            writer = csv.writer(file)
            writer.writerow(HEADERS)
            writer.writerows(rows)
