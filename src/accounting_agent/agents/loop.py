"""Agent loop controlado do AccountingAgent 0.4 (Ciclo 1).

Responsabilidade: orquestrar planejamento explícito pré-ação, iterações limitadas
com function calling, política diferenciada de falhas e gravação de evidências.
Fronteira: não implementa regras contábeis nem acesso direto a arquivos de dados
(delegados a ``skills/`` e ``tools/``).
Referências: Princípio VI, ADR-0002, FR-002, FR-005, FR-006.
"""

from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage, ToolMessage

from accounting_agent.agents.evidence import ExecutionRecorder, format_plan_lines
from accounting_agent.agents.planner import generate_execution_plan
from accounting_agent.agents.prompts import AGENT_SYSTEM_PROMPT, build_agent_user_prompt
from accounting_agent.config import ConfigurationError, Settings
from accounting_agent.llm.openrouter import create_openrouter_llm
from accounting_agent.skills.chart_of_accounts import ChartOfAccountsRepository
from accounting_agent.skills.ledger import LedgerRepository
from accounting_agent.skills.models import (
    AccountingEntry,
    ExecutionTrace,
    ToolCallRecord,
    ToolCallStatus,
)
from accounting_agent.tools.accounting_tools import create_accounting_tools

MAX_VALIDATION_CORRECTIONS = 2
MAX_TECHNICAL_RETRIES = 1


def _classify_tool_output(raw_output: str) -> tuple[ToolCallStatus, dict[str, Any]]:
    try:
        parsed = json.loads(raw_output)
    except (TypeError, json.JSONDecodeError):
        return "erro_tecnico", {"status": "erro_tecnico", "mensagem": str(raw_output)}

    status = parsed.get("status")
    if status in ("sucesso", "registrado"):
        return "sucesso", parsed
    if status == "erro_validacao":
        return "erro_validacao", parsed
    return "erro_tecnico", parsed


