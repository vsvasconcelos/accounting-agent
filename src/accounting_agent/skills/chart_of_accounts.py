"""Repositório de leitura do plano de contas simplificado em JSON.

Responsabilidade: carregar, validar unicidade e consultar contas contábeis a
partir de arquivo JSON local (fonte única de verdade para tools e validador).
Fronteira: não conhece prompts, não acessa LLM nem persiste lançamentos.
Referências: ADR-0003, FR-003, FR-004.
"""

from __future__ import annotations

import json
import unicodedata
from pathlib import Path

from pydantic import ValidationError

from accounting_agent.skills.models import Account


class ChartOfAccountsError(RuntimeError):
    """Erro técnico ao carregar ou validar o arquivo do plano de contas."""


def _normalize(text: str) -> str:
    decomposed = unicodedata.normalize("NFKD", text.strip().lower())
    return "".join(ch for ch in decomposed if not unicodedata.combining(ch))


class ChartOfAccountsRepository:
    """Fonte única de verdade do plano de contas carregado a partir de JSON local."""

    def __init__(self, path: Path | str = Path("data/plano_de_contas.json")) -> None:
        """Inicializa o repositório apontando para o arquivo JSON do plano de contas.

        Args:
            path: Caminho para o arquivo JSON versionado do plano de contas.
        """
        self.path = Path(path)

    def load_all(self) -> list[Account]:
        """Carrega e valida todas as contas do arquivo JSON em disco.

        Efeitos colaterais: executa leitura em disco (I/O) em ``self.path``.

        Returns:
            Lista validada de instâncias ``Account`` com códigos únicos.

        Raises:
            ChartOfAccountsError: Se o arquivo não existir, o JSON for inválido,
                alguma conta falhar na validação Pydantic ou houver código duplicado.
        """
        if not self.path.exists():
            raise ChartOfAccountsError(
                f"Arquivo do plano de contas não encontrado: {self.path}"
            )

        try:
            raw = json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError) as exc:
            raise ChartOfAccountsError(
                f"Falha ao ler/interpretar JSON do plano de contas ({self.path}): {exc}"
            ) from exc

        if not isinstance(raw, list) or not raw:
            raise ChartOfAccountsError(
                f"O plano de contas em {self.path} deve ser uma lista JSON não vazia."
            )

        accounts: list[Account] = []
        seen_codes: set[str] = set()
        for idx, item in enumerate(raw):
            try:
                account = Account.model_validate(item)
            except ValidationError as exc:
                raise ChartOfAccountsError(
                    f"Conta inválida no índice {idx} de {self.path}: {exc}"
                ) from exc

            if account.codigo in seen_codes:
                raise ChartOfAccountsError(
                    f"Código de conta duplicado no plano de contas: '{account.codigo}'."
                )
            seen_codes.add(account.codigo)
            accounts.append(account)

        return accounts

    def list_accounts(self, filtro: str | None = None) -> list[Account]:
        """Retorna todas as contas ou filtra por código, nome ou grupo contábil.

        Efeitos colaterais: executa leitura em disco (I/O) via ``load_all()``.

        Args:
            filtro: Termo opcional de busca insensível a maiúsculas e acentos.
                Quando omitido, vazio ou curinga, retorna o plano completo.

        Returns:
            Lista de contas compatíveis com o filtro informado.

        Raises:
            ChartOfAccountsError: Propagado de ``load_all()`` em falha de leitura.
        """
        accounts = self.load_all()
        if not filtro or not filtro.strip():
            return accounts

        term = _normalize(filtro)
        # Por quê: em execuções reais via OpenRouter, LLMs frequentemente enviam
        # strings literais ("none", "null", "*", "todas") em vez de JSON null
        # quando desejam listar o plano completo; tratá-las evita falso retorno vazio.
        if term in {"none", "null", "*", "all", "todas", "todos"}:
            return accounts
        return [
            acc
            for acc in accounts
            if term in _normalize(acc.codigo)
            or term in _normalize(acc.nome)
            or term in _normalize(acc.grupo)
        ]

    def get_by_code(self, codigo: str) -> Account | None:
        """Busca uma conta pelo código exato no plano de contas.

        Efeitos colaterais: executa leitura em disco (I/O) via ``load_all()``.

        Args:
            codigo: Código exato da conta (ex.: formato ``"X.X.X"``).

        Returns:
            Instância ``Account`` correspondente ou ``None`` se não existir.

        Raises:
            ChartOfAccountsError: Propagado de ``load_all()`` em falha de leitura.
        """
        code = codigo.strip()
        for account in self.load_all():
            if account.codigo == code:
                return account
        return None
