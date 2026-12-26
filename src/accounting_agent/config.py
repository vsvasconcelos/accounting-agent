"""Configuração centralizada do AccountingAgent via variáveis de ambiente.

Responsabilidade: carregar e validar parâmetros de provedor LLM, limites do
agent loop e caminhos locais de persistência a partir do ambiente e de ``.env``.
Fronteira: não instancia o cliente HTTP/LLM nem executa lógica do agente.
Referências: ADR-0002, FR-011, Princípio IV.
"""

from __future__ import annotations

from pathlib import Path

from pydantic import Field, SecretStr
from pydantic_settings import BaseSettings, SettingsConfigDict

_PLACEHOLDER_PREFIX = "sk-or-v1-substitua"


class ConfigurationError(ValueError):
    """Erro levantado quando uma configuração obrigatória está ausente ou inválida."""


class Settings(BaseSettings):
    """Configurações da aplicação resolvidas via variáveis de ambiente e ``.env``.

    Conceito: ``BaseSettings`` (``pydantic-settings``) lê automaticamente variáveis
    do sistema operacional com precedência sobre o arquivo ``.env``, convertendo
    e validando tipos (``int``, ``float``, ``Path``, ``SecretStr``) na carga.
    """

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Por quê: SecretStr oculta a chave em repr()/logs por padrão, e o default
    # None permite instanciar Settings em testes offline sem exigir .env real.
    openrouter_api_key: SecretStr | None = Field(default=None)
    openrouter_model: str = Field(default="openai/gpt-4o-mini", min_length=1)
    openrouter_base_url: str = Field(default="https://openrouter.ai/api/v1", min_length=1)
    openrouter_timeout: int = Field(default=30, ge=1)
    openrouter_temperature: float = Field(default=0.0, ge=0.0, le=2.0)

    agent_max_iterations: int = Field(default=8, ge=1)
    chart_of_accounts_path: Path = Field(default=Path("data/plano_de_contas.json"))
    ledger_output_path: Path = Field(default=Path("output/lancamentos.json"))
    evidence_output_dir: Path = Field(default=Path("output/evidencias"))

    def require_openrouter_api_key(self) -> str:
        """Retorna a chave real do OpenRouter ou trava a execução antes da chamada LLM.

        Returns:
            String da chave real configurada em ``OPENROUTER_API_KEY``.

        Raises:
            ConfigurationError: Quando a chave não foi definida, está vazia ou
                mantém o placeholder de ``.env.example`` (``FR-011``).
        """
        # Invariante: só desempacotamos SecretStr no ponto exato da chamada real
        # e rejeitamos placeholders para evitar falhas opacas de autenticação HTTP.
        if self.openrouter_api_key is None:
            raise ConfigurationError(
                "OPENROUTER_API_KEY não configurada. Defina a variável de ambiente ou "
                "crie um arquivo .env a partir de .env.example."
            )

        api_key = self.openrouter_api_key.get_secret_value().strip()
        if not api_key or api_key.startswith(_PLACEHOLDER_PREFIX):
            raise ConfigurationError(
                "OPENROUTER_API_KEY inválida ou ainda com valor de exemplo. "
                "Informe uma chave real do OpenRouter no arquivo .env."
            )
        return api_key


def load_settings(**overrides: object) -> Settings:
    """Carrega ``Settings`` aplicando sobrescritas explícitas de CLI ou testes.

    Efeitos colaterais: lê variáveis de ambiente e o arquivo ``.env`` local.

    Args:
        **overrides: Campos nomeados de ``Settings`` com precedência máxima.

    Returns:
        Instância validada de ``Settings``.
    """
    return Settings(**overrides)
