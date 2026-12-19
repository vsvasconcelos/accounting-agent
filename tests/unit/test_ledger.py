"""Testes unitários do repositório de lançamentos (ledger.py)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from accounting_agent.skills.ledger import LedgerPersistenceError, LedgerRepository
from accounting_agent.skills.models import Account, AccountingEntry


def _sample_entry(valor: str = "2500.00") -> AccountingEntry:
    return AccountingEntry(
        operacao_original="Pagamento do aluguel do escritório.",
        conta_debito=Account(codigo="4.1.2", nome="Despesa com aluguel", grupo="Despesa"),
        conta_credito=Account(codigo="1.1.2", nome="Bancos conta movimento", grupo="Ativo"),
        valor=Decimal(valor),
        historico="Pagamento do aluguel referente a novembro/2026",
        justificativa="Reconhecimento de despesa de aluguel com saída bancária.",
    )


def test_ledger_in_memory_does_not_write_file() -> None:
    repo = LedgerRepository(in_memory=True)
    entry = _sample_entry()
    repo.save(entry)
    entries = repo.list_entries()
    assert len(entries) == 1
    assert entries[0].id == entry.id
    assert entries[0].valor == Decimal("2500.00")


def test_ledger_file_persistence_appends_entries(tmp_path: Path) -> None:
    output = tmp_path / "nested" / "lancamentos.json"
    repo = LedgerRepository(output_path=output)
    repo.save(_sample_entry("2500.00"))
    repo.save(_sample_entry("480.00"))

    assert output.exists()
    reloaded = LedgerRepository(output_path=output).list_entries()
    assert [e.valor for e in reloaded] == [Decimal("2500.00"), Decimal("480.00")]


def test_ledger_corrupted_file_raises_persistence_error(tmp_path: Path) -> None:
    corrupted = tmp_path / "lancamentos.json"
    corrupted.write_text("{invalido", encoding="utf-8")
    repo = LedgerRepository(output_path=corrupted)
    with pytest.raises(LedgerPersistenceError, match="Falha ao ler"):
        repo.list_entries()
