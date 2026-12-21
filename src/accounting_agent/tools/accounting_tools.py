"""Ferramentas LangChain (function calling) do AccountingAgent (Ciclo 1).

Responsabilidade: expor consulta ao plano de contas e validação/registro de
lançamentos com schemas Pydantic e retornos JSON estruturados para o LLM.
Fronteira: não orquestra iterações do loop nem instancia o cliente OpenRouter.
Referências: ADR-0002, ADR-0003, FR-003, FR-004, FR-008.
"""

from __future__ import annotations

import json
from typing import Any

from langchain_core.tools import BaseTool, StructuredTool
from pydantic import BaseModel, Field, ValidationError

from accounting_agent.skills.chart_of_accounts import (
    ChartOfAccountsError,
    ChartOfAccountsRepository,
)
from accounting_agent.skills.double_entry import validate_double_entry
from accounting_agent.skills.ledger import LedgerPersistenceError, LedgerRepository
from accounting_agent.skills.models import AccountingEntry, AccountingEntryProposal


class ConsultarPlanoInput(BaseModel):
    """Schema de entrada da ferramenta consultar_plano_de_contas."""

    filtro: str | None = Field(
        default=None,
        description=(
            "Filtro opcional por código, parte do nome ou grupo contábil "
            "(Ativo, Passivo, Receita, Despesa). Vazio ou nulo retorna todas as contas."
        ),
    )


class RegistrarLancamentoInput(BaseModel):
    """Schema de entrada da ferramenta registrar_lancamento_contabil."""

    # Por quê: os exemplos nos Field(description=...) usam valores neutros
    # ('X.X.X' e 100.00) para não vazar códigos ou valores do gabarito no JSON
    # Schema enviado ao LLM durante o function calling (FR-003).
    conta_debito: str = Field(
        ...,
        description="Código da conta debitada conforme o plano de contas (formato 'X.X.X').",
    )
    conta_credito: str = Field(
        ...,
        description="Código da conta creditada conforme o plano de contas (formato 'X.X.X').",
    )
    valor_debito: float | str = Field(
        ...,
        description="Valor monetário a débito (positivo, 2 casas decimais, ex.: 100.00).",
    )
    valor_credito: float | str = Field(
        ...,
        description="Valor monetário a crédito (deve ser igual ao valor_debito, ex.: 100.00).",
    )
    historico: str = Field(
        ...,
        description="Descrição objetiva e clara do fato contábil.",
    )
    justificativa: str = Field(
        ...,
        description="Justificativa curta explicando a escolha das contas de débito e crédito.",
    )


def _to_json(payload: dict[str, Any]) -> str:
    return json.dumps(payload, ensure_ascii=False)


def create_accounting_tools(
    chart_repo: ChartOfAccountsRepository,
    ledger_repo: LedgerRepository,
    operacao_original: str,
) -> list[BaseTool]:
    """Cria as ferramentas LangChain vinculadas aos repositórios da execução.

    Efeitos colaterais: as ferramentas retornadas realizam leitura do plano de
    contas e gravação de lançamentos em disco (ou em memória nos testes).

    Args:
        chart_repo: Repositório do plano de contas simplificado (``ADR-0003``).
        ledger_repo: Repositório de persistência dos lançamentos aprovados.
        operacao_original: Texto livre original submetido pelo usuário.

    Returns:
        Lista com ``consultar_plano_de_contas`` e ``registrar_lancamento_contabil``.
    """

    def consultar_plano_de_contas(filtro: str | None = None) -> str:
        try:
            accounts = chart_repo.list_accounts(filtro=filtro)
            return _to_json(
                {
                    "status": "sucesso",
                    "total_contas": len(accounts),
                    "contas": [acc.model_dump(mode="json") for acc in accounts],
                }
            )
        except (ChartOfAccountsError, Exception) as exc:
            return _to_json(
                {
                    "status": "erro_tecnico",
                    "mensagem": f"Não foi possível carregar o plano de contas: {exc}",
                }
            )

    def registrar_lancamento_contabil(
        conta_debito: str,
        conta_credito: str,
        valor_debito: float | str,
        valor_credito: float | str,
        historico: str,
        justificativa: str,
    ) -> str:
        try:
            proposal = AccountingEntryProposal(
                conta_debito=conta_debito,
                conta_credito=conta_credito,
                valor_debito=valor_debito,
                valor_credito=valor_credito,
                historico=historico,
                justificativa=justificativa,
            )
        except (ValidationError, ValueError) as exc:
            return _to_json(
                {
                    "status": "erro_validacao",
                    "validacao": {
                        "valido": False,
                        "erros": [f"Dados inválidos na proposta de lançamento: {exc}"],
                    },
                }
            )

        try:
            validation, debit_account, credit_account = validate_double_entry(
                proposal, chart_repo
            )
        except (ChartOfAccountsError, Exception) as exc:
            return _to_json(
                {
                    "status": "erro_tecnico",
                    "mensagem": (
                        "Falha técnica ao validar lançamento contra o plano de contas: "
                        f"{exc}"
                    ),
                }
            )

        if not validation.valido or debit_account is None or credit_account is None:
            return _to_json(
                {
                    "status": "erro_validacao",
                    "validacao": validation.model_dump(mode="json"),
                }
            )

        entry = AccountingEntry(
            operacao_original=operacao_original,
            conta_debito=debit_account,
            conta_credito=credit_account,
            valor=proposal.valor_debito,
            historico=proposal.historico.strip(),
            justificativa=proposal.justificativa.strip(),
        )

        try:
            saved = ledger_repo.save(entry)
        except (LedgerPersistenceError, Exception) as exc:
            return _to_json(
                {
                    "status": "erro_tecnico",
                    "mensagem": f"Falha ao persistir o lançamento: {exc}",
                }
            )

        return _to_json(
            {
                "status": "registrado",
                "validacao": validation.model_dump(mode="json"),
                "lancamento": saved.model_dump(mode="json"),
            }
        )

    tool_consultar = StructuredTool.from_function(
        func=consultar_plano_de_contas,
        name="consultar_plano_de_contas",
        description=(
            "Consulta o plano de contas simplificado oficial a partir do arquivo local. "
            "Use sempre esta ferramenta para descobrir os códigos e nomes exatos das contas "
            "antes de propor ou registrar qualquer lançamento contábil."
        ),
        args_schema=ConsultarPlanoInput,
    )

    tool_registrar = StructuredTool.from_function(
        func=registrar_lancamento_contabil,
        name="registrar_lancamento_contabil",
        description=(
            "Valida deterministicamente um lançamento em partidas dobradas (débitos iguais "
            "a créditos, contas existentes no plano de contas, valor positivo) e registra "
            "o lançamento aprovado."
        ),
        args_schema=RegistrarLancamentoInput,
    )

    return [tool_consultar, tool_registrar]
