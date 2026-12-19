# Implementation Plan: Workflow Agentic de Planejamento e Execução (Ciclo 1 — AccountingAgent 0.4)

> **Sobre este documento:** O *Plan* (`plan.md`) traduz os requisitos da [`spec.md`](./spec.md) em arquitetura técnica executável — definindo stack, integração com OpenRouter, estrutura em `src/accounting_agent/`, *agent loop* e validação determinística — em conformidade com a [`constitution.md`](../../.specify/memory/constitution.md) e os ADRs em [`docs/adr/`](../../docs/adr/README.md).

**Branch**: `001-cycle1-planning-execution` | **Date**: 2026-12-19 | **Spec**: [spec.md](./spec.md)

**Note**: This plan was generated via `/speckit-plan` following `.specify/memory/constitution.md` (`v1.1.0`) and ADR governance in `docs/adr/`.

## Summary

Implementar o primeiro workflow agentic completo do **AccountingAgent 0.4** (Ciclo 1, tag `v0.4`), recebendo operações contábeis em texto livre (Operação A obrigatória e Operações B/C de generalização), gerando e logando explicitamente um plano ordenado de etapas antes de agir, executando um *agent loop* enxuto em Python sobre LangChain + OpenRouter (`ChatOpenAI` com `base_url` do OpenRouter) com *function calling* real (`consultar_plano_de_contas` e `registrar_lancamento_contabil`), validando partidas dobradas de forma 100% determinística contra o plano de contas em `data/plano_de_contas.json`, aplicando política explícita de resiliência (até 2 correções em erro de validação, 1 retentativa em falha técnica, teto padrão de 8 iterações) e gravando evidências auditáveis no terminal e em arquivos Markdown em `output/evidencias/`.

## Technical Context

**Language/Version**: Python 3.11+ (gerenciado via `pyproject.toml`, sem runtimes externos)

**Primary Dependencies**: `langchain-core`, `langchain-openai` (OpenRouter via API compatível com OpenAI), `pydantic` v2, `pydantic-settings` / `python-dotenv` (carregamento de `.env`), `pytest` (dev)

**Storage**: Arquivo JSON versionado para o plano de contas (`data/plano_de_contas.json`); arquivo JSON local para lançamentos aprovados (`output/lancamentos.json`, com modo em memória para testes); arquivos Markdown locais para evidências por execução (`output/evidencias/`)

**Testing**: `pytest` em `tests/unit/` (determinísticos offline), `tests/integration/` (resiliência do loop e contratos) e `tests/integration/test_live_operations.py` (`@pytest.mark.live` contra OpenRouter real para Operações A, B e C)

**Target Platform**: Linux / macOS / Windows via CLI Python (`accounting-agent` / `python -m accounting_agent`)

**Project Type**: Biblioteca Python + CLI (*single project* modular em `src/accounting_agent/`)

**Performance Goals**: Execução ponta a ponta de uma operação simples em `< 30s` em condições normais de rede (`SC-005`); suíte de testes offline em `< 5s`

**Constraints**:
- Execução real com LLM real (zero respostas fixas ou mockups em `src/accounting_agent/`);
- Plano de contas nunca embutido no prompt do LLM (acessado exclusivamente via ferramenta);
- Harness enxuto em Python puro sobre LangChain (sem `openworker-harness-sdk`, sem `langgraph`, sem Node.js);
- Limite padrão de 8 iterações (configurável), até 2 correções para erro de validação e 1 retentativa para falha técnica;
- Credenciais apenas em variáveis de ambiente (`.env` no `.gitignore`, documentado em `.env.example`, sanitizado nos logs).

**Scale/Scope**: Ciclo 1 (`AccountingAgent 0.4` / tag `v0.4`) — 7 contas simplificadas, operações contábeis simples em partidas dobradas (Operação A obrigatória + B e C de generalização), persistência local em arquivo.

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-check after Phase 1 design.*

| Princípio | Verificação Pré-Design | Verificação Pós-Design |
| :--- | :---: | :---: |
| **I. Arquitetura Neuro-Simbólica, Partidas Dobradas & Harness-First** | PASS — validação contábil (débitos == créditos, contas existentes, valor > 0, débito != crédito) planejada em funções determinísticas puras (`Decimal`). | PASS — isolada em `skills/double_entry.py` e compartilhada com `tools/accounting_tools.py` sobre a mesma fonte `data/plano_de_contas.json`. |
| **II. Human-in-the-Loop (HITL) & Auditabilidade (NON-NEGOTIABLE)** | PASS — saída estruturada com débito, crédito, valor, histórico, justificativa e logs auditáveis de plano, ferramentas e resultado (escore de confiança e aprovação interativa HITL previstos nas Etapas 4–5 do roadmap, conforme `spec.md`). | PASS — `ExecutionRecorder` gera saída estruturada no terminal + arquivo Markdown em `output/evidencias/` com sanitização de segredos e trilha completa de auditoria. |
| **III. Fluxo de Maturidade em 6 Etapas & Modularidade** | PASS — responsabilidades distribuídas em `src/accounting_agent/{llm,agents,tools,skills,config.py}`. | PASS — estrutura concreta abaixo respeita integralmente todos os pacotes definidos na constituição. |
| **IV. Qualidade, Testes, Execução Real & Engenharia de Repositório** | PASS — Python 3.11+, `pyproject.toml`, LangChain + OpenRouter real, `pytest`, `.env` no `.gitignore`, `.env.example`, `README.md`, licença MIT, tag `v0.4`. | PASS — nenhum mockup ou resposta fixa em `src/`; testes reais `@pytest.mark.live` complementam a suíte determinística `pytest`. |
| **V. Governança por ADRs (`docs/adr/`)** | PASS — [`docs/adr/`](../../docs/adr/README.md) consultado antes do planejamento ([ADR-0001](../../docs/adr/0001-uso-de-adrs-e-spec-driven-development.md) vigente e respeitado). | PASS — plano validado contra [ADR-0001](../../docs/adr/0001-uso-de-adrs-e-spec-driven-development.md); decisões e alternativas descartadas registradas em [ADR-0002](../../docs/adr/0002-adocao-openrouter-via-langchain-openai.md) e [ADR-0003](../../docs/adr/0003-persistencia-json-plano-de-contas-e-lancamentos.md). |
| **VI. Planejamento Explícito, Agent Loop Resiliente & Function Calling (NON-NEGOTIABLE)** | PASS — plano ordenado antes de agir registrado em log, loop controlado (`max_iterations=8`), política de falhas (`Q2`) e plano de contas fora do prompt. | PASS — `planner.py` + `loop.py` implementam explicitamente o ciclo, critério de parada, contadores de retry e *function calling* via `bind_tools()`. |

