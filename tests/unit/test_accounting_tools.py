"""Testes unitários de contrato das ferramentas LangChain (accounting_tools.py)."""

from __future__ import annotations

import json
from pathlib import Path

from accounting_agent.skills.chart_of_accounts import ChartOfAccountsRepository
from accounting_agent.skills.ledger import LedgerRepository
from accounting_agent.tools.accounting_tools import create_accounting_tools


def test_consultar_plano_de_contas_success_and_filter() -> None:
    chart_repo = ChartOfAccountsRepository(Path("data/plano_de_contas.json"))
    ledger_repo = LedgerRepository(in_memory=True)
    tools = {t.name: t for t in create_accounting_tools(chart_repo, ledger_repo, "Op A")}

    assert set(tools.keys()) == {
        "consultar_plano_de_contas",
        "registrar_lancamento_contabil",
    }

    all_payload = json.loads(tools["consultar_plano_de_contas"].invoke({}))
    assert all_payload["status"] == "sucesso"
    assert all_payload["total_contas"] == 7

    filtered = json.loads(tools["consultar_plano_de_contas"].invoke({"filtro": "aluguel"}))
    assert filtered["status"] == "sucesso"
    assert filtered["total_contas"] == 1
    assert filtered["contas"][0]["codigo"] == "4.1.2"


def test_consultar_plano_de_contas_returns_erro_tecnico_when_missing(tmp_path: Path) -> None:
    chart_repo = ChartOfAccountsRepository(tmp_path / "missing.json")
    ledger_repo = LedgerRepository(in_memory=True)
    tools = {t.name: t for t in create_accounting_tools(chart_repo, ledger_repo, "Op A")}

    payload = json.loads(tools["consultar_plano_de_contas"].invoke({}))
    assert payload["status"] == "erro_tecnico"
    assert "Não foi possível carregar" in payload["mensagem"]


def test_registrar_lancamento_contabil_success_and_validation_error() -> None:
    chart_repo = ChartOfAccountsRepository(Path("data/plano_de_contas.json"))
    ledger_repo = LedgerRepository(in_memory=True)
    tools = {
        t.name: t
        for t in create_accounting_tools(
            chart_repo, ledger_repo, "Pagamento do aluguel do escritório."
        )
    }

    ok_payload = json.loads(
        tools["registrar_lancamento_contabil"].invoke(
            {
                "conta_debito": "4.1.2",
                "conta_credito": "1.1.2",
                "valor_debito": 2500.00,
                "valor_credito": 2500.00,
                "historico": "Pagamento de aluguel referente a novembro/2026",
                "justificativa": "Despesa de aluguel paga por transferência bancária.",
            }
        )
    )
    assert ok_payload["status"] == "registrado"
    assert ok_payload["validacao"]["valido"] is True
    assert ok_payload["lancamento"]["conta_debito"]["codigo"] == "4.1.2"
    assert ok_payload["lancamento"]["conta_credito"]["codigo"] == "1.1.2"
    assert len(ledger_repo.list_entries()) == 1

    err_payload = json.loads(
        tools["registrar_lancamento_contabil"].invoke(
            {
                "conta_debito": "9.9.9",
                "conta_credito": "1.1.2",
                "valor_debito": 2500.00,
                "valor_credito": 2000.00,
                "historico": "Teste inválido",
                "justificativa": "Teste inválido",
            }
        )
    )
    assert err_payload["status"] == "erro_validacao"
    assert err_payload["validacao"]["valido"] is False
    assert len(err_payload["validacao"]["erros"]) >= 2
    assert len(ledger_repo.list_entries()) == 1
