# Título:       CLI de bootstrap de investigation runs
# --------------------------------------------------------------------------------
# Objetivo:     Inicializa uma investigation run declarada em TOML e registra
#               sua identidade observável em artefato local ignorado pelo Git.
# Versão Atual: 0.1.0
# Revisão:      consultar o histórico Git do repositório.
# --------------------------------------------------------------------------------

"""Command-line interface for the investigation-run bootstrap."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from ml_regimes.bootstrap import BootstrapError, initialize_investigation_run
from ml_regimes.ingestion import InputContractError, ingest_mt5_csv
from ml_regimes.dataset import DatasetError, build_fold_dataset


def main() -> int:
    """Execute the single public command exposed by the bootstrap CLI."""
    parser = argparse.ArgumentParser(description="Initialize a declared investigation run.")
    subcommands = parser.add_subparsers(dest="command", required=True)
    run_parser = subcommands.add_parser("run", help="initialize one investigation run")
    run_parser.add_argument("--config", required=True, type=Path, help="path to investigation TOML")
    ingest_parser = subcommands.add_parser("ingest", help="validate one MT5-compatible local input")
    ingest_parser.add_argument("--input", required=True, type=Path, help="path to local MT5 CSV")
    ingest_parser.add_argument("--origin", required=True, help="human-readable local input origin")
    dataset_parser = subcommands.add_parser("dataset", help="build deterministic fold-cutoff targets")
    dataset_parser.add_argument("--config", required=True, type=Path, help="path to dataset TOML")
    arguments = parser.parse_args()

    try:
        result = initialize_investigation_run(arguments.config) if arguments.command == "run" else (ingest_mt5_csv(arguments.input, arguments.origin) if arguments.command == "ingest" else build_fold_dataset(arguments.config))
    except (BootstrapError, InputContractError, DatasetError) as error:
        print(json.dumps({"status": "rejected", "reason": str(error)}), file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
