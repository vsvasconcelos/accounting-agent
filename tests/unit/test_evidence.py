"""Testes unitários de observabilidade, ordem cronológica e sanitização (evidence.py)."""

from __future__ import annotations

import io
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from pathlib import Path

from accounting_agent.agents.evidence import ExecutionRecorder
from accounting_agent.skills.models import (
    Account,
    AccountingEntry,
    ExecutionPlan,
    ExecutionTrace,
    PlanStep,
    ToolCallRecord,
)


def _sample_trace(api_key_leak: str = "") -> ExecutionTrace:
    start = datetime(2026, 12, 19, 16, 0, 0, tzinfo=timezone.utc)
    end = start + timedelta(seconds=5)
    plan = ExecutionPlan(
        operacao_resumo="Pagamento de aluguel",
        etapas=[
            PlanStep(
                ordem=1,
                acao="Consultar plano de contas",
                ferramenta_prevista="consultar_plano_de_contas",
            ),
            PlanStep(
                ordem=2,
                acao="Registrar lançamento validado",
                ferramenta_prevista="registrar_lancamento_contabil",
            ),
        ],
        criterio_encerramento="Lançamento registrado com sucesso.",
    )
    entry = AccountingEntry(
        operacao_original="Pagamento do aluguel de R$ 2.500,00.",
        conta_debito=Account(codigo="4.1.2", nome="Despesa com aluguel", grupo="Despesa"),
        conta_credito=Account(codigo="1.1.2", nome="Bancos conta movimento", grupo="Ativo"),
        valor=Decimal("2500.00"),
        historico="Pagamento de aluguel nov/2026",
        justificativa="Despesa de aluguel paga via transferência bancária.",
    )
    calls = [
        ToolCallRecord(
            iteracao=1,
            ferramenta="consultar_plano_de_contas",
            argumentos={"filtro": f"aluguel {api_key_leak}".strip()},
            status="sucesso",
            resultado='{"status": "sucesso", "total_contas": 1}',
        ),
        ToolCallRecord(
            iteracao=2,
            ferramenta="registrar_lancamento_contabil",
            argumentos={"conta_debito": "4.1.2", "conta_credito": "1.1.2"},
            status="sucesso",
            resultado=f'{{"status": "registrado", "debug": "{api_key_leak}"}}',
        ),
    ]
    return ExecutionTrace(
        run_id="run-test-001",
        started_at=start,
        finished_at=end,
        operacao_entrada="Pagamento do aluguel de R$ 2.500,00.",
        modelo="openai/gpt-4o-mini",
        plano=plan,
        iteracoes_executadas=2,
        max_iteracoes=8,
        chamadas_ferramentas=calls,
        status_final="sucesso",
        lancamento=entry,
        mensagem_final="Lançamento registrado com sucesso.",
    )


def test_evidence_preserves_chronological_order_in_terminal_and_markdown(
    tmp_path: Path,
) -> None:
    buf = io.StringIO()
    recorder = ExecutionRecorder(evidence_dir=tmp_path / "evidencias", stream=buf)
    trace = _sample_trace()

    recorder.log_start(trace.run_id, trace.modelo, trace.max_iteracoes, trace.operacao_entrada)
    assert trace.plano is not None
    recorder.log_plan(trace.plano)
    for call in trace.chamadas_ferramentas:
        recorder.log_tool_call(call)
    recorder.log_finish(trace)
    saved_path = recorder.save_evidence(trace)

    terminal_out = buf.getvalue()
    assert terminal_out.index("Operação recebida:") < terminal_out.index("Plano Explícito Gerado")
    assert (
        terminal_out.index("Plano Explícito Gerado")
        < terminal_out.index("consultar_plano_de_contas")
    )
    assert (
        terminal_out.index("consultar_plano_de_contas")
        < terminal_out.index("registrar_lancamento_contabil")
    )
    assert (
        terminal_out.index("registrar_lancamento_contabil")
        < terminal_out.index("Validação determinística: APROVADA")
    )

    assert saved_path is not None and saved_path.exists()
    md = saved_path.read_text(encoding="utf-8")
    assert md.index("## 2. Operação Recebida") < md.index("## 3. Plano Explícito Gerado")
    assert md.index("## 3. Plano Explícito Gerado") < md.index("## 4. Execução do Agent Loop")
    assert (
        md.index("## 4. Execução do Agent Loop")
        < md.index("## 5. Validação Determinística e Resultado Final")
    )
    assert "4.1.2" in md and "1.1.2" in md and "R$ 2.500,00" in md


def test_evidence_redacts_configured_secrets_and_openrouter_tokens(tmp_path: Path) -> None:
    secret_key = "sk-or-v1-supersecretkey9876543210abcdef"
    other_token = "sk-or-v1-anotherleakedtoken1234567890"
    buf = io.StringIO()
    recorder = ExecutionRecorder(
        evidence_dir=tmp_path / "evidencias",
        secrets=[secret_key],
        stream=buf,
    )
    trace = _sample_trace(api_key_leak=f"{secret_key} {other_token}")

    recorder.log_start(trace.run_id, trace.modelo, trace.max_iteracoes, trace.operacao_entrada)
    for call in trace.chamadas_ferramentas:
        recorder.log_tool_call(call)
    recorder.log_finish(trace)
    saved_path = recorder.save_evidence(trace)

    terminal_out = buf.getvalue()
    assert secret_key not in terminal_out
    assert other_token not in terminal_out
    assert "[REDACTED]" in terminal_out

    assert saved_path is not None
    md = saved_path.read_text(encoding="utf-8")
    assert secret_key not in md
    assert other_token not in md
    assert "[REDACTED]" in md


def test_evidence_renders_failure_trace_without_entry(tmp_path: Path) -> None:
    buf = io.StringIO()
    recorder = ExecutionRecorder(evidence_dir=tmp_path / "evidencias", stream=buf)
    trace = ExecutionTrace(
        run_id="run-fail-001",
        operacao_entrada="Pagamento sem valor.",
        modelo="openai/gpt-4o-mini",
        max_iteracoes=8,
        status_final="entrada_invalida",
        mensagem_final="Falta informar o valor monetário.",
    )
    recorder.log_finish(trace)
    saved_path = recorder.save_evidence(trace)

    assert saved_path is not None and saved_path.exists()
    md = saved_path.read_text(encoding="utf-8")
    assert "entrada_invalida" in md
    assert "Falta informar o valor monetário." in md
    assert "Validação Determinística** | Aprovada" not in md
