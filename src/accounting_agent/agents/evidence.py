"""Gravador estruturado de logs no terminal e evidências Markdown sanitizadas.

Responsabilidade: registrar cronologicamente entrada, plano, chamadas de
ferramentas e resultado final em stdout e em arquivo Markdown, mascarando segredos.
Fronteira: não decide fluxo do loop nem chama LLM ou ferramentas contábeis.
Referências: Princípio II, FR-010, FR-011, SC-003.
"""

from __future__ import annotations

import json
import re
import sys
import unicodedata
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, TextIO

from accounting_agent.skills.models import (
    AccountingEntry,
    ExecutionPlan,
    ExecutionTrace,
    ToolCallRecord,
)

_SECRET_PATTERN = re.compile(r"sk-or-[A-Za-z0-9_-]{8,}")


def _slugify(text: str, max_len: int = 40) -> str:
    normalized = unicodedata.normalize("NFKD", text.lower())
    ascii_only = "".join(ch for ch in normalized if not unicodedata.combining(ch))
    slug = re.sub(r"[^a-z0-9]+", "-", ascii_only).strip("-")
    return (slug[:max_len].strip("-")) or "execucao"


def format_plan_lines(plan: ExecutionPlan) -> str:
    """Formata o ``ExecutionPlan`` como lista ordenada legível para log e prompt.

    Args:
        plan: Plano explícito gerado antes da execução do agent loop.

    Returns:
        Texto multilinha com etapas ordenadas e critério de encerramento.
    """
    ordered = sorted(plan.etapas, key=lambda s: s.ordem)
    lines: list[str] = []
    for step in ordered:
        tool_hint = (
            f" [ferramenta: `{step.ferramenta_prevista}`]"
            if step.ferramenta_prevista
            else ""
        )
        lines.append(f"{step.ordem}. {step.acao}{tool_hint}")
    lines.append(f"Critério de encerramento: {plan.criterio_encerramento}")
    return "\n".join(lines)


