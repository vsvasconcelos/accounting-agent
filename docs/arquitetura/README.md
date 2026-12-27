# Arquitetura e Mapa do Código (`v0.4`)

> **Sobre este documento:** Consolida o mapa atual do código-fonte e dos diagramas visuais do ciclo vigente (`v0.4` — Ciclo 1: *Planning* e Execução), separando o **como está organizado hoje** do **por que decidimos** ([`docs/adr/README.md`](../adr/README.md)) e do **o que especificamos** ([`specs/README.md`](../../specs/README.md)).

---

## 1. Diagramas Visuais Interativos (Archify)

Os diagramas abaixo são rastreados diretamente no código-fonte de `src/accounting_agent/` (gerados sob demanda com Archify fora das dependências de runtime do `pyproject.toml`):

| Diagrama | HTML Interativo (GitHub Pages) | HTML Local | SVG Estático | Escopo |
| :--- | :---: | :---: | :---: | :--- |
| **Arquitetura em Camadas (`v0.4`)** | [Abrir no GitHub Pages](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-arquitetura.html) | [`v0.4-arquitetura.html`](v0.4-arquitetura.html) | [`v0.4-arquitetura.svg`](../../assets/v0.4-arquitetura.svg) | Fronteira entre CLI, configuração, *agent loop*, LLM (OpenRouter), *tools*, *skills*, dados JSON e evidências. |
| **Fluxo do Agent Loop (`v0.4`)** | [Abrir no GitHub Pages](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-agent-loop.html) | [`v0.4-agent-loop.html`](v0.4-agent-loop.html) | [`v0.4-agent-loop.svg`](../../assets/v0.4-agent-loop.svg) | Planejamento pré-execução, *function calling*, validação determinística, políticas de retry (`2x`/`1x`) e limite de iterações. |
| **Estrutura de Pacotes e Módulos (`v0.4`)** | [Abrir no GitHub Pages](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-estrutura.html) | [`v0.4-estrutura.html`](v0.4-estrutura.html) | [`v0.4-estrutura.svg`](../../assets/v0.4-estrutura.svg) | Árvore completa dos pacotes e 13 módulos de `src/accounting_agent/` com referências diretas ao código. |

### Árvore de Pacotes e Módulos (`v0.4`)

[![Estrutura de Pacotes e Módulos — AccountingAgent v0.4](../../assets/v0.4-estrutura.svg)](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-estrutura.html)

*Clique na imagem para explorar a versão interativa ([HTML standalone](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-estrutura.html)) com referências verificadas aos 4 subpacotes e 13 módulos de `src/accounting_agent/`.*

---

## 2. Fluxo Ponta a Ponta (ASCII)

```text
Usuário (CLI: `accounting-agent "..."` ou `python -m accounting_agent "..."`)
  │
  ▼
[Entrada & Configuração]
  __main__.py ──► cli.py (parseia argumentos e trata códigos de saída 0/1)
                    │
                    ├──► config.py (`Settings` / `.env` + variáveis de ambiente)
                    │      • `OPENROUTER_API_KEY` (SecretStr), `OPENROUTER_MODEL`
                    │      • `AGENT_MAX_ITERATIONS` (padrão: 8)
                    ▼
[Orquestração & Planejamento]
  agents/loop.py (`run_accounting_agent`)
    │
    ├──► llm/openrouter.py (`create_openrouter_llm` → `ChatOpenAI` OpenRouter)
    ├──► agents/prompts.py (`PLANNER_*` e `AGENT_*` — sem plano de contas no prompt)
    ├──► agents/planner.py (`generate_execution_plan` → `ExecutionPlan` estruturado)
    │      └─► registra plano explícito antes de qualquer chamada de ferramenta
    │
    ▼
[Agent Loop Controlado — máximo de 8 iterações]
  ┌─────────────────────────────────────────────────────────────────────────┐
  │ LLM (`llm.bind_tools`) decide próxima ação via function calling         │
  │   │                                                                     │
  │   ├──► tools/accounting_tools.py (`consultar_plano_de_contas`)          │
  │   │      └─► skills/chart_of_accounts.py ──► data/plano_de_contas.json  │
  │   │            (fonte única com 7 contas; normaliza acentos e curingas) │
  │   │                                                                     │
  │   └──► tools/accounting_tools.py (`registrar_lancamento_contabil`)      │
  │          ├─► skills/double_entry.py (`validate_double_entry`, Decimal)  │
  │          │     • débito == crédito, valores > 0, contas válidas e ≠     │
  │          └─► skills/ledger.py (`LedgerRepository`)                      │
  │                └─► persiste lançamento aprovado em `output/lancamentos.json`
  │                                                                         │
  │ Guardrails de Resiliência:                                              │
  │   • erro_validacao  → devolve erros ao LLM (até 2x correções)           │
  │   • erro_tecnico    → 1x retentativa controlada; se persistir, encerra  │
  │   • sem tool_calls  → encerra limpo (`entrada_invalida`, sem inventar)  │
  │   • iteração > 8    → encerra deterministicamente (`limite_iteracoes`)  │
  └─────────────────────────────────────────────────────────────────────────┘
    │
    ▼
[Observabilidade & Auditoria]
  agents/evidence.py (`ExecutionRecorder`)
    • `sanitize()` mascara segredos (`OPENROUTER_API_KEY` / `sk-or-...` → `[REDACTED]`)
    ├──► `stdout` (resumo cronológico no terminal)
    └──► `output/evidencias/evidencia_<timestamp>_<slug>.md`
```

