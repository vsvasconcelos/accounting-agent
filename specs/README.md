# Especificações e Planos (Spec-Driven Development)

> **Sobre este diretório:** Centraliza os artefatos do **GitHub Spec Kit** organizados por ciclo/feature. Cada pasta `NNN-<nome>/` mantém a estrutura nativa do Spec Kit conectada à [Constituição](../.specify/memory/constitution.md), aos [ADRs](../docs/adr/README.md) e às branches/tags no Git.

## Índice de Ciclos / Features

| Feature / Ciclo | Tag Alvo | Tag de Marco | Status | Artefatos |
| :--- | :---: | :---: | :---: | :--- |
| `001-cycle1-planning-execution` (Ciclo 1 — AccountingAgent 0.4) | `v0.4` | `v0.4-tasks` | Auditado — pronto para implementação | [spec.md](001-cycle1-planning-execution/spec.md) · [plan.md](001-cycle1-planning-execution/plan.md) · [research.md](001-cycle1-planning-execution/research.md) · [data-model.md](001-cycle1-planning-execution/data-model.md) · [contracts](001-cycle1-planning-execution/contracts/tools-and-cli.md) · [quickstart.md](001-cycle1-planning-execution/quickstart.md) · [tasks.md](001-cycle1-planning-execution/tasks.md) |

## Papel de Cada Artefato

| Artefato | Comando Spec Kit | Responsabilidade |
| :--- | :---: | :--- |
| `spec.md` | `/speckit-specify` · `/speckit-clarify` | Define **o quê** construir e **por quê** (histórias de usuário, requisitos funcionais, casos de borda e critérios de sucesso agnósticos de tecnologia). |
| `plan.md` | `/speckit-plan` | Define **como** construir no ciclo atual (stack, módulos em `src/accounting_agent/`, *agent loop*, gates da constituição e links para ADRs). |
| `research.md` | `/speckit-plan` | Consolida investigações técnicas e alternativas avaliadas antes da implementação. |
| `data-model.md` | `/speckit-plan` | Define entidades de domínio, regras de validação determinística e transições de estado. |
| `contracts/` | `/speckit-plan` | Documenta contratos externos (ferramentas via *function calling*, `.env`, CLI e formato de evidências). |
| `quickstart.md` | `/speckit-plan` | Roteiro prático para configurar ambiente, executar o agente real e validar com `pytest`. |
| `tasks.md` | `/speckit-tasks` | Lista ordenada de tarefas executáveis e verificáveis para implementação (`/speckit-implement`). |

## Separação de Responsabilidades e Git

- **Como atual (`specs/NNN-.../plan.md`):** descreve a arquitetura vigente do ciclo.
- **Por que decidimos ([`docs/adr/`](../docs/adr/README.md)):** preserva o histórico imutável de decisões arquiteturais aceitas, rejeitadas e substituídas (`ADR-0001`, `ADR-0002`, `ADR-0003`, ...).
- **Rastreabilidade no Git:** cada ciclo evolui em sua própria branch (`001-cycle1-planning-execution`), com commits frequentes por fase e tags semânticas por marco (ex.: `v0.4-plan` ao fechar o planejamento e `v0.4` ao concluir a entrega do Ciclo 1 na `main`).
