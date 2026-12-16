# Título:       CLI da investigação preditiva de US500
# --------------------------------------------------------------------------------
# Objetivo:     Expõe os subcomandos de bootstrap, ingestão, dataset e WFA,
#               registrando apenas artefatos locais ignorados pelo Git.
# Versão Atual: 0.2.0
# Revisão:      consultar o histórico Git do repositório.
# Histórico de Versões:
# - v0.2.0: Adiciona WFA causal com referências empírica e linear.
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
from ml_regimes.wfa import WfaError, run_wfa


def main() -> int:
    """Execute one public command of the predictive investigation CLI."""
    parser = argparse.ArgumentParser(description="Run a declared predictive investigation step.")
    subcommands = parser.add_subparsers(dest="command", required=True)
    run_parser = subcommands.add_parser("run", help="initialize one investigation run")
    run_parser.add_argument("--config", required=True, type=Path, help="path to investigation TOML")
    ingest_parser = subcommands.add_parser("ingest", help="validate one MT5-compatible local input")
    ingest_parser.add_argument("--input", required=True, type=Path, help="path to local MT5 CSV")
    ingest_parser.add_argument("--origin", required=True, help="human-readable local input origin")
    dataset_parser = subcommands.add_parser("dataset", help="build deterministic fold-cutoff targets")
    dataset_parser.add_argument("--config", required=True, type=Path, help="path to dataset TOML")
    wfa_parser = subcommands.add_parser("wfa", help="run causal walk-forward reference forecasts")
    wfa_parser.add_argument("--config", required=True, type=Path, help="path to WFA TOML")
    arguments = parser.parse_args()

    try:
        if arguments.command == "run":
            result = initialize_investigation_run(arguments.config)
        elif arguments.command == "ingest":
            result = ingest_mt5_csv(arguments.input, arguments.origin)
        elif arguments.command == "dataset":
            result = build_fold_dataset(arguments.config)
        else:
            result = run_wfa(arguments.config)
    except (BootstrapError, InputContractError, DatasetError, WfaError) as error:
        print(json.dumps({"status": "rejected", "reason": str(error)}), file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
