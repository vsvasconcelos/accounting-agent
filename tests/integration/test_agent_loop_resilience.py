"""Testes determinísticos de resiliência do agent loop (US3 — FR-003, FR-005, FR-006, SC-004).

NOTA: O dublê de LLM abaixo existe EXCLUSIVAMENTE neste arquivo de teste para
exercitar de forma determinística e offline falhas de ferramentas, erros de
validação, retries e limite de iterações — nunca em `src/accounting_agent/`.
"""

from __future__ import annotations

import io
from decimal import Decimal
from pathlib import Path
from typing import Any

from langchain_core.messages import AIMessage

from accounting_agent.agents.evidence import ExecutionRecorder
from accounting_agent.agents.loop import run_accounting_agent
from accounting_agent.agents.prompts import AGENT_SYSTEM_PROMPT, PLANNER_SYSTEM_PROMPT
from accounting_agent.config import Settings
from accounting_agent.skills.chart_of_accounts import (
    ChartOfAccountsError,
    ChartOfAccountsRepository,
)
from accounting_agent.skills.ledger import LedgerRepository
from accounting_agent.skills.models import Account, ExecutionPlan, PlanStep


class _ScriptedStructuredRunner:
    def __init__(self, plan: ExecutionPlan) -> None:
        self._plan = plan

    def invoke(self, messages: list[Any]) -> ExecutionPlan:
        return self._plan


class _ScriptedToolRunner:
    def __init__(self, responses: list[AIMessage], captured_messages: list[list[Any]]) -> None:
        self._responses = list(responses)
        self._captured = captured_messages
        self._index = 0

    def invoke(self, messages: list[Any]) -> AIMessage:
        self._captured.append(list(messages))
        if self._index < len(self._responses):
            msg = self._responses[self._index]
            self._index += 1
            return msg
        return self._responses[-1]


class _ScriptedLLM:
    """Dublê de LLM estritamente de teste para cenários determinísticos de resiliência."""

    def __init__(self, responses: list[AIMessage], plan: ExecutionPlan | None = None) -> None:
        self.plan = plan or ExecutionPlan(
            operacao_resumo="Operação de teste",
            etapas=[
                PlanStep(
                    ordem=1,
                    acao="Consultar o plano de contas",
                    ferramenta_prevista="consultar_plano_de_contas",
                ),
                PlanStep(
                    ordem=2,
                    acao="Validar e registrar lançamento em partidas dobradas",
                    ferramenta_prevista="registrar_lancamento_contabil",
                ),
            ],
            criterio_encerramento="Lançamento validado e registrado ou encerramento claro.",
        )
        self.responses = responses
        self.captured_messages: list[list[Any]] = []
        self.planner_called = False

    def with_structured_output(self, schema: Any) -> _ScriptedStructuredRunner:
        self.planner_called = True
        return _ScriptedStructuredRunner(self.plan)

    def bind_tools(self, tools: list[Any]) -> _ScriptedToolRunner:
        return _ScriptedToolRunner(self.responses, self.captured_messages)


class _FlakyChartRepo(ChartOfAccountsRepository):
    """Falha tecnicamente N vezes antes de delegar ao arquivo JSON real."""

    def __init__(self, path: Path, fail_times: int) -> None:
        super().__init__(path)
        self._remaining_failures = fail_times

    def list_accounts(self, filtro: str | None = None) -> list[Account]:
        if self._remaining_failures > 0:
            self._remaining_failures -= 1
            raise ChartOfAccountsError("Erro transitório simulado ao acessar o plano de contas.")
        return super().list_accounts(filtro=filtro)


def _make_recorder(tmp_path: Path) -> ExecutionRecorder:
    return ExecutionRecorder(
        evidence_dir=tmp_path / "evidencias",
        stream=io.StringIO(),
    )


def _offline_settings(tmp_path: Path, max_iterations: int = 8) -> Settings:
    return Settings(
        _env_file=None,
        agent_max_iterations=max_iterations,
        chart_of_accounts_path=Path("data/plano_de_contas.json"),
        ledger_output_path=tmp_path / "lancamentos.json",
        evidence_output_dir=tmp_path / "evidencias",
    )