---

## 3. Mapa Completo dos 13 Módulos de `src/accounting_agent/`

| Camada | Arquivo | Símbolo(s) Principal(is) | Papel no Sistema |
| :--- | :--- | :--- | :--- |
| **Entrada (CLI)** | [`__main__.py`](../../src/accounting_agent/__main__.py) | `main` | Ponto de entrada para execução como módulo (`python -m accounting_agent`). |
| **Entrada (CLI)** | [`cli.py`](../../src/accounting_agent/cli.py) | `build_parser`, `main` | Interface de linha de comando (`accounting-agent`), carregamento de configurações e mapeamento de `status_final` para códigos de saída (`0`/`1`). |
| **Configuração** | [`config.py`](../../src/accounting_agent/config.py) | `Settings`, `load_settings`, `require_openrouter_api_key` | Centraliza variáveis de ambiente/`.env` com `pydantic-settings` e protege `OPENROUTER_API_KEY` via `SecretStr`. |
| **LLM** | [`llm/openrouter.py`](../../src/accounting_agent/llm/openrouter.py) | `create_openrouter_llm` | *Factory* que instancia `ChatOpenAI` (LangChain) apontando para o endpoint OpenAI-compatível do OpenRouter ([ADR-0002](../adr/0002-adocao-openrouter-via-langchain-openai.md)). |
| **Agente** | [`agents/prompts.py`](../../src/accounting_agent/agents/prompts.py) | `PLANNER_SYSTEM_PROMPT`, `AGENT_SYSTEM_PROMPT`, `build_agent_user_prompt` | Separa prompts de planejamento e execução mantendo o invariante de nunca embutir o plano de contas no prompt. |
| **Agente** | [`agents/planner.py`](../../src/accounting_agent/agents/planner.py) | `generate_execution_plan` | Gera o plano ordenado de etapas antes da ação usando `llm.with_structured_output(ExecutionPlan)`. |
| **Agente** | [`agents/loop.py`](../../src/accounting_agent/agents/loop.py) | `run_accounting_agent` | Executa o *agent loop* controlado com critério de encerramento, limite de iterações (`8`) e retries diferenciados (`2x` validação / `1x` técnico). |
| **Observabilidade** | [`agents/evidence.py`](../../src/accounting_agent/agents/evidence.py) | `ExecutionRecorder` | Registra plano, *tool calls* e resultado em ordem cronológica no terminal e em Markdown, sanitizando segredos como `[REDACTED]`. |
| **Tools** | [`tools/accounting_tools.py`](../../src/accounting_agent/tools/accounting_tools.py) | `build_accounting_tools` | Expõe `consultar_plano_de_contas` e `registrar_lancamento_contabil` como `StructuredTool` (LangChain) com retornos JSON estruturados. |
| **Domínio (Skills)** | [`skills/models.py`](../../src/accounting_agent/skills/models.py) | `Account`, `ExecutionPlan`, `AccountingEntryProposal`, `AccountingEntry`, `ExecutionTrace` | Modelos Pydantic v2 do domínio com aritmética monetária em `Decimal` (`ROUND_HALF_UP`) e selo `validado_deterministicamente: Literal[True]`. |
| **Domínio (Skills)** | [`skills/chart_of_accounts.py`](../../src/accounting_agent/skills/chart_of_accounts.py) | `ChartOfAccountsRepository` | Leitura e filtro do plano de contas JSON fora do prompt (normalização de acentos e curingas como `"none"`, `"null"`, `"*"`, `"all"`, `"todas"`). |
| **Domínio (Skills)** | [`skills/double_entry.py`](../../src/accounting_agent/skills/double_entry.py) | `validate_double_entry` | Validador determinístico puro de partidas dobradas (débito == crédito, valores > 0, contas existentes e distintas, textos preenchidos). |
| **Domínio (Skills)** | [`skills/ledger.py`](../../src/accounting_agent/skills/ledger.py) | `LedgerRepository` | Persistência dos lançamentos validados em `output/lancamentos.json` (com modo `in_memory=True` para isolamento em testes). |