**Resultado dos Gates:** **APROVADO (0 violações)** tanto pré-design quanto pós-design.

## Project Structure

### Documentation (this feature)

```text
specs/001-cycle1-planning-execution/
├── plan.md                      # Este arquivo (/speckit-plan)
├── research.md                  # Fase 0: decisões técnicas e alternativas
├── data-model.md                # Fase 1: entidades Pydantic e transições de estado
├── quickstart.md                # Fase 1: guia de validação ponta a ponta
├── contracts/
│   └── tools-and-cli.md         # Fase 1: schemas de ferramentas, .env, CLI e evidência
├── checklists/
│   └── requirements.md          # Checklist de qualidade da spec (16/16)
└── tasks.md                     # Fase 2: gerado por /speckit-tasks
```

### Source Code (repository root)

```text
accounting-agent/
├── .env.example                 # Variáveis de ambiente documentadas (OPENROUTER_API_KEY, etc.)
├── .gitignore                   # Ignora .env, output/, .venv/, __pycache__/, .pytest_cache/
├── pyproject.toml               # Metadados v0.4.0, dependências Python 3.11+, entrypoint CLI e pytest
├── README.md                    # Atualizado com instruções completas de setup e execução do Ciclo 1
├── data/
│   └── plano_de_contas.json     # Plano de contas simplificado (7 contas do Ciclo 1, fora do prompt)
├── docs/
│   └── adr/
│       ├── README.md            # Índice atualizado com ADR-0001, ADR-0002 e ADR-0003
│       ├── 0001-uso-de-adrs-e-spec-driven-development.md
│       ├── 0002-adocao-openrouter-via-langchain-openai.md
│       └── 0003-persistencia-json-plano-de-contas-e-lancamentos.md
├── output/                      # Gerado em tempo de execução (ignorado pelo Git)
│   ├── lancamentos.json         # Lançamentos validados e registrados
│   └── evidencias/              # Evidências Markdown por execução para o relatório do Ciclo 1
├── src/
│   └── accounting_agent/
│       ├── __init__.py
│       ├── __main__.py          # Permite `python -m accounting_agent`
│       ├── cli.py               # Interface de linha de comando (argparse) e exit codes
│       ├── config.py            # Settings via variáveis de ambiente (.env) com validação
│       ├── llm/
│       │   ├── __init__.py
│       │   └── openrouter.py    # Factory ChatOpenAI apontando para base_url do OpenRouter
│       ├── skills/
│       │   ├── __init__.py
│       │   ├── models.py        # Entidades Pydantic (Account, ExecutionPlan, AccountingEntry, etc.)
│       │   ├── chart_of_accounts.py  # Repositório de leitura de data/plano_de_contas.json
│       │   ├── double_entry.py  # Validador determinístico puro de partidas dobradas (Decimal)
│       │   └── ledger.py        # Persistência de lançamentos (arquivo JSON + modo em memória)
│       ├── tools/
│       │   ├── __init__.py
│       │   └── accounting_tools.py  # Tools LangChain: consultar_plano_de_contas e registrar_lancamento_contabil
│       └── agents/
│           ├── __init__.py
│           ├── prompts.py       # Prompts enxutos de planejamento e execução (SEM plano de contas embutido)
│           ├── planner.py       # Geração estruturada do ExecutionPlan (lista ordenada)
│           ├── evidence.py      # Logger estruturado (terminal + Markdown) com sanitização de segredos
│           └── loop.py          # Agent loop controlado (critério de parada, max_iterations=8, retries)
└── tests/
    ├── unit/
    │   ├── test_config.py
    │   ├── test_chart_of_accounts.py
    │   ├── test_double_entry.py
    │   ├── test_ledger.py
    │   ├── test_accounting_tools.py
    │   └── test_evidence.py
    └── integration/
        ├── test_agent_loop_resilience.py  # Loop, retries (validação/técnico), limite de iterações
        └── test_live_operations.py        # @pytest.mark.live: Operação A (obrigatória) + B e C (OpenRouter real)
```

**Structure Decision**: Mantida a arquitetura *single project* modular definida na `constitution.md` (Princípio III) e no `README.md`, adicionando apenas `data/plano_de_contas.json` (fonte única de verdade fora do prompt) e `cli.py`/`__main__.py` como ponto de entrada fino, sem criar camadas ou runtimes desnecessários.

## Complexity Tracking

Nenhuma violação aos Princípios I–VI da `constitution.md` ou aos ADRs vigentes — tabela não aplicável.