def test_validation_error_recovered_on_second_attempt(tmp_path: Path) -> None:
    """1. Erro de validação (conta inexistente) recuperado na tentativa seguinte."""
    llm = _ScriptedLLM(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "c1",
                        "name": "registrar_lancamento_contabil",
                        "args": {
                            "conta_debito": "9.9.9",
                            "conta_credito": "1.1.2",
                            "valor_debito": 2500.0,
                            "valor_credito": 2500.0,
                            "historico": "Aluguel nov/2026",
                            "justificativa": "Tentativa com conta inválida",
                        },
                    }
                ],
            ),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "c2",
                        "name": "consultar_plano_de_contas",
                        "args": {"filtro": "aluguel"},
                    }
                ],
            ),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "c3",
                        "name": "registrar_lancamento_contabil",
                        "args": {
                            "conta_debito": "4.1.2",
                            "conta_credito": "1.1.2",
                            "valor_debito": 2500.0,
                            "valor_credito": 2500.0,
                            "historico": "Aluguel nov/2026",
                            "justificativa": "Despesa com aluguel paga via banco.",
                        },
                    }
                ],
            ),
        ]
    )
    ledger = LedgerRepository(in_memory=True)
    trace = run_accounting_agent(
        "Pagamento do aluguel de R$ 2.500,00 por transferência bancária.",
        settings=_offline_settings(tmp_path),
        llm=llm,
        ledger_repo=ledger,
        recorder=_make_recorder(tmp_path),
    )

    assert trace.status_final == "sucesso"
    assert trace.iteracoes_executadas == 3
    assert trace.chamadas_ferramentas[0].status == "erro_validacao"
    assert trace.lancamento is not None
    assert trace.lancamento.conta_debito.codigo == "4.1.2"
    assert trace.lancamento.valor == Decimal("2500.00")
    assert len(ledger.list_entries()) == 1


def test_validation_error_terminates_after_two_correction_attempts(tmp_path: Path) -> None:
    """2. Erro de validação persistente encerra após 2 tentativas de correção (3 falhas totais)."""
    bad_call = AIMessage(
        content="",
        tool_calls=[
            {
                "id": "bad",
                "name": "registrar_lancamento_contabil",
                "args": {
                    "conta_debito": "9.9.9",
                    "conta_credito": "1.1.2",
                    "valor_debito": 2500.0,
                    "valor_credito": 2000.0,
                    "historico": "Inválido",
                    "justificativa": "Inválido",
                },
            }
        ],
    )
    llm = _ScriptedLLM(responses=[bad_call, bad_call, bad_call, bad_call])
    ledger = LedgerRepository(in_memory=True)
    trace = run_accounting_agent(
        "Pagamento com erro persistente.",
        settings=_offline_settings(tmp_path),
        llm=llm,
        ledger_repo=ledger,
        recorder=_make_recorder(tmp_path),
    )

    assert trace.status_final == "erro_validacao"
    assert trace.lancamento is None
    assert len(ledger.list_entries()) == 0
    assert len(trace.chamadas_ferramentas) == 3
    assert "2 tentativas de correção" in trace.mensagem_final


def test_technical_tool_failure_recovered_on_single_retry(tmp_path: Path) -> None:
    """3. Falha técnica transitória de ferramenta recuperada na 1ª retentativa."""
    llm = _ScriptedLLM(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "c1", "name": "consultar_plano_de_contas", "args": {}}
                ],
            ),
            AIMessage(
                content="",
                tool_calls=[
                    {
                        "id": "c2",
                        "name": "registrar_lancamento_contabil",
                        "args": {
                            "conta_debito": "4.1.1",
                            "conta_credito": "1.1.1",
                            "valor_debito": 480.0,
                            "valor_credito": 480.0,
                            "historico": "Compra material escritório",
                            "justificativa": "Material pago em dinheiro.",
                        },
                    }
                ],
            ),
        ]
    )
    flaky_chart = _FlakyChartRepo(Path("data/plano_de_contas.json"), fail_times=1)
    ledger = LedgerRepository(in_memory=True)
    trace = run_accounting_agent(
        "Compra de material de escritório por R$ 480,00 em dinheiro.",
        settings=_offline_settings(tmp_path),
        llm=llm,
        chart_repo=flaky_chart,
        ledger_repo=ledger,
        recorder=_make_recorder(tmp_path),
    )

    assert trace.status_final == "sucesso"
    assert trace.chamadas_ferramentas[0].status == "erro_tecnico"
    assert trace.chamadas_ferramentas[1].status == "sucesso"
    assert len(ledger.list_entries()) == 1


