"""Entidades de domínio Pydantic v2 do AccountingAgent (Ciclo 1).

Responsabilidade: definir contratos tipados de entrada, plano, lançamento
contábil, validação determinística e trilha de execução com precisão monetária.
Fronteira: não executa I/O em disco, não chama LLM nem aplica regras de negócio
contra o plano de contas (delegadas a ``skills/double_entry.py``).
Referências: FR-007, FR-008, data-model.md.
"""

from __future__ import annotations

from datetime import datetime, timezone
from decimal import ROUND_HALF_UP, Decimal, InvalidOperation
from typing import Any, Literal
from uuid import uuid4

from pydantic import BaseModel, Field, field_validator

AccountGroup = Literal["Ativo", "Passivo", "Receita", "Despesa"]
ToolCallStatus = Literal["sucesso", "erro_validacao", "erro_tecnico"]
ExecutionStatus = Literal[
    "sucesso",
    "erro_validacao",
    "erro_ferramenta",
    "limite_iteracoes",
    "entrada_invalida",
    "erro_configuracao",
]

# Por quê: valores monetários em contabilidade nunca usam float binário
# (sujeito a erros como 0.1 + 0.2 != 0.3); Decimal com ROUND_HALF_UP garante
# arredondamento comercial exato em 2 casas decimais (FR-008).
_TWO_PLACES = Decimal("0.01")


def quantize_money(value: Decimal | int | float | str) -> Decimal:
    """Converte um valor numérico ou string para ``Decimal`` com 2 casas decimais.

    Args:
        value: Valor monetário em ``Decimal``, ``int``, ``float`` ou ``str``.

    Returns:
        Instância ``Decimal`` finita arredondada com ``ROUND_HALF_UP`` (``0.01``).

    Raises:
        ValueError: Se o valor não puder ser convertido ou não for finito.
    """
    try:
        dec = value if isinstance(value, Decimal) else Decimal(str(value).strip())
    except (InvalidOperation, ValueError) as exc:
        raise ValueError(f"Valor monetário inválido: {value!r}") from exc
    if not dec.is_finite():
        raise ValueError(f"Valor monetário não finito: {value!r}")
    return dec.quantize(_TWO_PLACES, rounding=ROUND_HALF_UP)


class Account(BaseModel):
    """Conta contábil do plano de contas simplificado."""

    codigo: str = Field(..., pattern=r"^\d+\.\d+\.\d+$")
    nome: str = Field(..., min_length=1)
    grupo: AccountGroup

    @field_validator("nome")
    @classmethod
    def _strip_nome(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("O nome da conta não pode ser vazio.")
        return cleaned


class PlanStep(BaseModel):
    """Etapa individual de um plano de execução ordenado."""

    ordem: int = Field(..., ge=1)
    acao: str = Field(..., min_length=1)
    ferramenta_prevista: str | None = Field(default=None)

    @field_validator("acao")
    @classmethod
    def _strip_acao(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("A descrição da etapa não pode ser vazia.")
        return cleaned


class ExecutionPlan(BaseModel):
    """Plano explícito gerado pelo agente antes de executar ferramentas."""

    operacao_resumo: str = Field(..., min_length=1)
    etapas: list[PlanStep] = Field(..., min_length=2)
    criterio_encerramento: str = Field(..., min_length=1)

    @field_validator("operacao_resumo", "criterio_encerramento")
    @classmethod
    def _strip_text(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Campo obrigatório não pode ser vazio.")
        return cleaned


class AccountingEntryProposal(BaseModel):
    """Rascunho não confiável de lançamento proposto pelo LLM antes da validação.

    Conceito: separa explicitamente a entrada crua vinda do function calling
    (que pode conter contas inexistentes ou débito != crédito) do lançamento
    aprovado (``AccountingEntry``). As regras de domínio são checadas em bloco
    por ``validate_double_entry()`` (FR-008).
    """

    conta_debito: str = Field(...)
    conta_credito: str = Field(...)
    valor_debito: Decimal = Field(...)
    valor_credito: Decimal = Field(...)
    historico: str = Field(...)
    justificativa: str = Field(...)

    # Conceito: mode="before" intercepta float/int/str vindos do JSON do LLM
    # antes da validação padrão do Pydantic, normalizando-os via quantize_money().
    @field_validator("valor_debito", "valor_credito", mode="before")
    @classmethod
    def _parse_money(cls, value: Any) -> Decimal:
        return quantize_money(value)


class AccountingEntry(BaseModel):
    """Lançamento contábil validado deterministicamente e aprovado para persistência.

    Invariante: só deve ser instanciado após ``validate_double_entry()`` aprovar
    a ``AccountingEntryProposal``, recebendo instâncias reais de ``Account`` e
    carregando o selo imutável ``validado_deterministicamente = True`` (FR-007).
    """

    id: str = Field(default_factory=lambda: str(uuid4()))
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    operacao_original: str = Field(..., min_length=1)
    conta_debito: Account
    conta_credito: Account
    valor: Decimal = Field(..., gt=Decimal("0"))
    historico: str = Field(..., min_length=1)
    justificativa: str = Field(..., min_length=1)
    # Invariante: Literal[True] impede no nível de tipo a persistência de
    # qualquer lançamento que não tenha passado pela validação determinística.
    validado_deterministicamente: Literal[True] = True

    @field_validator("valor", mode="before")
    @classmethod
    def _parse_valor(cls, value: Any) -> Decimal:
        return quantize_money(value)


class ValidationResult(BaseModel):
    """Veredito determinístico da validação contábil de partidas dobradas."""

    valido: bool
    erros: list[str] = Field(default_factory=list)


class ToolCallRecord(BaseModel):
    """Registro cronológico de uma chamada de ferramenta no agent loop."""

    iteracao: int = Field(..., ge=1)
    timestamp: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    ferramenta: str = Field(..., min_length=1)
    argumentos: dict[str, Any] = Field(default_factory=dict)
    status: ToolCallStatus
    resultado: str


class ExecutionTrace(BaseModel):
    """Registro consolidado de uma execução completa do workflow agentic."""

    run_id: str = Field(default_factory=lambda: str(uuid4()))
    started_at: datetime = Field(default_factory=lambda: datetime.now(timezone.utc))
    finished_at: datetime | None = Field(default=None)
    operacao_entrada: str
    modelo: str
    plano: ExecutionPlan | None = Field(default=None)
    iteracoes_executadas: int = Field(default=0, ge=0)
    max_iteracoes: int = Field(..., ge=1)
    chamadas_ferramentas: list[ToolCallRecord] = Field(default_factory=list)
    status_final: ExecutionStatus
    lancamento: AccountingEntry | None = Field(default=None)
    mensagem_final: str
    arquivo_evidencia: str | None = Field(default=None)
