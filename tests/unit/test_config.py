"""Testes unitários de configuração (config.py) e factory OpenRouter (llm/openrouter.py)."""

from __future__ import annotations

from pathlib import Path

import pytest
from langchain_openai import ChatOpenAI
from pydantic import SecretStr

from accounting_agent.config import ConfigurationError, Settings
from accounting_agent.llm.openrouter import create_openrouter_llm


def test_settings_defaults_without_env_file(monkeypatch: pytest.MonkeyPatch) -> None:
    for var in (
        "OPENROUTER_API_KEY",
        "OPENROUTER_MODEL",
        "OPENROUTER_BASE_URL",
        "OPENROUTER_TIMEOUT",
        "OPENROUTER_TEMPERATURE",
        "AGENT_MAX_ITERATIONS",
    ):
        monkeypatch.delenv(var, raising=False)

    settings = Settings(_env_file=None)
    assert settings.openrouter_api_key is None
    assert settings.openrouter_model == "openai/gpt-4o-mini"
    assert settings.openrouter_base_url == "https://openrouter.ai/api/v1"
    assert settings.openrouter_timeout == 30
    assert settings.openrouter_temperature == 0.0
    assert settings.agent_max_iterations == 8
    assert settings.chart_of_accounts_path == Path("data/plano_de_contas.json")


def test_require_api_key_raises_when_missing_or_placeholder() -> None:
    empty = Settings(_env_file=None, openrouter_api_key=None)
    with pytest.raises(ConfigurationError, match="OPENROUTER_API_KEY"):
        empty.require_openrouter_api_key()

    placeholder = Settings(
        _env_file=None,
        openrouter_api_key=SecretStr("sk-or-v1-substitua-pela-sua-chave-real"),
    )
    with pytest.raises(ConfigurationError, match="valor de exemplo"):
        placeholder.require_openrouter_api_key()


def test_create_openrouter_llm_configures_chat_openai() -> None:
    settings = Settings(
        _env_file=None,
        openrouter_api_key=SecretStr("sk-or-v1-fake-test-key-123456"),
        openrouter_model="openai/gpt-4o-mini",
        openrouter_base_url="https://openrouter.ai/api/v1",
        openrouter_timeout=45,
        openrouter_temperature=0.0,
    )
    llm = create_openrouter_llm(settings)
    assert isinstance(llm, ChatOpenAI)
    assert llm.model_name == "openai/gpt-4o-mini"
    assert llm.openai_api_base == "https://openrouter.ai/api/v1"
    assert llm.request_timeout == 45