---

## 4. Dados e Suíte de Testes (`data/` e `tests/`)

### Fonte Única de Dados (`data/`)

- [`data/plano_de_contas.json`](../../data/plano_de_contas.json): plano de contas simplificado do Ciclo 1 com **7 contas** (`1.1.1` Caixa, `1.1.2` Bancos conta movimento, `1.1.3` Clientes, `2.1.1` Fornecedores, `3.1.1` Receita de vendas/serviços, `4.1.1` Despesa com material de escritório e `4.1.2` Despesa com aluguel), compartilhado entre consulta via *function calling* e validação determinística ([ADR-0003](../adr/0003-persistencia-json-plano-de-contas-e-lancamentos.md)).

### Suíte Automatizada (`tests/` — `32` testes no total)

#### Testes Unitários Offline (`tests/unit/` — `22` testes)

| Arquivo | Testes | Cobertura Principal |
| :--- | :---: | :--- |
| [`tests/unit/test_accounting_tools.py`](../../tests/unit/test_accounting_tools.py) | 3 | Contratos JSON de `consultar_plano_de_contas` e `registrar_lancamento_contabil`, filtros e tratamento de `erro_tecnico` / `erro_validacao`. |
| [`tests/unit/test_chart_of_accounts.py`](../../tests/unit/test_chart_of_accounts.py) | 4 | Carga das 7 contas oficiais, filtro por nome/grupo/acentos/curingas, arquivo ausente/corrompido e código duplicado. |
| [`tests/unit/test_config.py`](../../tests/unit/test_config.py) | 3 | Valores padrão de `Settings`, bloqueio de `OPENROUTER_API_KEY` ausente/placeholder e parametrização de `create_openrouter_llm`. |
| [`tests/unit/test_double_entry.py`](../../tests/unit/test_double_entry.py) | 6 | Partidas dobradas válidas (Operações A, B e C), rejeição de débito ≠ crédito, valores `<= 0`, contas inexistentes/iguais e textos vazios. |
| [`tests/unit/test_evidence.py`](../../tests/unit/test_evidence.py) | 3 | Ordem cronológica no terminal e Markdown, mascaramento de segredos (`[REDACTED]`) e renderização de falhas sem lançamento. |
| [`tests/unit/test_ledger.py`](../../tests/unit/test_ledger.py) | 3 | Isolamento `in_memory=True`, persistência incremental em JSON e tratamento de arquivo corrompido. |

#### Testes de Integração (`tests/integration/` — `7` offline + `3` reais `@pytest.mark.live`)

| Arquivo | Testes | Modo | Cobertura Principal |
| :--- | :---: | :---: | :--- |
| [`tests/integration/test_agent_loop_resilience.py`](../../tests/integration/test_agent_loop_resilience.py) | 7 | Offline (determinístico) | Recuperação e limite de `2x` correções em `erro_validacao`, `1x` retentativa em `erro_tecnico`, teto de `max_iterations`, entrada vazia e ausência de plano de contas nos prompts. |
| [`tests/integration/test_live_operations.py`](../../tests/integration/test_live_operations.py) | 3 | Real (`-m live`) | Execução ponta a ponta no OpenRouter para **Operação A** (obrigatória) e **Operações B e C** (generalização). |

---

## Relação com os Demais Documentos

- **Guia didático do código (*Code Walkthrough*):** [`docs/arquitetura/guia-do-codigo.md`](guia-do-codigo.md) (leitura passo a passo em 4 blocos com glossário e perguntas de revisão).
- **O que especificamos:** [`specs/README.md`](../../specs/README.md) (`spec.md`, `plan.md`, `data-model.md`, `contracts/`, `tasks.md`).
- **Por que decidimos:** [`docs/adr/README.md`](../adr/README.md) (`ADR-0001`, `ADR-0002`, `ADR-0003`).
- **Relatório do Ciclo 1:** [`docs/desafio_1/relatorio_final.md`](../desafio_1/relatorio_final.md).
