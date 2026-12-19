"""Testes unitários do validador determinístico de partidas dobradas (double_entry.py)."""

from __future__ import annotations

from decimal import Decimal
from pathlib import Path

import pytest

from accounting_agent.skills.chart_of_accounts import ChartOfAccountsRepository
from accounting_agent.skills.double_entry import validate_double_entry, validate_proposal
from accounting_agent.skills.models import AccountingEntryProposal


@pytest.fixture
def chart_repo() -> ChartOfAccountsRepository:
    return ChartOfAccountsRepository(Path("data/plano_de_contas.json"))


@pytest.mark.parametrize(
    ("debito", "credito", "valor"),
    [
        ("4.1.2", "1.1.2", Decimal("2500.00")),  # Operação A
        ("4.1.1", "1.1.1", Decimal("480.00")),   # Operação B
        ("1.1.2", "1.1.3", Decimal("1200.00")),  # Operação C
    ],
)
def test_valid_double_entry_proposals(
    chart_repo: ChartOfAccountsRepository,
    debito: str,
    credito: str,
    valor: Decimal,
) -> None:
    proposal = AccountingEntryProposal(
        conta_debito=debito,
        conta_credito=credito,
        valor_debito=valor,
        valor_credito=valor,
        historico="Histórico contábil válido",
        justificativa="Justificativa curta coerente.",
    )
    result, acc_d, acc_c = validate_double_entry(proposal, chart_repo)
    assert result.valido is True
    assert result.erros == []
    assert acc_d is not None and acc_d.codigo == debito
    assert acc_c is not None and acc_c.codigo == credito


def test_rejects_unbalanced_debit_and_credit(chart_repo: ChartOfAccountsRepository) -> None:
    proposal = AccountingEntryProposal(
        conta_debito="4.1.2",
        conta_credito="1.1.2",
        valor_debito="2500.00",
        valor_credito="2400.00",
        historico="Aluguel",
        justificativa="Teste desequilibrado",
    )
    result = validate_proposal(proposal, chart_repo)
    assert result.valido is False
    assert any("difere" in err for err in result.erros)


def test_rejects_zero_or_negative_values(chart_repo: ChartOfAccountsRepository) -> None:
    proposal = AccountingEntryProposal(
        conta_debito="4.1.2",
        conta_credito="1.1.2",
        valor_debito=Decimal("0.00"),
        valor_credito=Decimal("-10.00"),
        historico="Aluguel",
        justificativa="Teste valor inválido",
    )
    result = validate_proposal(proposal, chart_repo)
    assert result.valido is False
    assert any("débito" in err and "estritamente positivo" in err for err in result.erros)
    assert any("crédito" in err and "estritamente positivo" in err for err in result.erros)


def test_rejects_unknown_accounts_same_account_and_empty_texts(
    chart_repo: ChartOfAccountsRepository,
) -> None:
    proposal = AccountingEntryProposal(
        conta_debito="9.9.9",
        conta_credito="9.9.9",
        valor_debito="100.00",
        valor_credito="100.00",
        historico="   ",
        justificativa="",
    )
    result = validate_proposal(proposal, chart_repo)
    assert result.valido is False
    assert any("Conta de débito '9.9.9' não existe" in err for err in result.erros)
    assert any("Conta de crédito '9.9.9' não existe" in err for err in result.erros)
    assert any("não podem ser iguais" in err for err in result.erros)
    assert any("Histórico" in err for err in result.erros)
    assert any("Justificativa" in err for err in result.erros)
