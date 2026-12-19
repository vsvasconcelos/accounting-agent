"""Repositório de persistência local (JSON ou memória) de lançamentos contábeis."""

from __future__ import annotations

import json
from pathlib import Path

from accounting_agent.skills.models import AccountingEntry


class LedgerPersistenceError(RuntimeError):
    """Erro técnico ao ler ou gravar o arquivo local de lançamentos."""


class LedgerRepository:
    """Persiste lançamentos aprovados em JSON local ou apenas em memória nos testes."""

    def __init__(
        self,
        output_path: Path | str | None = Path("output/lancamentos.json"),
        *,
        in_memory: bool = False,
    ) -> None:
        self.in_memory = in_memory
        self.output_path = None if in_memory else Path(output_path or "output/lancamentos.json")
        self._entries: list[AccountingEntry] = []

    def save(self, entry: AccountingEntry) -> AccountingEntry:
        """Registra um lançamento validado, preservando registros anteriores."""
        if self.in_memory:
            self._entries.append(entry)
            return entry

        assert self.output_path is not None
        try:
            existing = self._read_raw_file()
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
        """Lista todos os lançamentos persistidos."""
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
