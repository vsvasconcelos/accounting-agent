"""Validação determinística pura de lançamentos contábeis em partidas dobradas."""

from __future__ import annotations

from decimal import Decimal

from accounting_agent.skills.chart_of_accounts import ChartOfAccountsRepository
from accounting_agent.skills.models import (
    Account,
    AccountingEntryProposal,
    ValidationResult,
)


def validate_double_entry(
    proposal: AccountingEntryProposal,
    chart_repo: ChartOfAccountsRepository,
) -> tuple[ValidationResult, Account | None, Account | None]:
    """Valida deterministicamente partidas dobradas e existência das contas no plano.

    Regras verificadas (FR-008 / data-model.md):
    1. valor_debito > 0 e valor_credito > 0;
    2. valor_debito == valor_credito (Decimal exato);
    3. conta_debito existe no plano de contas;
    4. conta_credito existe no plano de contas;
    5. conta_debito != conta_credito;
    6. historico e justificativa preenchidos (não vazios).
    """
    erros: list[str] = []

    debit_code = proposal.conta_debito.strip()
    credit_code = proposal.conta_credito.strip()

    if proposal.valor_debito <= Decimal("0"):
        erros.append(
            f"Valor de débito ({proposal.valor_debito:.2f}) deve ser estritamente positivo (> 0)."
        )

    if proposal.valor_credito <= Decimal("0"):
        erros.append(
            f"Valor de crédito ({proposal.valor_credito:.2f}) deve ser estritamente positivo (> 0)."
        )

    if proposal.valor_debito != proposal.valor_credito:
        erros.append(
            f"Total de débitos ({proposal.valor_debito:.2f}) difere do total de créditos "
            f"({proposal.valor_credito:.2f})."
        )

    debit_account = chart_repo.get_by_code(debit_code) if debit_code else None
    if debit_account is None:
        erros.append(
            f"Conta de débito '{debit_code}' não existe no plano de contas."
        )

    credit_account = chart_repo.get_by_code(credit_code) if credit_code else None
    if credit_account is None:
        erros.append(
            f"Conta de crédito '{credit_code}' não existe no plano de contas."
        )

    if debit_code and credit_code and debit_code == credit_code:
        erros.append(
            f"Conta de débito e conta de crédito não podem ser iguais ('{debit_code}')."
        )

    if not proposal.historico.strip():
        erros.append("Histórico do lançamento não pode ser vazio.")

    if not proposal.justificativa.strip():
        erros.append("Justificativa curta do lançamento não pode ser vazia.")

    result = ValidationResult(valido=len(erros) == 0, erros=erros)
    return result, debit_account, credit_account


def validate_proposal(
    proposal: AccountingEntryProposal,
    chart_repo: ChartOfAccountsRepository,
) -> ValidationResult:
    """Atalho que retorna apenas o ValidationResult determinístico."""
    result, _, _ = validate_double_entry(proposal, chart_repo)
    return result
