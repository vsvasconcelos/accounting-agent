"""Etapa de planejamento explícito do AccountingAgent (lista ordenada antes da ação).

Responsabilidade: invocar o LLM real para produzir um ``ExecutionPlan`` estruturado
antes que qualquer ferramenta contábil seja executada.
Fronteira: não executa ferramentas, não grava evidências em disco nem gerencia
iterações do loop (responsabilidades de ``agents/loop.py``).
Referências: Princípio VI, FR-002.
"""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from accounting_agent.agents.prompts import PLANNER_SYSTEM_PROMPT, PLANNER_USER_PROMPT
from accounting_agent.skills.models import ExecutionPlan


def generate_execution_plan(llm: Any, operacao: str) -> ExecutionPlan:
    """Gera um ``ExecutionPlan`` estruturado (lista ordenada de etapas) via LLM real.

    Efeitos colaterais: executa uma chamada de rede ao provedor de LLM configurado.

    Args:
        llm: Instância de modelo compatível com ``with_structured_output()``
            (ex.: ``ChatOpenAI`` configurado para OpenRouter).
        operacao: Descrição em texto livre da operação contábil em português.

    Returns:
        Instância validada de ``ExecutionPlan`` contendo resumo, lista ordenada
        de etapas e critério explícito de encerramento (``FR-002``).
    """
    # Conceito: with_structured_output(ExecutionPlan) instrui o LLM via JSON Schema
    # e valida a resposta diretamente no modelo Pydantic, garantindo uma lista
    # ordenada iterável em vez de texto livre não estruturado.
    structured_llm = llm.with_structured_output(ExecutionPlan)

    # Conceito: no LangChain, SystemMessage fixa o contrato/papel do planejador
    # enquanto HumanMessage transporta o dado dinâmico da operação do usuário.
    messages = [
        SystemMessage(content=PLANNER_SYSTEM_PROMPT),
        HumanMessage(content=PLANNER_USER_PROMPT.format(operacao=operacao)),
    ]
    result = structured_llm.invoke(messages)
    if isinstance(result, ExecutionPlan):
        return result
    return ExecutionPlan.model_validate(result)
