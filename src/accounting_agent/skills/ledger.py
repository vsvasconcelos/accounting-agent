"""Repositório de persistência local (JSON ou memória) de lançamentos contábeis.

Responsabilidade: gravar e listar lançamentos ``AccountingEntry`` já aprovados
em arquivo JSON local (``output/lancamentos.json``) ou em memória nos testes.
Fronteira: não executa validação contábil (pressupõe entrada já aprovada por
``skills/double_entry.py``) nem chama LLM.
Referências: ADR-0003, FR-004.
"""

from __future__ import annotations

import json
from pathlib import Path

from accounting_agent.skills.models import AccountingEntry


class LedgerPersistenceError(RuntimeError):
    """Erro técnico ao ler ou gravar o arquivo local de lançamentos."""


class LedgerRepository:
    """Persiste lançamentos aprovados em JSON local ou apenas em memória nos testes.

    Conceito: aplica o padrão *Repository* para desacoplar o armazenamento do
    restante do domínio — em produção grava em ``output/lancamentos.json``,
    enquanto ``in_memory=True`` isola testes automatizados sem I/O em disco.
    """

    def __init__(
        self,
        output_path: Path | str | None = Path("output/lancamentos.json"),
        *,
        in_memory: bool = False,
    ) -> None:
        """Inicializa o repositório em modo arquivo ou memória.

        Args:
            output_path: Caminho do arquivo JSON de saída (ignorado se ``in_memory=True``).
            in_memory: Quando ``True``, mantém os registros apenas em RAM.
        """
        self.in_memory = in_memory
        self.output_path = None if in_memory else Path(output_path or "output/lancamentos.json")
        self._entries: list[AccountingEntry] = []

    def save(self, entry: AccountingEntry) -> AccountingEntry:
        """Registra um lançamento validado, preservando registros anteriores.

        Efeitos colaterais: no modo arquivo, lê o JSON existente, cria o diretório
        pai se necessário e reescreve ``self.output_path`` em UTF-8.

        Args:
            entry: Lançamento ``AccountingEntry`` aprovado deterministicamente.

        Returns:
            A mesma instância ``AccountingEntry`` após persistência bem-sucedida.

        Raises:
            LedgerPersistenceError: Em falha de leitura/escrita ou JSON corrompido.
        """
        if self.in_memory:
            self._entries.append(entry)
            return entry

        assert self.output_path is not None
        try:
            existing = self._read_raw_file()
            # Por quê: model_dump(mode="json") converte Decimal e datetime para
            # representações JSON seguras (strings ISO e decimais) sem perder precisão.
            existing.append(entry.model_dump(mode="json"))
            self.output_path.parent.mkdir(parents=True, exist_ok=True)
            self.output_path.write_text(
                json.dumps(existing, ensure_ascii=False, indent=2) + "\n",
                encoding="utf-8",
            )
        except OSError as exc:
            raise LedgerPersistenceError(
                f"Falha ao persistir lançamento em {self.output_path}: {exc}"
            ) from exc

        self._entries.append(entry)
        return entry

    def list_entries(self) -> list[AccountingEntry]:
        """Lista todos os lançamentos persistidos no repositório.

        Efeitos colaterais: no modo arquivo, executa leitura em disco (I/O).

        Returns:
            Lista cronológica de instâncias ``AccountingEntry``.

        Raises:
            LedgerPersistenceError: Se o arquivo JSON estiver corrompido ou inválido.
        """
        if self.in_memory:
            return list(self._entries)

        raw = self._read_raw_file()
        return [AccountingEntry.model_validate(item) for item in raw]

    def _read_raw_file(self) -> list[dict[str, object]]:
        assert self.output_path is not None
        if not self.output_path.exists():
            return []
        try:
            content = self.output_path.read_text(encoding="utf-8").strip()
            if not content:
                return []
            data = json.loads(content)
        except (OSError, json.JSONDecodeError) as exc:
            raise LedgerPersistenceError(
                f"Falha ao ler arquivo de lançamentos ({self.output_path}): {exc}"
            ) from exc

        if not isinstance(data, list):
            raise LedgerPersistenceError(
                f"Formato inválido em {self.output_path}: esperado uma lista JSON."
            )
        return data