def run_accounting_agent(
    operacao: str,
    *,
    settings: Settings | None = None,
    llm: Any | None = None,
    chart_repo: ChartOfAccountsRepository | None = None,
    ledger_repo: LedgerRepository | None = None,
    recorder: ExecutionRecorder | None = None,
    max_iterations: int | None = None,
) -> ExecutionTrace:
    """Executa o workflow completo: validação, plano explícito, loop e evidência.

    Efeitos colaterais ("side effect" - é tudo o que uma função faz no "mundo externo":
    realiza chamadas de rede ao LLM (OpenRouter via LangChain),
    lê o plano de contas em disco, persiste lançamentos aprovados e grava arquivo
    Markdown de evidência (exceto quando repositórios/recorder são injetados).

    Args:
        operacao: Descrição em texto livre da operação contábil em português.
        settings: Configurações da aplicação (padrão: carregado do ``.env``).
        llm: Instância de LLM injetada opcionalmente (usada em testes).
        chart_repo: Repositório opcional do plano de contas.
        ledger_repo: Repositório opcional de persistência de lançamentos.
        recorder: Gravador opcional de logs/evidências.
        max_iterations: Sobrescrita opcional do limite de iterações (padrão ``8``).

    Returns:
        ``ExecutionTrace`` completo contendo status final, plano, chamadas de
        ferramentas, lançamento validado (se aprovado) e caminho da evidência.
    """
    cfg = settings or Settings()
    max_iter = max_iterations if max_iterations is not None else cfg.agent_max_iterations

    secrets: list[str] = []
    if cfg.openrouter_api_key is not None:
        secrets.append(cfg.openrouter_api_key.get_secret_value())

    rec = recorder or ExecutionRecorder(
        evidence_dir=cfg.evidence_output_dir,
        secrets=secrets,
    )

    started_at = datetime.now(timezone.utc)
    cleaned_op = (operacao or "").strip()

    trace = ExecutionTrace(
        started_at=started_at,
        operacao_entrada=cleaned_op,
        modelo=cfg.openrouter_model,
        max_iteracoes=max_iter,
        status_final="erro_configuracao",
        mensagem_final="",
    )

    rec.log_start(trace.run_id, cfg.openrouter_model, max_iter, cleaned_op or "(vazia)")

    def _finalize(
        status_final: Any,
        mensagem_final: str,
        lancamento: AccountingEntry | None = None,
    ) -> ExecutionTrace:
        trace.status_final = status_final
        trace.mensagem_final = rec.sanitize(mensagem_final)
        trace.lancamento = lancamento
        trace.finished_at = datetime.now(timezone.utc)
        rec.log_finish(trace)
        evidence_path = rec.save_evidence(trace)
        if evidence_path is not None:
            trace.arquivo_evidencia = str(evidence_path)
        return trace

    if not cleaned_op:
        return _finalize(
            "entrada_invalida",
            "Operação contábil vazia. Informe uma descrição clara da operação com valor.",
        )

    if llm is None:
        try:
            llm = create_openrouter_llm(cfg)
        except ConfigurationError as exc:
            return _finalize("erro_configuracao", str(exc))

    c_repo = chart_repo or ChartOfAccountsRepository(cfg.chart_of_accounts_path)
    l_repo = ledger_repo or LedgerRepository(cfg.ledger_output_path)

    # 1. Planejamento explícito antes de agir (FR-002)
    try:
        plan = generate_execution_plan(llm, cleaned_op)
    except Exception as exc:
        return _finalize(
            "erro_ferramenta",
            f"Falha ao gerar o plano explícito antes da execução: {exc}",
        )

    trace.plano = plan
    rec.log_plan(plan)

    # 2. Preparação das ferramentas e início do agent loop controlado (FR-004, FR-005, FR-006)
    tools = create_accounting_tools(c_repo, l_repo, operacao_original=cleaned_op)
    tools_by_name = {tool.name: tool for tool in tools}
    llm_with_tools = llm.bind_tools(tools)

    messages: list[BaseMessage] = [
        SystemMessage(content=AGENT_SYSTEM_PROMPT),
        HumanMessage(content=build_agent_user_prompt(cleaned_op, format_plan_lines(plan))),
    ]

    validation_errors_count = 0

    for iteration in range(1, max_iter + 1):
        trace.iteracoes_executadas = iteration
        try:
            ai_msg = llm_with_tools.invoke(messages)
        except Exception as exc:
            return _finalize(
                "erro_ferramenta",
                f"Falha na comunicação com o modelo na iteração {iteration}: {exc}",
            )

        if not isinstance(ai_msg, AIMessage):
            ai_msg = AIMessage(content=str(ai_msg))
        messages.append(ai_msg)

        tool_calls = getattr(ai_msg, "tool_calls", None) or []
        if not tool_calls:
            content = str(ai_msg.content or "").strip()
            return _finalize(
                "entrada_invalida",
                content
                or (
                    "O agente encerrou sem registrar lançamento "
                    "(dados insuficientes ou conta ausente no plano)."
                ),
            )

        for tc in tool_calls:
            tool_name = tc.get("name", "")
            tool_args = tc.get("args", {}) or {}
            tool_call_id = tc.get("id") or f"call_{iteration}_{tool_name}"

            tool = tools_by_name.get(tool_name)
            if tool is None:
                err_payload = json.dumps(
                    {
                        "status": "erro_validacao",
                        "mensagem": f"Ferramenta desconhecida: '{tool_name}'.",
                    },
                    ensure_ascii=False,
                )
                record = ToolCallRecord(
                    iteracao=iteration,
                    ferramenta=tool_name or "(vazio)",
                    argumentos=rec.sanitize_obj(tool_args),
                    status="erro_validacao",
                    resultado=err_payload,
                )
                trace.chamadas_ferramentas.append(record)
                rec.log_tool_call(record)
                messages.append(ToolMessage(content=err_payload, tool_call_id=tool_call_id))
                validation_errors_count += 1
                if validation_errors_count > MAX_VALIDATION_CORRECTIONS:
                    return _finalize(
                        "erro_validacao",
                        f"Ferramenta desconhecida '{tool_name}' após {MAX_VALIDATION_CORRECTIONS} "
                        "tentativas de correção.",
                    )
                continue

            # Por quê: Q2/FR-006 exige exatamente 1 retentativa controlada em falha
            # técnica (range(2) = tentativa inicial + 1 retry) antes de encerrar.
            raw_output = ""
            call_status: ToolCallStatus = "erro_tecnico"
            parsed_output: dict[str, Any] = {}

            for tech_attempt in range(MAX_TECHNICAL_RETRIES + 1):
                try:
                    raw_output = str(tool.invoke(tool_args))
                except Exception as exc:
                    raw_output = json.dumps(
                        {
                            "status": "erro_tecnico",
                            "mensagem": f"Exceção ao executar '{tool_name}': {exc}",
                        },
                        ensure_ascii=False,
                    )

                call_status, parsed_output = _classify_tool_output(raw_output)
                record = ToolCallRecord(
                    iteracao=iteration,
                    ferramenta=tool_name,
                    argumentos=rec.sanitize_obj(tool_args),
                    status=call_status,
                    resultado=rec.sanitize(raw_output),
                )
                trace.chamadas_ferramentas.append(record)
                rec.log_tool_call(record)

                if call_status != "erro_tecnico":
                    break
                if tech_attempt < MAX_TECHNICAL_RETRIES:
                    rec.log_note(
                        f"Falha técnica em '{tool_name}'. Executando retentativa controlada "
                        f"({tech_attempt + 1}/{MAX_TECHNICAL_RETRIES})."
                    )

            if call_status == "erro_tecnico":
                msg = parsed_output.get("mensagem") or raw_output
                return _finalize(
                    "erro_ferramenta",
                    f"Falha técnica persistente na ferramenta '{tool_name}' "
                    f"após retentativa: {msg}",
                )

            messages.append(ToolMessage(content=raw_output, tool_call_id=tool_call_id))

            # Critério de encerramento por sucesso (FR-005)
            is_registered = (
                tool_name == "registrar_lancamento_contabil"
                and parsed_output.get("status") == "registrado"
            )
            if is_registered:
                entry = AccountingEntry.model_validate(parsed_output["lancamento"])
                return _finalize(
                    "sucesso",
                    "Lançamento contábil validado deterministicamente e registrado com sucesso.",
                    lancamento=entry,
                )

            # Por quê: Q2/FR-006 permite até 2 tentativas de correção após o erro
            # inicial; por isso encerramos estritamente na 3ª falha (> 2).
            if call_status == "erro_validacao":
                validation_errors_count += 1
                if validation_errors_count > MAX_VALIDATION_CORRECTIONS:
                    erros = parsed_output.get("validacao", {}).get("erros") or [raw_output]
                    return _finalize(
                        "erro_validacao",
                        f"Lançamento rejeitado após {MAX_VALIDATION_CORRECTIONS} "
                        "tentativas de correção: "
                        + "; ".join(str(e) for e in erros),
                    )
                rec.log_note(
                    f"Erro de validação ({validation_errors_count}/{MAX_VALIDATION_CORRECTIONS}); "
                    "retornando diagnóstico ao agente para ajuste do plano/proposta."
                )

    return _finalize(
        "limite_iteracoes",
        f"Limite máximo de {max_iter} iterações atingido sem concluir um lançamento válido.",
    )
