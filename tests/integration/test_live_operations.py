"""Testes ponta a ponta reais contra o OpenRouter (sem mockups)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from accounting_agent.agents.evidence import ExecutionRecorder
from accounting_agent.agents.loop import run_accounting_agent
from accounting_agent.config import ConfigurationError, Settings
from accounting_agent.skills.chart_of_accounts import ChartOfAccountsRepository
from accounting_agent.skills.ledger import LedgerRepository

OPERACAO_A = (
    "Pagamento do aluguel do escritório referente a novembro de 2026, "
    "no valor de R$ 2.500,00, por transferência bancária."
)


def _require_live_settings() -> Settings:
    settings = Settings()
    try:
        settings.require_openrouter_api_key()
    except ConfigurationError as exc:
        pytest.fail(
            f"Teste live requer OPENROUTER_API_KEY real configurada no ambiente/.env: {exc}"
        )
    return settings


@pytest.mark.live
def test_live_operacao_a_obrigatoria(tmp_path: Path) -> None:
    """Valida a Operação A obrigatória com LLM real via OpenRouter (FR-001..FR-011, SC-001, SC-005)."""
    settings = _require_live_settings()
    chart_repo = ChartOfAccountsRepository(Path("data/plano_de_contas.json"))
    ledger_repo = LedgerRepository(output_path=tmp_path / "lancamentos.json")
    recorder = ExecutionRecorder(
        evidence_dir=tmp_path / "evidencias",
        secrets=[settings.require_openrouter_api_key()],
    )

    trace = run_accounting_agent(
        OPERACAO_A,
        settings=settings,
        chart_repo=chart_repo,
        ledger_repo=ledger_repo,
        recorder=recorder,
    )

    assert trace.status_final == "sucesso", f"Falha na execução: {trace.mensagem_final}"
    assert trace.plano is not None and len(trace.plano.etapas) >= 2
    assert trace.finished_at is not None
    elapsed = (trace.finished_at - trace.started_at).total_seconds()
    assert elapsed < 30.0, f"Execução excedeu 30s (SC-005): {elapsed:.2f}s"

    called_tools = [c.ferramenta for c in trace.chamadas_ferramentas]
    assert "consultar_plano_de_contas" in called_tools
    assert "registrar_lancamento_contabil" in called_tools

    assert trace.lancamento is not None
    assert trace.lancamento.conta_debito.codigo == "4.1.2"
    assert trace.lancamento.conta_credito.codigo == "1.1.2"
    assert trace.lancamento.valor == Decimal("2500.00")
    assert trace.lancamento.historico.strip()
    assert trace.lancamento.justificativa.strip()
    assert trace.arquivo_evidencia is not None
    assert Path(trace.arquivo_evidencia).exists()
