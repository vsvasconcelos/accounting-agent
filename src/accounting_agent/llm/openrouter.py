"""Factory do modelo de linguagem real via OpenRouter (API compatível com OpenAI).

Responsabilidade: instanciar ``ChatOpenAI`` configurado para o endpoint do
OpenRouter a partir de ``Settings``, isolando o acoplamento ao provedor.
Fronteira: não constrói prompts, não vincula ferramentas nem executa retries
de loop; proíbe respostas fixas ou mockups em produção.
Referências: ADR-0002, FR-009, Princípio IV.
"""

from __future__ import annotations

from langchain_openai import ChatOpenAI

from accounting_agent.config import Settings


def create_openrouter_llm(settings: Settings) -> ChatOpenAI:
    """Cria uma instância real de ``ChatOpenAI`` apontando para o OpenRouter.

    Conceito: aplica o padrão *factory* para centralizar a criação do cliente LLM.
    O ``ChatOpenAI`` do ``langchain-openai`` funciona com o OpenRouter porque este
    expõe uma API 100% compatível com o protocolo OpenAI quando ``base_url``
    aponta para ``https://openrouter.ai/api/v1`` (``ADR-0002``).

    Args:
        settings: Configurações validadas contendo chave, modelo, ``base_url``,
            ``timeout`` e ``temperature``.

    Returns:
        Instância ``ChatOpenAI`` pronta para ``with_structured_output()`` e
        ``bind_tools()`` em execução real.

    Raises:
        ConfigurationError: Se ``OPENROUTER_API_KEY`` estiver ausente ou ainda
            com o valor de exemplo de ``.env.example``.
    """
    # Invariante: falha explicitamente antes de abrir qualquer conexão caso
    # falte credencial real (FR-009 / FR-011).
    api_key = settings.require_openrouter_api_key()
    return ChatOpenAI(
        model=settings.openrouter_model,
        api_key=api_key,
        base_url=settings.openrouter_base_url,
        timeout=settings.openrouter_timeout,
        temperature=settings.openrouter_temperature,
    )