def test_persistent_technical_failure_stops_after_one_retry(tmp_path: Path) -> None:
    """4. Falha técnica persistente encerra imediatamente após 1 retentativa (2 chamadas totais)."""
    llm = _ScriptedLLM(
        responses=[
            AIMessage(
                content="",
                tool_calls=[
                    {"id": "c1", "name": "consultar_plano_de_contas", "args": {}}
                ],
            )
        ]
    )
    always_broken_chart = _FlakyChartRepo(Path("data/plano_de_contas.json"), fail_times=5)
    ledger = LedgerRepository(in_memory=True)
    trace = run_accounting_agent(
        "Pagamento do aluguel.",
        settings=_offline_settings(tmp_path),
        llm=llm,
        chart_repo=always_broken_chart,
        ledger_repo=ledger,
        recorder=_make_recorder(tmp_path),
    )

    assert trace.status_final == "erro_ferramenta"
    assert trace.lancamento is None
    assert len(ledger.list_entries()) == 0
    assert len(trace.chamadas_ferramentas) == 2
    assert all(c.status == "erro_tecnico" for c in trace.chamadas_ferramentas)


def test_max_iterations_limit_stops_loop_deterministically(tmp_path: Path) -> None:
    """5. Estouro do limite de iterações encerra sem travar e sem inventar lançamento."""
    looping_call = AIMessage(
        content="",
        tool_calls=[{"id": "loop", "name": "consultar_plano_de_contas", "args": {}}],
    )
    llm = _ScriptedLLM(responses=[looping_call])
    ledger = LedgerRepository(in_memory=True)
    trace = run_accounting_agent(
        "Operação que entra em loop.",
        settings=_offline_settings(tmp_path, max_iterations=3),
        llm=llm,
        ledger_repo=ledger,
        recorder=_make_recorder(tmp_path),
    )

    assert trace.status_final == "limite_iteracoes"
    assert trace.iteracoes_executadas == 3
    assert trace.lancamento is None
    assert len(ledger.list_entries()) == 0


def test_empty_input_rejected_before_calling_llm(tmp_path: Path) -> None:
    """6. Entrada vazia rejeitada imediatamente antes de chamar o modelo."""
    llm = _ScriptedLLM(responses=[])
    ledger = LedgerRepository(in_memory=True)
    trace = run_accounting_agent(
        "    ",
        settings=_offline_settings(tmp_path),
        llm=llm,
        ledger_repo=ledger,
        recorder=_make_recorder(tmp_path),
    )

    assert trace.status_final == "entrada_invalida"
    assert trace.iteracoes_executadas == 0
    assert llm.planner_called is False
    assert trace.lancamento is None
    assert len(ledger.list_entries()) == 0


def test_no_chart_of_accounts_embedded_in_prompts_and_missing_data_stops_cleanly(
    tmp_path: Path,
) -> None:
    """7. Plano de contas nunca embutido nos prompts e dados faltantes encerram sem inventar."""
    for code in ("1.1.1", "1.1.2", "1.1.3", "2.1.1", "3.1.1", "4.1.1", "4.1.2"):
        assert code not in PLANNER_SYSTEM_PROMPT
        assert code not in AGENT_SYSTEM_PROMPT
    for name in ("Bancos conta movimento", "Despesa com aluguel", "Receita de serviços"):
        assert name not in PLANNER_SYSTEM_PROMPT
        assert name not in AGENT_SYSTEM_PROMPT

    llm = _ScriptedLLM(
        responses=[
            AIMessage(
                content=(
                    "Não foi possível contabilizar: falta informar o valor "
                    "monetário da operação."
                )
            )
        ]
    )
    ledger = LedgerRepository(in_memory=True)
    trace = run_accounting_agent(
        "Pagamento de aluguel sem informar o valor.",
        settings=_offline_settings(tmp_path),
        llm=llm,
        ledger_repo=ledger,
        recorder=_make_recorder(tmp_path),
    )

    assert trace.status_final == "entrada_invalida"
    assert trace.lancamento is None
    assert "valor" in trace.mensagem_final.lower()
    assert len(ledger.list_entries()) == 0
