"""Interface de linha de comando (CLI) do AccountingAgent 0.4.

Responsabilidade: interpretar argumentos de linha de comando, aplicar sobrescritas
de configuração e traduzir o ``ExecutionTrace`` em código de saída POSIX (0/1).
Fronteira: não contém lógica de planejamento, loop agêntico ou validação contábil.
Referências: ADR-0002, FR-001, FR-010.
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path
from typing import Sequence

from accounting_agent.agents.loop import run_accounting_agent
from accounting_agent.config import load_settings


# Monta o "tradutor" da linha de comando: transforma o texto digitado no terminal em
# argumentos validados e tipados (str, int, Path) e gera o --help automaticamente.
def build_parser() -> argparse.ArgumentParser:
    """Constrói o parser ``argparse`` da CLI ``accounting-agent``.

    Returns:
        Instância configurada de ``argparse.ArgumentParser`` com argumentos e flags.
    """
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
    """Ponto de entrada principal da CLI ``accounting-agent``.

    Efeitos colaterais ("side effects" - indica tudo o que a função altera, lê ou
    dispara fora do seu próprio escopo local): lê variáveis de ambiente/``.env``,
    executa o workflow completo (chamadas ao LLM e I/O de evidências/lançamentos) e
    imprime logs.

    Args:
        argv: Lista opcional de argumentos CLI; quando ``None``, usa ``sys.argv``.

    Returns:
        ``0`` quando ``status_final == "sucesso"``; ``1`` em qualquer encerramento
        por erro, entrada inválida ou limite de iterações.
    """


    # Instancia o parser com as regras de argumentos e flags aceitos pela CLI.
    parser = build_parser()
    args = parser.parse_args(argv)

    # Invariante: só passamos overrides explicitamente informados na CLI para
    # preservar os valores carregados de .env/variáveis de ambiente no Settings.
    overrides: dict[str, object] = {}
    if args.max_iterations is not None:
        overrides["agent_max_iterations"] = args.max_iterations
    if args.evidence_dir is not None:
        overrides["evidence_output_dir"] = args.evidence_dir
    if args.ledger_path is not None:
        overrides["ledger_output_path"] = args.ledger_path

    # Desempacota o dicionario em argumentos nomeados (flags da CLI sobrescrevem o .env).
    settings = load_settings(**overrides)
    # Dispara o workflow agêntico (planejamento, loop com ferramentas e validação) e
    # recebe o ExecutionTrace com o status final, plano, chamadas e lançamento gerado.
    trace = run_accounting_agent(args.operacao, settings=settings)
    return 0 if trace.status_final == "sucesso" else 1


if __name__ == "__main__":
    sys.exit(main())
