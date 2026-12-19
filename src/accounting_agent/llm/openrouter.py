"""Factory do modelo de linguagem real via OpenRouter (API compatível com OpenAI)."""

from __future__ import annotations

from langchain_openai import ChatOpenAI

from accounting_agent.config import Settings


def create_openrouter_llm(settings: Settings) -> ChatOpenAI:
    """Cria uma instância real de ChatOpenAI apontando para o endpoint do OpenRouter.

    Exige OPENROUTER_API_KEY válida via variáveis de ambiente; não utiliza mockups
    nem respostas pré-programadas.
    """
    api_key = settings.require_openrouter_api_key()
    return ChatOpenAI(
        model=settings.openrouter_model,
        api_key=api_key,
        base_url=settings.openrouter_base_url,
        timeout=settings.openrouter_timeout,
        temperature=settings.openrouter_temperature,
    )
