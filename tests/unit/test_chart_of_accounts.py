"""Testes unitários do repositório do plano de contas (chart_of_accounts.py)."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from accounting_agent.skills.chart_of_accounts import (
    ChartOfAccountsError,
    ChartOfAccountsRepository,
)


def test_load_official_simplified_chart_of_accounts() -> None:
    repo = ChartOfAccountsRepository(Path("data/plano_de_contas.json"))
    accounts = repo.load_all()
    assert len(accounts) == 7
    codes = {acc.codigo for acc in accounts}
    assert codes == {"1.1.1", "1.1.2", "1.1.3", "2.1.1", "3.1.1", "4.1.1", "4.1.2"}


def test_filter_accounts_by_name_group_and_accents() -> None:
    repo = ChartOfAccountsRepository(Path("data/plano_de_contas.json"))

    despesas = repo.list_accounts(filtro="Despesa")
    assert {acc.codigo for acc in despesas} == {"4.1.1", "4.1.2"}

    servicos = repo.list_accounts(filtro="servicos")
    assert [acc.codigo for acc in servicos] == ["3.1.1"]

    aluguel = repo.get_by_code("4.1.2")
    assert aluguel is not None
    assert aluguel.nome == "Despesa com aluguel"
    assert repo.get_by_code("9.9.9") is None

    for wildcard in ("none", "NULL", "*", "all", "todas", "todos"):
        assert len(repo.list_accounts(filtro=wildcard)) == 7


def test_missing_or_corrupted_chart_raises_error(tmp_path: Path) -> None:
    missing = ChartOfAccountsRepository(tmp_path / "inexistente.json")
    with pytest.raises(ChartOfAccountsError, match="não encontrado"):
        missing.load_all()

    broken_file = tmp_path / "broken.json"
    broken_file.write_text("{json invalido", encoding="utf-8")
    with pytest.raises(ChartOfAccountsError, match="Falha ao ler/interpretar"):
        ChartOfAccountsRepository(broken_file).load_all()


def test_duplicate_account_code_raises_error(tmp_path: Path) -> None:
    dup_file = tmp_path / "dup.json"
    dup_file.write_text(
        json.dumps(
            [
                {"codigo": "1.1.1", "nome": "Caixa", "grupo": "Ativo"},
                {"codigo": "1.1.1", "nome": "Caixa 2", "grupo": "Ativo"},
            ]
        ),
        encoding="utf-8",
    )
    with pytest.raises(ChartOfAccountsError, match="duplicado"):
        ChartOfAccountsRepository(dup_file).load_all()
