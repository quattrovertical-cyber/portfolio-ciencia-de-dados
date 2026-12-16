"""External verification of the bootstrap investigation-run seam."""

from __future__ import annotations

import json
import subprocess
import tempfile
import unittest
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[1]


class BootstrapCliTests(unittest.TestCase):
    """Verify the observable behavior of a minimal investigation run."""

    def test_uv_cli_initializes_run_and_persists_local_record(self) -> None:
        """A TOML configuration and fixture produce one observable local run record."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            fixture_path = temporary_path / "fixture.json"
            fixture_path.write_text(
                json.dumps(
                    {
                        "fixture": "synthetic-bootstrap",
                        "input_identity": {
                            "origin": "versioned synthetic fixture",
                            "adapter": "synthetic-bootstrap",
                            "interval": "not_applicable",
                            "schema": "bootstrap-fixture/v1",
                            "row_count": 0,
                        },
                    }
                ),
                encoding="utf-8",
            )
            config_path = temporary_path / "investigation.toml"
            config_path.write_text(
                """[run]
name = "synthetic-bootstrap"
fixture_path = "fixture.json"
artifact_root = "artifacts"
""",
                encoding="utf-8",
            )

            completed = subprocess.run(
                [
                    "uv",
                    "run",
                    "projeto-ml-regimes",
                    "run",
                    "--config",
                    str(config_path),
                ],
                cwd=PROJECT_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(completed.returncode, 0, completed.stderr)
            result = json.loads(completed.stdout)
            self.assertEqual(result["status"], "initialized")
            self.assertEqual(result["run_name"], "synthetic-bootstrap")
            self.assertEqual(result["fixture_sha256"], result["artifact"]["fixture_sha256"])
            self.assertEqual(result["input_identity"]["row_count"], 0)
            self.assertEqual(result["input_identity"]["sha256"], result["fixture_sha256"])

            record_path = Path(result["artifact"]["record_path"])
            self.assertTrue(record_path.is_file())
            self.assertEqual(json.loads(record_path.read_text(encoding="utf-8")), result)
            self.assertTrue(record_path.is_relative_to(temporary_path / "artifacts"))

    def test_uv_cli_rejects_an_artifact_root_outside_artifacts(self) -> None:
        """A declared run cannot place generated output in an unprotected directory."""
        with tempfile.TemporaryDirectory() as temporary_directory:
            temporary_path = Path(temporary_directory)
            (temporary_path / "fixture.json").write_text(
                json.dumps(
                    {
                        "fixture": "synthetic-bootstrap",
                        "input_identity": {
                            "origin": "versioned synthetic fixture",
                            "adapter": "synthetic-bootstrap",
                            "interval": "not_applicable",
                            "schema": "bootstrap-fixture/v1",
                            "row_count": 0,
                        },
                    }
                ),
                encoding="utf-8",
            )
            config_path = temporary_path / "investigation.toml"
            config_path.write_text(
                """[run]
name = "synthetic-bootstrap"
fixture_path = "fixture.json"
artifact_root = "outputs"
""",
                encoding="utf-8",
            )

            completed = subprocess.run(
                [
                    "uv",
                    "run",
                    "projeto-ml-regimes",
                    "run",
                    "--config",
                    str(config_path),
                ],
                cwd=PROJECT_ROOT,
                check=False,
                capture_output=True,
                text=True,
            )

            self.assertEqual(completed.returncode, 2)
            self.assertEqual(json.loads(completed.stderr)["status"], "rejected")


if __name__ == "__main__":
    unittest.main()
