"""Etapa de planejamento explícito do AccountingAgent (lista ordenada antes da ação)."""

from __future__ import annotations

from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage

from accounting_agent.agents.prompts import PLANNER_SYSTEM_PROMPT, PLANNER_USER_PROMPT
from accounting_agent.skills.models import ExecutionPlan


def generate_execution_plan(llm: Any, operacao: str) -> ExecutionPlan:
    """Gera um ExecutionPlan estruturado (lista ordenada de etapas) via LLM real."""
    structured_llm = llm.with_structured_output(ExecutionPlan)
    messages = [
        SystemMessage(content=PLANNER_SYSTEM_PROMPT),
        HumanMessage(content=PLANNER_USER_PROMPT.format(operacao=operacao)),
    ]
    result = structured_llm.invoke(messages)
    if isinstance(result, ExecutionPlan):
        return result
    return ExecutionPlan.model_validate(result)
