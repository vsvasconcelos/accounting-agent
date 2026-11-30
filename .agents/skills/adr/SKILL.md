---
name: "adr"
description: "Manage Architecture Decision Records (ADRs) in docs/adr/ using MADR format: load governing decision context, validate Spec Kit plans/specs against accepted ADRs, and create or supersede ADRs."
compatibility: "Works with docs/adr/ (MADR) and GitHub Spec Kit workflows"
metadata:
  author: "accounting-agent"
  version: "1.0.0"
---

# ADR — Architecture Decision Records Workflow

Use this skill whenever the user asks to consult, validate, create, update, or supersede Architectural Decision Records (ADRs), or during Spec Kit planning (`speckit-plan`) to ensure architectural compliance.

All ADRs live in `docs/adr/` following the MADR template at `docs/adr/0000-template.md`, with an index at `docs/adr/README.md`.

## Supported Modes

Determine which mode matches the user's request (or ask briefly if ambiguous):

### 1. Context (`context` / consultar ADRs)
Use **before planning** (`speckit-plan`) or making an architectural choice.
1. List all `docs/adr/[0-9][0-9][0-9][0-9]-*.md` files (excluding `0000-template.md`).
2. Read the YAML frontmatter (`status`, `date`, `supersedes`, `superseded-by`) and the **Decisão Escolhida** section of each relevant ADR.
3. Present a concise summary grouped by:
   - **Decisões Vigentes (`Aceito`)**: constraints and rules that MUST be respected.
   - **Decisões Rejeitadas / Substituídas (`Rejeitado`, `Substituído`)**: options already ruled out so they are not re-proposed accidentally.
   - **Propostas em Aberto (`Proposto`)**: pending decisions that may affect the current work.

### 2. Check (`check` / validar plano ou spec contra ADRs)
Use **after generating a plan** (`specs/<feature>/plan.md`) or reviewing a technical design.
1. Read all ADRs in `docs/adr/` (especially `Aceito` and `Rejeitado`).
2. Read the target artifact (`plan.md`, `spec.md`, or proposed change).
3. Produce a compliance report with three sections:
   - **Conformes:** ADRs respected by the plan/change.
   - **Conflitos / Violações:** Any point contradicting an `Aceito` ADR or re-introducing a `Rejeitado` option, with concrete remediation options (adjust the plan OR create a new ADR that supersedes the old one).
   - **Novos ADRs Sugeridos:** Significant architectural choices introduced by the plan that are not yet recorded in `docs/adr/`.

### 3. Draft / New (`new` / `draft` / criar ADR)
Use to record a new architectural decision (from scratch or derived from a `plan.md`).
1. Inspect `docs/adr/` to determine the next sequential 4-digit ID (`NNNN`, e.g., `0002`).
2. Build a lowercase kebab-case slug in Portuguese (e.g., `0002-escolha-framework-orquestracao.md`).
3. Read `docs/adr/0000-template.md` and generate `docs/adr/NNNN-<slug>.md` with:
   - Accurate `date` (today's date `YYYY-MM-DD`).
   - `status: "Proposto"` (unless the user explicitly confirms it is already `"Aceito"`).
   - Filled **Contexto e Problema**, **Condutores da Decisão**, **Opções Consideradas**, **Decisão Escolhida**, **Consequências** e **Validação e Referências**.
4. If this ADR supersedes an existing one (`ADR-XXXX`):
   - Set `supersedes: "ADR-XXXX"` in the new ADR.
   - Update the old ADR's frontmatter to `status: "Substituído"` and `superseded-by: "ADR-NNNN"`.
5. Update the index table in `docs/adr/README.md` with the new ADR (and updated status of any superseded ADR).

## Rules

- **Never delete or rewrite history:** superseded or rejected ADRs stay in `docs/adr/` with their updated `status`.
- **Keep ADRs concise and factual:** focus on *why* a decision was made and its trade-offs, not implementation line-by-line details.
- **Language:** write ADRs in Portuguese (matching the project documentation), keeping standard technical terms (LLM, RAG, HITL, MCP, MADR, etc.) as needed.
