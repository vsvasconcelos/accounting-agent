"""Interface de linha de comando (CLI) do AccountingAgent 0.4."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from accounting_agent.agents.loop import run_accounting_agent
from accounting_agent.config import load_settings


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="accounting-agent",
        description=(
            "AccountingAgent 0.4 — Processa uma operação contábil em texto livre "
            "com planejamento explícito, function calling e validação determinística."
        ),
    )
    parser.add_argument(
        "operacao",
        help="Descrição em texto livre da operação contábil em português.",
    )
    parser.add_argument(
        "--max-iterations",
        type=int,
        default=None,
        help="Sobrescreve o limite máximo de iterações do agent loop (padrão: 8).",
    )
    parser.add_argument(
        "--evidence-dir",
        type=Path,
        default=None,
        help="Sobrescreve a pasta onde o arquivo Markdown de evidência será salvo.",
    )
    parser.add_argument(
        "--ledger-path",
        type=Path,
        default=None,
        help="Sobrescreve o caminho do arquivo JSON de persistência de lançamentos.",
    )
    return parser


def main(argv: Sequence[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)

    overrides: dict[str, object] = {}
    if args.max_iterations is not None:
        overrides["agent_max_iterations"] = args.max_iterations
    if args.evidence_dir is not None:
        overrides["evidence_output_dir"] = args.evidence_dir
    if args.ledger_path is not None:
        overrides["ledger_output_path"] = args.ledger_path

    settings = load_settings(**overrides)
    trace = run_accounting_agent(args.operacao, settings=settings)
    return 0 if trace.status_final == "sucesso" else 1


if __name__ == "__main__":
    sys.exit(main())
