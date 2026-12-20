"""External verification of the A2 Investigation Engine CLI seam."""

from __future__ import annotations

import json
import math
import subprocess
import tempfile
import unittest
from pathlib import Path

import pyarrow as pa
import pyarrow.parquet as pq

from ml_regimes.statistical_candles import FEATURE_COLUMNS


PROJECT_ROOT = Path(__file__).resolve().parents[1]
FIXTURE_CONFIG = PROJECT_ROOT / "fixtures" / "a2" / "investigation.toml"


class InvestigationEngineCliTests(unittest.TestCase):
    """Verify the observable dual-input initialization contract."""

    def test_investigate_validates_dual_inputs_and_persists_run_record(
        self,
    ) -> None:
        """The A2 fixture initializes one run with independent identities."""
        completed = subprocess.run(
            [
                "uv",
                "run",
                "projeto-ml-regimes",
                "investigate",
                "--config",
                str(FIXTURE_CONFIG),
            ],
            cwd=PROJECT_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        self.assertEqual(result["status"], "initialized")
        self.assertEqual(set(result["input_identities"]), {"ticks", "raw_m5"})
        self.assertEqual(result["input_identities"]["ticks"]["row_count"], 6)
        self.assertEqual(result["input_identities"]["raw_m5"]["row_count"], 4)
        self.assertEqual(
            result["input_identities"]["ticks"]["origin"],
            "deterministic A2 tick fixture",
        )
        self.assertEqual(
            result["input_identities"]["raw_m5"]["adapter"],
            "tickmill-parquet/v1",
        )
        self.assertEqual(
            len(result["input_identities"]["ticks"]["sha256"]),
            64,
        )
        self.assertIn(
            "<CLOSE>",
            result["input_identities"]["raw_m5"]["schema"][0],
        )
        self.assertTrue(
            result["input_identities"]["raw_m5"]["interval"].endswith(
                "2026-01-01T23:15:00+00:00"
            )
        )

        record_path = Path(result["artifact"]["record_path"])
        config_copy_path = Path(result["artifact"]["config_copy_path"])
        self.assertTrue(record_path.is_file())
        self.assertTrue(config_copy_path.is_file())
        self.assertEqual(
            config_copy_path.read_bytes(),
            FIXTURE_CONFIG.read_bytes(),
        )
        self.assertEqual(
            json.loads(record_path.read_text(encoding="utf-8")),
            result,
        )

    def test_investigate_materializes_statistical_candles_on_raw_m5_grid(
        self,
    ) -> None:
        """One engine run preserves grid, exact features and low activity."""
        completed = subprocess.run(
            [
                "uv",
                "run",
                "projeto-ml-regimes",
                "investigate",
                "--config",
                str(FIXTURE_CONFIG),
            ],
            cwd=PROJECT_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        result = json.loads(completed.stdout)
        candle_paths = result["artifact"]["statistical_candle_paths"]
        self.assertEqual(len(candle_paths), 1)
        table = pq.read_table(candle_paths[0])
        self.assertEqual(table.num_rows, 4)
        self.assertEqual(
            table.column_names[1 : 1 + len(FEATURE_COLUMNS)],
            list(FEATURE_COLUMNS),
        )
        rows = table.to_pylist()

        self.assertEqual(
            [row["interval_start"] for row in rows],
            [
                "2026-01-01T23:00:00+00:00",
                "2026-01-01T23:05:00+00:00",
                "2026-01-01T23:10:00+00:00",
                "2026-01-01T23:15:00+00:00",
            ],
        )
        self.assertEqual(rows[0]["tick_count"], 2)
        self.assertEqual(rows[0]["valid_bid_count"], 2)
        self.assertEqual(rows[0]["valid_spread_pair_count"], 1)
        self.assertAlmostEqual(rows[0]["price_q05"], 0.5)
        self.assertAlmostEqual(rows[0]["price_q50"], 5.0)
        self.assertAlmostEqual(rows[0]["price_q95"], 9.5)
        self.assertAlmostEqual(rows[0]["delta_q50"], 10.0)
        self.assertAlmostEqual(rows[0]["tick_intensity"], math.log1p(2 / 300))
        self.assertAlmostEqual(rows[0]["spread_median"], 20.0)

        self.assertEqual(rows[1]["tick_count"], 1)
        self.assertEqual(rows[1]["valid_bid_count"], 1)
        self.assertAlmostEqual(rows[1]["close_position"], 0.5)
        self.assertAlmostEqual(rows[1]["tick_intensity"], math.log1p(1 / 300))

        zero_flow = rows[2]
        self.assertEqual(zero_flow["tick_count"], 0)
        self.assertEqual(zero_flow["valid_bid_count"], 0)
        self.assertEqual(zero_flow["valid_spread_pair_count"], 0)
        self.assertTrue(zero_flow["feature_valid"])
        self.assertIsNone(zero_flow["feature_invalid_reason"])
        self.assertTrue(
            all(
                zero_flow[column] == 0.0
                for column in table.column_names
                if column
                not in {
                    "interval_start",
                    "tick_count",
                    "valid_bid_count",
                    "valid_spread_pair_count",
                    "feature_valid",
                    "feature_invalid_reason",
                    "low_activity_case",
                }
            )
        )

        partial_quotes = rows[3]
        self.assertEqual(partial_quotes["tick_count"], 3)
        self.assertEqual(partial_quotes["valid_bid_count"], 2)
        self.assertEqual(partial_quotes["valid_spread_pair_count"], 1)
        self.assertEqual(partial_quotes["low_activity_case"], "regular")
        self.assertTrue(partial_quotes["feature_valid"])
        self.assertAlmostEqual(
            partial_quotes["tick_intensity"],
            math.log1p(3 / 300),
        )
        self.assertAlmostEqual(
            partial_quotes["spread_median"],
            10_000 * 0.2 / 102.0,
        )

    def test_investigate_rejects_a_methodological_section_in_toml(
        self,
    ) -> None:
        """Feature variants cannot enter through operational configuration."""
        invalid_config = FIXTURE_CONFIG.with_name("invalid-investigation.toml")
        try:
            invalid_config.write_text(
                FIXTURE_CONFIG.read_text(encoding="utf-8")
                + "\nfeature_count = 50\n",
                encoding="utf-8",
            )
            completed = subprocess.run(
                [
                    "uv",
                    "run",
                    "projeto-ml-regimes",
                    "investigate",
                    "--config",
                    str(invalid_config),
                ],
                cwd=PROJECT_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )
        finally:
            invalid_config.unlink(missing_ok=True)

        self.assertEqual(completed.returncode, 2)
        self.assertIn("training keys are invalid", completed.stderr)

    def test_cli_exposes_only_the_a2_investigation_command(self) -> None:
        """The public CLI does not retain the operational A1 commands."""
        completed = subprocess.run(
            ["uv", "run", "projeto-ml-regimes", "--help"],
            cwd=PROJECT_ROOT,
            check=False,
            capture_output=True,
            text=True,
        )

        self.assertEqual(completed.returncode, 0, completed.stderr)
        self.assertIn("investigate", completed.stdout)
        self.assertNotIn("{run,ingest,dataset,wfa}", completed.stdout)

    def test_investigate_rejects_an_m1_input_as_raw_m5(self) -> None:
        """The raw-candle contract rejects a one-minute temporal grid."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            raw_m1_path = temporary_path / "raw-m1.parquet"
            raw_fixture = (
                PROJECT_ROOT
                / "fixtures"
                / "a2"
                / "raw-m5"
                / "US500_M5_2026-01.parquet"
            )
            raw_m1 = pq.read_table(raw_fixture).set_column(
                1,
                "<TIME>",
                pa.array(["01:01", "01:06", "01:11", "01:16"]),
            )
            pq.write_table(raw_m1, raw_m1_path)
            config_path = temporary_path / "invalid-m1.toml"
            config_path.write_text(
                self._config_for_raw_input(raw_m1_path),
                encoding="utf-8",
            )
            completed = subprocess.run(
                [
                    "uv",
                    "run",
                    "projeto-ml-regimes",
                    "investigate",
                    "--config",
                    str(config_path),
                ],
                cwd=PROJECT_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

        self.assertEqual(completed.returncode, 2)
        self.assertIn("five-minute boundaries", completed.stderr)

    def _config_for_raw_input(self, raw_input: Path) -> str:
        """Create a temporary A2 declaration that reuses the tick fixture."""
        tick_path = PROJECT_ROOT / "fixtures" / "a2" / "ticks"
        configuration = FIXTURE_CONFIG.read_text(encoding="utf-8")
        configuration = configuration.replace(
            'artifact_root = "../../artifacts"',
            f'artifact_root = "{(PROJECT_ROOT / "artifacts").as_posix()}"',
        )
        configuration = configuration.replace(
            'path = "ticks"',
            f'path = "{tick_path.as_posix()}"',
        )
        return configuration.replace(
            'path = "raw-m5"',
            f'path = "{raw_input.as_posix()}"',
        )


if __name__ == "__main__":
    unittest.main()