class ExecutionRecorder:
    """Registra cronologicamente plano, tool calls e resultado (terminal + Markdown)."""

    def __init__(
        self,
        *,
        evidence_dir: Path | str | None = Path("output/evidencias"),
        secrets: list[str] | None = None,
        stream: TextIO | None = None,
        write_file: bool = True,
    ) -> None:
        """Configura destino de saída, lista de segredos a mascarar e stream.

        Args:
            evidence_dir: Diretório para salvar arquivos Markdown de evidência.
            secrets: Segredos explícitos (ex.: ``OPENROUTER_API_KEY``) a mascarar.
            stream: Fluxo de saída de texto (padrão ``sys.stdout``).
            write_file: Quando ``True``, grava o arquivo Markdown ao finalizar.
        """
        self.evidence_dir = Path(evidence_dir) if evidence_dir is not None else None
        self._secrets = [s for s in (secrets or []) if s and len(s.strip()) >= 4]
        self._stream = stream if stream is not None else sys.stdout
        self.write_file = write_file and self.evidence_dir is not None
        self._events: list[str] = []

    def sanitize(self, text: str) -> str:
        """Mascara credenciais conhecidas e tokens OpenRouter com ``[REDACTED]``.

        Args:
            text: Texto bruto potencialmente contendo credenciais.

        Returns:
            Texto sanitizado seguro para exibição ou persistência (``FR-011``).
        """
        sanitized = text
        for secret in self._secrets:
            sanitized = sanitized.replace(secret, "[REDACTED]")
        sanitized = _SECRET_PATTERN.sub("[REDACTED]", sanitized)
        return sanitized

    def sanitize_obj(self, value: Any) -> Any:
        """Sanitiza recursivamente dicionários, listas e strings.

        Args:
            value: Estrutura Python arbitrária (ex.: argumentos de ferramenta).

        Returns:
            Cópia sanitizada preservando a estrutura original.
        """
        if isinstance(value, str):
            return self.sanitize(value)
        if isinstance(value, dict):
            return {k: self.sanitize_obj(v) for k, v in value.items()}
        if isinstance(value, list):
            return [self.sanitize_obj(v) for v in value]
        return value

    def _emit(self, line: str) -> None:
        # Invariante: toda saída enviada ao terminal passa obrigatoriamente por
        # sanitize() antes de tocar o stream (FR-011 / SC-003).
        safe = self.sanitize(line)
        self._events.append(safe)
        print(safe, file=self._stream)

    def log_start(self, run_id: str, modelo: str, max_iteracoes: int, operacao: str) -> None:
        self._emit("=== AccountingAgent 0.4 — Início da Execução ===")
        self._emit(f"Run ID: {run_id} | Modelo: {modelo} | Max iterações: {max_iteracoes}")
        self._emit(f"Operação recebida: {operacao}")

    def log_plan(self, plan: ExecutionPlan) -> None:
        self._emit("\n--- Plano Explícito Gerado (antes da execução) ---")
        self._emit(f"Resumo: {plan.operacao_resumo}")
        for line in format_plan_lines(plan).splitlines():
            self._emit(line)

    def log_tool_call(self, record: ToolCallRecord) -> None:
        args_json = json.dumps(self.sanitize_obj(record.argumentos), ensure_ascii=False)
        self._emit(
            f"\n[Iteração {record.iteracao}] Tool: {record.ferramenta} | Status: {record.status}"
        )
        self._emit(f"  Entrada: {args_json}")
        self._emit(f"  Retorno: {self.sanitize(record.resultado)}")

    def log_note(self, message: str) -> None:
        self._emit(f"[Info] {message}")

    def log_finish(self, trace: ExecutionTrace) -> None:
        self._emit("\n--- Resultado Final ---")
        self._emit(
            f"Status: {trace.status_final} | "
            f"Iterações: {trace.iteracoes_executadas}/{trace.max_iteracoes}"
        )
        if trace.lancamento is not None:
            entry = trace.lancamento
            debito = entry.conta_debito
            credito = entry.conta_credito
            valor_fmt = (
                f"R$ {entry.valor:,.2f}"
                .replace(",", "X")
                .replace(".", ",")
                .replace("X", ".")
            )
            self._emit(f"Débito:  {debito.codigo} - {debito.nome} ({debito.grupo})")
            self._emit(f"Crédito: {credito.codigo} - {credito.nome} ({credito.grupo})")
            self._emit(f"Valor:   {valor_fmt}")
            self._emit(f"Histórico: {entry.historico}")
            self._emit(f"Justificativa: {entry.justificativa}")
            self._emit("Validação determinística: APROVADA")
        else:
            self._emit(f"Mensagem: {trace.mensagem_final}")

    def render_markdown(self, trace: ExecutionTrace) -> str:
        """Renderiza o relatório completo de evidência em Markdown legível."""
        duration = ""
        if trace.finished_at is not None:
            elapsed = (trace.finished_at - trace.started_at).total_seconds()
            duration = f"{elapsed:.2f}s"

        lines: list[str] = [
            f"# Evidência de Execução — AccountingAgent 0.4 (`{trace.run_id}`)",
            "",
            "## 1. Metadados da Execução",
            "",
            f"- **Run ID:** `{trace.run_id}`",
            f"- **Início:** `{trace.started_at.isoformat()}`",
            f"- **Término:** `{trace.finished_at.isoformat() if trace.finished_at else 'N/A'}`",
            f"- **Duração:** `{duration or 'N/A'}`",
            f"- **Modelo:** `{trace.modelo}`",
            f"- **Iterações:** `{trace.iteracoes_executadas} / {trace.max_iteracoes}`",
            f"- **Status Final:** `{trace.status_final}`",
            "",
            "## 2. Operação Recebida",
            "",
            f"> {trace.operacao_entrada}",
            "",
            "## 3. Plano Explícito Gerado (antes da execução)",
            "",
        ]

        if trace.plano is not None:
            lines.append(f"**Resumo:** {trace.plano.operacao_resumo}")
            lines.append("")
            for step in sorted(trace.plano.etapas, key=lambda s: s.ordem):
                tool_hint = (
                    f" *(ferramenta: `{step.ferramenta_prevista}`)*"
                    if step.ferramenta_prevista
                    else ""
                )
                lines.append(f"{step.ordem}. {step.acao}{tool_hint}")
            lines.append("")
            lines.append(f"**Critério de encerramento:** {trace.plano.criterio_encerramento}")
        else:
            lines.append("_Plano não gerado (execução encerrada antes do planejamento)._")

        lines.extend(["", "## 4. Execução do Agent Loop (Chamadas de Ferramentas)", ""])

        if trace.chamadas_ferramentas:
            for idx, call in enumerate(trace.chamadas_ferramentas, 1):
                args_pretty = json.dumps(
                    self.sanitize_obj(call.argumentos), ensure_ascii=False, indent=2
                )
                header = (
                    f"### Chamada {idx} — Iteração {call.iteracao}: "
                    f"`{call.ferramenta}` (`{call.status}`)"
                )
                lines.extend(
                    [
                        header,
                        "",
                        "**Entrada:**",
                        "```json",
                        args_pretty,
                        "```",
                        "",
                        "**Retorno:**",
                        "```json",
                        self.sanitize(call.resultado),
                        "```",
                        "",
                    ]
                )
        else:
            lines.append("_Nenhuma chamada de ferramenta executada._")
            lines.append("")

        lines.extend(["## 5. Validação Determinística e Resultado Final", ""])

        if trace.lancamento is not None:
            entry: AccountingEntry = trace.lancamento
            debito = entry.conta_debito
            credito = entry.conta_credito
            valor_br = (
                f"R$ {entry.valor:,.2f}"
                .replace(",", "X")
                .replace(".", ",")
                .replace("X", ".")
            )
            lines.extend(
                [
                    "| Campo | Valor |",
                    "| :--- | :--- |",
                    f"| **ID do Lançamento** | `{entry.id}` |",
                    f"| **Débito** | `{debito.codigo}` — {debito.nome} ({debito.grupo}) |",
                    f"| **Crédito** | `{credito.codigo}` — {credito.nome} ({credito.grupo}) |",
                    f"| **Valor** | {valor_br} (`{entry.valor:.2f}`) |",
                    f"| **Histórico** | {entry.historico} |",
                    f"| **Justificativa** | {entry.justificativa} |",
                    "| **Validação Determinística** | "
                    "Aprovada (`débitos == créditos` e contas válidas no plano) |",
                    "",
                ]
            )
        else:
            lines.append(f"**Motivo de encerramento:** {trace.mensagem_final}")
            lines.append("")

        # Invariante: o documento Markdown completo também passa por sanitize()
        # como barreira final antes de retornar ou ser gravado em disco (FR-011).
        return self.sanitize("\n".join(lines))

    def save_evidence(self, trace: ExecutionTrace) -> Path | None:
        """Grava o arquivo Markdown de evidência sanitizado em disco.

        Efeitos colaterais: cria ``self.evidence_dir`` se necessário e escreve
        arquivo ``.md`` em disco; emite o caminho salvo no stream configurado.

        Args:
            trace: Registro consolidado ``ExecutionTrace`` da execução.

        Returns:
            ``Path`` do arquivo gravado, ou ``None`` quando ``write_file=False``.
        """
        if not self.write_file or self.evidence_dir is None:
            return None

        self.evidence_dir.mkdir(parents=True, exist_ok=True)
        ts = (trace.started_at or datetime.now(timezone.utc)).strftime("%Y%m%d-%H%M%S")
        slug = _slugify(trace.operacao_entrada)
        file_path = self.evidence_dir / f"evidencia_{ts}_{slug}.md"
        file_path.write_text(self.render_markdown(trace), encoding="utf-8")
        self._emit(f"Evidência salva em: {file_path}")
        return file_path
