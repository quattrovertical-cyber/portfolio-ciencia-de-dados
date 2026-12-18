# Título:       CLI do Investigation Engine A2
# -----------------------------------------------------------------------------
# Objetivo:     Valida e inicializa uma investigation run com Statistical
#               M5 a partir de bases independentes de ticks e candles brutos.
# Versão Atual: 1.0.1
# Revisão:      consultar o histórico Git do repositório.
# -----------------------------------------------------------------------------
# Histórico de Versões:
# - v1.0.0: Inicializa uma investigation run A2 a partir de duas bases Parquet.
# - v1.0.1: Remove os comandos A1 e expõe somente o Investigation Engine.
# -----------------------------------------------------------------------------

"""Command-line interface for the A2 Investigation Engine."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
import sys

from ml_regimes.investigation import (
    InvestigationError,
    initialize_investigation,
)


def main() -> int:
    """Execute the single public A2 investigation command."""
    parser = argparse.ArgumentParser(
        description="Initialize a declared A2 investigation run."
    )
    subcommands = parser.add_subparsers(dest="command", required=True)
    investigate_parser = subcommands.add_parser(
        "investigate",
        help="validate dual Parquet inputs and initialize one run",
    )
    investigate_parser.add_argument(
        "--config",
        required=True,
        type=Path,
        help="path to an A2 investigation TOML",
    )
    arguments = parser.parse_args()

    try:
        result = initialize_investigation(arguments.config)
    except InvestigationError as error:
        response = {"status": "rejected", "reason": str(error)}
        print(json.dumps(response, ensure_ascii=False), file=sys.stderr)
        return 2

    print(json.dumps(result, ensure_ascii=False, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
