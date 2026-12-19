---
description: "Lista de tarefas executáveis e ordenadas por dependências para o AccountingAgent 0.4 (Ciclo 1)"
---

# Tasks: Workflow Agentic de Planejamento e Execução (Ciclo 1 — AccountingAgent 0.4)

> **Sobre este documento:** O *Tasks* (`tasks.md`) decompõe a [`spec.md`](./spec.md) e o [`plan.md`](./plan.md) em tarefas atômicas, ordenadas por dependências, testáveis e com caminhos exatos de arquivos — pronto para execução incremental via `/speckit-implement` em conformidade com a [`constitution.md`](../../.specify/memory/constitution.md) e os ADRs ([ADR-0001](../../docs/adr/0001-uso-de-adrs-e-spec-driven-development.md), [ADR-0002](../../docs/adr/0002-adocao-openrouter-via-langchain-openai.md), [ADR-0003](../../docs/adr/0003-persistencia-json-plano-de-contas-e-lancamentos.md)).

**Input**: Design documents from `/specs/001-cycle1-planning-execution/`

**Prerequisites**: `plan.md` (required), `spec.md` (required), `research.md`, `data-model.md`, `contracts/tools-and-cli.md`, `quickstart.md`

**Tests**: Incluídos explicitamente conforme `constitution.md` (Princípio IV), `plan.md` e solicitação do usuário (`pytest` em `tests/unit/` e `tests/integration/`, incluindo testes reais `@pytest.mark.live` contra OpenRouter — **nunca** mockups mascarando a execução final em `src/accounting_agent/`).

**Escopo negativo (fora deste ciclo):** não incluir `openworker-harness-sdk`, `langgraph`, banco de dados relacional ou API REST (conforme [ADR-0002](../../docs/adr/0002-adocao-openrouter-via-langchain-openai.md) e [ADR-0003](../../docs/adr/0003-persistencia-json-plano-de-contas-e-lancamentos.md)).

## Format: `[ID] [P?] [Story?] Description`

- **[P]**: Pode ser executada em paralelo (arquivos distintos, sem dependência de tarefa incompleta na mesma fase).
- **[Story]**: Rastreia a User Story correspondente da `spec.md` (`[US1]`, `[US2]`, `[US3]`, `[US4]`). Fases de Setup, Fundacional e Polimento/Entrega não levam label de story.
- **`[LIVE-LLM]`**: Destaca tarefas que exigem credencial real (`OPENROUTER_API_KEY`) e execução real contra o OpenRouter (sem mockups ou respostas fixas).

---

## Phase 1: Setup do Projeto (Infraestrutura Compartilhada)

**Purpose**: Inicializar o pacote Python 3.11+, arquivos de configuração de ambiente/segurança e estrutura base em `src/accounting_agent/` e `tests/`.

- [X] T001 Configurar `pyproject.toml` na raiz do repositório com metadados do `accounting-agent` (`version = "0.4.0"`, `requires-python = ">=3.11"`, licença MIT), dependências mínimas (`langchain-core`, `langchain-openai`, `pydantic`, `pydantic-settings`, `python-dotenv`), extra `dev` (`pytest`), entrypoint CLI `accounting-agent = "accounting_agent.cli:main"` e marcador `pytest` `live` (sem `openworker-harness-sdk` nem `langgraph`) — **Critério de conclusão:** `pip install -e ".[dev]"` instala sem erros em Python 3.11+.
- [X] T002 [P] Criar `.env.example` na raiz documentando todas as variáveis do contrato em `contracts/tools-and-cli.md` (`OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OPENROUTER_BASE_URL`, `OPENROUTER_TIMEOUT`, `OPENROUTER_TEMPERATURE`, `AGENT_MAX_ITERATIONS`, `CHART_OF_ACCOUNTS_PATH`, `LEDGER_OUTPUT_PATH`, `EVIDENCE_OUTPUT_DIR`) sem valores secretos reais — **Critério de conclusão:** arquivo contém todas as 9 variáveis com placeholders seguros.
- [X] T003 [P] Criar `.gitignore` na raiz ignorando `.env`, `.env.*` (exceto `.env.example`), `output/`, `.venv/`, `__pycache__/`, `*.pyc`, `.pytest_cache/`, `*.egg-info/` e `*:Zone.Identifier` — **Critério de conclusão:** `git check-ignore -v .env output/lancamentos.json` confirma ambos ignorados.
- [X] T004 [P] Verificar preservação da licença MIT em `LICENSE` na raiz e organizar diretórios de testes `tests/unit/__init__.py` e `tests/integration/__init__.py` mantendo `src/accounting_agent/{llm,agents,tools,skills}/__init__.py` — **Critério de conclusão:** `LICENSE` contém texto MIT válido e estrutura de pacotes está importável via `python -c "import accounting_agent"`.

**Checkpoint Phase 1**: Pacote Python 3.11+ instalável, segredos protegidos via `.gitignore`/`.env.example` e estrutura modular pronta.

---

## Phase 2: Fundacional — Dados, Ferramentas Determinísticas e Camada LLM/OpenRouter

**Purpose**: Construir os pré-requisitos bloqueantes compartilhados por todas as User Stories: configuração (`config.py`), modelos Pydantic (`models.py`), persistência JSON do plano de contas (`data/plano_de_contas.json`), validador determinístico de partidas dobradas, ferramentas LangChain via *function calling* e cliente OpenRouter.

**⚠️ CRITICAL**: Nenhuma User Story (Phases 3–6) pode iniciar antes da conclusão desta fase.

### 2A. Configuração, Modelos e Dados Determinísticos

- [X] T005 Criar `data/plano_de_contas.json` com exatamente as 7 contas simplificadas do Ciclo 1 (`1.1.1` Caixa [Ativo], `1.1.2` Bancos conta movimento [Ativo], `1.1.3` Clientes (duplicatas a receber) [Ativo], `2.1.1` Fornecedores [Passivo], `3.1.1` Receita de serviços [Receita], `4.1.1` Despesa com material de escritório [Despesa], `4.1.2` Despesa com aluguel [Despesa]) conforme `FR-003` e [ADR-0003](../../docs/adr/0003-persistencia-json-plano-de-contas-e-lancamentos.md) — **Critério de conclusão:** JSON válido com 7 contas únicas e zero duplicação no prompt.
- [X] T006 [P] Implementar `src/accounting_agent/config.py` carregando e validando variáveis de ambiente (`.env`) via `pydantic-settings` conforme `contracts/tools-and-cli.md` (`OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OPENROUTER_BASE_URL`, `OPENROUTER_TIMEOUT`, `OPENROUTER_TEMPERATURE`, `AGENT_MAX_ITERATIONS=8`, `CHART_OF_ACCOUNTS_PATH`, `LEDGER_OUTPUT_PATH`, `EVIDENCE_OUTPUT_DIR`), com erro claro quando `OPENROUTER_API_KEY` estiver ausente em execução real — **Critério de conclusão:** `Settings` valida defaults e falha explicitamente sem chave real ao solicitar execução live.
- [X] T007 [P] Implementar as entidades Pydantic v2 em `src/accounting_agent/skills/models.py` respeitando todas as restrições canônicas de `data-model.md`: `Account` (`Account.codigo`, `Account.nome`, `Account.grupo`), `PlanStep` (`PlanStep.ordem`, `PlanStep.acao`, `PlanStep.ferramenta_prevista`), `ExecutionPlan` (`ExecutionPlan.operacao_resumo`, `ExecutionPlan.etapas`, `ExecutionPlan.criterio_encerramento`), `AccountingEntryProposal` (`AccountingEntryProposal.conta_debito`, `AccountingEntryProposal.conta_credito`, `AccountingEntryProposal.valor_debito`, `AccountingEntryProposal.valor_credito`, `AccountingEntryProposal.historico`, `AccountingEntryProposal.justificativa`), `AccountingEntry` (`AccountingEntry.id`, `AccountingEntry.timestamp`, `AccountingEntry.operacao_original`, `AccountingEntry.conta_debito`, `AccountingEntry.conta_credito`, `AccountingEntry.valor`, `AccountingEntry.historico`, `AccountingEntry.justificativa`, `AccountingEntry.validado_deterministicamente`), `ValidationResult` (`ValidationResult.valido`, `ValidationResult.erros`), `ToolCallRecord` (`ToolCallRecord.iteracao`, `ToolCallRecord.timestamp`, `ToolCallRecord.ferramenta`, `ToolCallRecord.argumentos`, `ToolCallRecord.status`, `ToolCallRecord.resultado`) e `ExecutionTrace` (`ExecutionTrace.run_id`, `ExecutionTrace.started_at`, `ExecutionTrace.finished_at`, `ExecutionTrace.operacao_entrada`, `ExecutionTrace.modelo`, `ExecutionTrace.plano`, `ExecutionTrace.iteracoes_executadas`, `ExecutionTrace.max_iteracoes`, `ExecutionTrace.chamadas_ferramentas`, `ExecutionTrace.status_final`, `ExecutionTrace.lancamento`, `ExecutionTrace.mensagem_final`, `ExecutionTrace.arquivo_evidencia`) — **Critério de conclusão:** todas as classes instanciam e validam tipos/restrições com `Decimal` (2 casas).
- [X] T008 Implementar `ChartOfAccountsRepository` em `src/accounting_agent/skills/chart_of_accounts.py` (depende de T005, T007) para carregar `data/plano_de_contas.json`, validar unicidade de `Account.codigo` (ref. `data-model.md`), buscar conta por código e filtrar por código/nome/grupo — **Critério de conclusão:** consultas retornam instâncias `Account` e levantam erro claro se o JSON estiver ausente ou corrompido.
- [X] T009 Implementar o validador determinístico puro em `src/accounting_agent/skills/double_entry.py` (depende de T007, T008) verificando todas as regras de `FR-008` e `data-model.md` (`ValidationResult.valido`, `ValidationResult.erros`): `valor_debito > 0`, `valor_credito > 0`, `valor_debito == valor_credito` (em `Decimal`), existência de `conta_debito` e `conta_credito` no `ChartOfAccountsRepository`, `conta_debito != conta_credito` e não vazio em `historico`/`justificativa` — **Critério de conclusão:** função pura sem chamadas a LLM retornando `ValidationResult` determinístico.
- [X] T010 [P] Implementar `LedgerRepository` em `src/accounting_agent/skills/ledger.py` (depende de T007) suportando persistência de `AccountingEntry` em arquivo JSON local (`output/lancamentos.json`, criando diretório pai automaticamente) e modo em memória (`in_memory=True`) para testes isolados, conforme [ADR-0003](../../docs/adr/0003-persistencia-json-plano-de-contas-e-lancamentos.md) — **Critério de conclusão:** grava, lista e preserva lançamentos sem sobrescrever registros anteriores.
- [X] T011 Implementar as ferramentas LangChain em `src/accounting_agent/tools/accounting_tools.py` (depende de T008, T009, T010) expondo via `@tool`/schemas Pydantic: `consultar_plano_de_contas` e `registrar_lancamento_contabil`, seguindo exatamente os contratos JSON de entrada e saída (`sucesso`, `registrado`, `erro_validacao`, `erro_tecnico`) definidos em `contracts/tools-and-cli.md` — **Critério de conclusão:** ambas as ferramentas são invocáveis via LangChain *function calling* e retornam JSON válido em sucesso e erro.

### 2B. Camada LLM / OpenRouter e Testes Unitários da Base

- [X] T012 [P] Implementar a factory de LLM real em `src/accounting_agent/llm/openrouter.py` (depende de T006) usando `langchain_openai.ChatOpenAI` configurado com `base_url=settings.openrouter_base_url`, `api_key=settings.openrouter_api_key`, `model=settings.openrouter_model`, `timeout=settings.openrouter_timeout` e `temperature=settings.openrouter_temperature`, conforme [ADR-0002](../../docs/adr/0002-adocao-openrouter-via-langchain-openai.md) (proibido qualquer fallback fixo ou mockup) — **Critério de conclusão:** retorna instância `ChatOpenAI` pronta para `with_structured_output()` e `bind_tools()`, falhando explicitamente sem `OPENROUTER_API_KEY`.
- [X] T013 [P] Criar testes unitários offline em `tests/unit/test_config.py`, `tests/unit/test_chart_of_accounts.py`, `tests/unit/test_double_entry.py`, `tests/unit/test_ledger.py` e `tests/unit/test_accounting_tools.py` (depende de T006, T008, T009, T010, T011) cobrindo carregamento de env, as 7 contas do JSON, todos os edge cases de validação determinística (valor `<= 0`, débito != crédito, conta inexistente, débito == crédito, histórico/justificativa vazios), persistência em arquivo (`tmp_path`) e em memória, e contrato JSON das duas tools — **Critério de conclusão:** `pytest tests/unit/` passa 100% offline.

**Checkpoint Phase 2**: Fundação determinística, ferramentas via *function calling* e cliente OpenRouter prontos e cobertos por testes unitários.

---

## Phase 3: User Story 1 — Planejamento Explícito, Agent Loop e Operação A Obrigatória (Priority: P1) 🎯 MVP

**Goal**: Entregar o fluxo ponta a ponta completo do `AccountingAgent 0.4` para a **Operação A obrigatória** (*"Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária."*), com geração e log de plano ordenado antes da ação, *agent loop* controlado com *function calling* real, validação determinística e CLI executável.

**Independent Test**: Executar a Operação A via CLI (`accounting-agent "..."`) ou `pytest -m live -k operacao_a` e confirmar: plano ordenado registrado antes da 1ª ferramenta, chamada a `consultar_plano_de_contas`, chamada a `registrar_lancamento_contabil`, lançamento validado (`Débito 4.1.2`, `Crédito 1.1.2`, `R$ 2.500,00`, histórico e justificativa curta) e evidência salva em `output/evidencias/`.

- [X] T014 [P] [US1] Criar prompts enxutos de planejamento e execução em `src/accounting_agent/agents/prompts.py` instruindo o agente a planejar em lista ordenada, consultar o plano de contas exclusivamente via ferramenta `consultar_plano_de_contas` e validar/registrar via `registrar_lancamento_contabil` — **Critério de conclusão:** nenhuma conta ou código do plano de contas aparece copiado no texto dos prompts (`FR-003`).
- [X] T015 [P] [US1] Implementar `ExecutionRecorder` em `src/accounting_agent/agents/evidence.py` (depende de T007) para exibir logs cronológicos legíveis no terminal (`stdout`), gravar automaticamente o arquivo Markdown de evidência em `output/evidencias/evidencia_<timestamp>_<slug>.md` conforme `contracts/tools-and-cli.md` e sanitizar segredos (`OPENROUTER_API_KEY` e padrão `sk-or-...` → `[REDACTED]`) — **Critério de conclusão:** gera terminal + arquivo Markdown contendo plano, chamadas de ferramentas e resultado final sem vazar credenciais.
- [X] T016 [US1] Implementar a etapa de planejamento explícito em `src/accounting_agent/agents/planner.py` (depende de T007, T012, T014) invocando o LLM real via `with_structured_output(ExecutionPlan)` para produzir a lista ordenada de etapas (`ExecutionPlan.etapas`, `ExecutionPlan.criterio_encerramento`) antes de qualquer chamada de ferramenta — **Critério de conclusão:** retorna `ExecutionPlan` validado e o registra no `ExecutionRecorder` antes do início do loop (`FR-002`).
- [X] T017 [US1] Implementar o *agent loop* principal em `src/accounting_agent/agents/loop.py` (depende de T011, T012, T014, T015, T016) executando `llm.bind_tools(tools)` em laço explícito limitado por `max_iterations` (padrão `8`, `FR-005`), despachando `tool_calls`, registrando cada `ToolCallRecord` no `ExecutionRecorder` e encerrando imediatamente quando `registrar_lancamento_contabil` retornar `status == "registrado"` — **Critério de conclusão:** executa planejamento → loop de ferramentas → lançamento validado retornando `ExecutionTrace` com `status_final == "sucesso"`.
- [X] T018 [US1] Implementar a CLI em `src/accounting_agent/cli.py` e `src/accounting_agent/__main__.py` (depende de T006, T017) aceitando a operação em texto livre e flags `--max-iterations`, `--evidence-dir` e `--ledger-path`, com exit code `0` em sucesso e `1` em erro conforme `contracts/tools-and-cli.md` — **Critério de conclusão:** `python -m accounting_agent --help` e `accounting-agent --help` funcionam e encaminham ao workflow.
- [X] T019 [US1] **[LIVE-LLM]** Criar e executar teste real ponta a ponta da **Operação A obrigatória** em `tests/integration/test_live_operations.py` (`@pytest.mark.live`, depende de T017 e de `OPENROUTER_API_KEY` real no `.env`) validando plano prévio, chamada às duas ferramentas, Débito `4.1.2`, Crédito `1.1.2`, valor `Decimal("2500.00")`, histórico, justificativa curta e duração total `(finished_at - started_at) < 30s` (`SC-005`) — **Critério de conclusão:** `pytest -m live -k operacao_a -s` passa com LLM real via OpenRouter (sem mockups).

**Checkpoint Phase 3 (MVP)**: Operação A obrigatória funcionando de ponta a ponta com execução real no OpenRouter, plano logado, ferramentas e validação determinística!

---

## Phase 4: User Story 3 — Resiliência a Falhas de Ferramentas, Dados Inválidos e Limite de Iterações (Priority: P2)

**Goal**: Garantir tratamento resiliente e determinístico no *agent loop* para erros de validação (até 2 tentativas de correção), falhas técnicas de ferramentas (1 retentativa e encerramento claro), entradas vazias/incompletas, contas fora do plano e estouro do limite de iterações (`FR-005`, `FR-006`, `Q2`, `Q3`).

**Independent Test**: Rodar `pytest tests/integration/test_agent_loop_resilience.py` e validar todos os cenários negativos/limítrofes sem travar e com `0%` de lançamentos inválidos reportados como aprovados.

- [ ] T020 [US3] Refinar o tratamento de falhas e guardrails em `src/accounting_agent/agents/loop.py` (depende de T017) implementando explicitamente: (a) rejeição imediata de entrada vazia/só espaços (`status_final="entrada_invalida"`), (b) até **2 tentativas de correção** em `erro_validacao` devolvendo o motivo estruturado ao agente para ajustar plano/proposta (`status_final="erro_validacao"` ao exceder), (c) **1 retentativa controlada** em `erro_tecnico` de ferramenta encerrando imediatamente se persistir (`status_final="erro_ferramenta"`), (d) encerramento limpo ao atingir `max_iterations` (`status_final="limite_iteracoes"`) e (e) encerramento sem fabricar lançamento quando o LLM responder sem `tool_calls` indicando dados faltantes ou conta ausente no plano — **Critério de conclusão:** todas as transições de `data-model.md` (Seção 6) implementadas e logadas.
- [ ] T021 [US3] Criar suíte de testes de integração de resiliência em `tests/integration/test_agent_loop_resilience.py` (depende de T020) usando dublê de LLM **exclusivamente no teste** para exercitar de forma determinística: (1) erro de validação recuperado na 2ª tentativa, (2) erro de validação persistente encerrando após 2 tentativas, (3) falha técnica de ferramenta recuperada na 1ª retentativa, (4) falha técnica persistente encerrando após 1 retentativa, (5) estouro do limite de `max_iterations`, (6) entrada vazia e (7) ausência de plano de contas no prompt enviado ao modelo — **Critério de conclusão:** `pytest tests/integration/test_agent_loop_resilience.py` passa 100% com zero lançamentos inválidos persistidos.

**Checkpoint Phase 4**: Resiliência completa do *agent loop* comprovada em todos os cenários de falha e limite de iterações.

---

## Phase 5: User Story 2 — Generalização para Operações B e C (Priority: P2)

**Goal**: Comprovar que o mesmo workflow generaliza sem regras fixas para a **Operação B** (*compra de material de escritório à vista, R$ 480,00, paga em dinheiro*) e a **Operação C** (*recebimento de R$ 1.200,00 de cliente referente a duplicata, depositado na conta bancária*).

**Independent Test**: Rodar `pytest -m live -k "operacao_b or operacao_c" -s` contra o OpenRouter real e verificar Débito `4.1.1` / Crédito `1.1.1` (`R$ 480,00`) para B e Débito `1.1.2` / Crédito `1.1.3` (`R$ 1.200,00`) para C.

- [ ] T022 [US2] **[LIVE-LLM]** Adicionar cenários reais `@pytest.mark.live` para as Operações B e C em `tests/integration/test_live_operations.py` (depende de T019, T020 e `OPENROUTER_API_KEY` real) verificando geração de plano próprio, uso das duas ferramentas, lançamentos exatos (`4.1.1`/`1.1.1` `480.00` e `1.1.2`/`1.1.3` `1200.00`) e duração total `< 30s` por operação (`SC-005`) sem nenhuma regra fixa por operação em `src/accounting_agent/` — **Critério de conclusão:** `pytest -m live -s` passa para Operações A, B e C com LLM real.

**Checkpoint Phase 5**: Generalização real comprovada para as três operações do desafio (A obrigatória + B e C opcionais).

---

## Phase 6: User Story 4 — Evidências Auditáveis e Coleta para o Relatório do Ciclo 1 (Priority: P3)

**Goal**: Garantir qualidade, ordem cronológica e segurança (zero segredos) nas evidências produzidas no terminal e em `output/evidencias/`, e coletar as execuções reais para anexar ao relatório do Ciclo 1.

**Independent Test**: Rodar `pytest tests/unit/test_evidence.py` e executar via CLI as Operações A, B e C confirmando arquivos Markdown completos em `output/evidencias/`.

- [ ] T023 [P] [US4] Criar testes unitários de observabilidade e sanitização em `tests/unit/test_evidence.py` (depende de T015) verificando a ordem cronológica (entrada → plano → chamadas de ferramentas → validação → resultado final) no terminal e no arquivo Markdown, além da mascaragem garantida de `OPENROUTER_API_KEY` e tokens `sk-or-...` — **Critério de conclusão:** `pytest tests/unit/test_evidence.py` passa 100% com zero vazamento de segredos (`SC-003`).
- [ ] T024 [US4] **[LIVE-LLM]** Executar o workflow real via CLI (`accounting-agent`) para a Operação A (obrigatória), Operações B e C (opcionais) e um cenário de entrada incompleta (conforme `quickstart.md`), validando os arquivos gerados em `output/evidencias/` e `output/lancamentos.json` para compor as evidências do relatório do Ciclo 1 — **Critério de conclusão:** evidências reais completas geradas em `output/evidencias/` mostrando plano, chamadas de ferramentas e lançamento validado.

**Checkpoint Phase 6**: Evidências completas, auditáveis e livres de segredos prontas para o relatório do desafio.

---

## Phase 7: Documentação, Polimento e Entrega (`v0.4`)

**Purpose**: Atualizar documentação do repositório, executar validação final ponta a ponta e preparar o merge na `main` com a tag de entrega `v0.4`.

- [ ] T025 [P] Atualizar `README.md` na raiz com instruções completas e testadas de instalação (`pip install -e ".[dev]"`), configuração do `.env` (OpenRouter), execução via CLI (`accounting-agent`), execução dos testes (`pytest` e `pytest -m live`), localização das evidências geradas e atualização da árvore `📁 Estrutura do Repositório` refletindo `data/plano_de_contas.json`, `cli.py`, `__main__.py` e `output/` — **Critério de conclusão:** qualquer pessoa consegue clonar, configurar e rodar seguindo apenas o `README.md`, e a árvore de diretórios reflete `plan.md`.
- [ ] T026 [P] Atualizar `specs/README.md` refletindo a conclusão das fases (`tasks.md` e implementação do Ciclo 1) e registrar o resumo em `docs/historico-interacoes.md` — **Critério de conclusão:** tabela de `specs/README.md` atualizada com todos os links válidos.
- [ ] T027 Executar verificação final completa (`pytest`, `pytest -m live` se chave configurada, `git status` confirmando `.env` e `output/` ignorados e conferência de `quickstart.md`) — **Critério de conclusão:** 100% da suíte `pytest` verde e repositório limpo sem arquivos temporários ou segredos.
- [ ] T028 Preparar a entrega final do Ciclo 1 no Git: revisar histórico de commits na branch `001-cycle1-planning-execution`, realizar merge na `main`, criar a tag anotada **`v0.4`** e enviar branch + tag ao GitHub — **Critério de conclusão:** `main` atualizada no GitHub com tag `v0.4` apontando para o release funcional do `AccountingAgent 0.4`.

---

## Dependencies & Execution Order

### Grafo de Dependências entre Fases

```text
Phase 1: Setup (T001–T004)
   │
   ▼
Phase 2: Foundational — Dados, Tools e OpenRouter (T005–T013)  ◀── BLOQUEIA TODAS AS STORIES
   │
   ▼
Phase 3: US1 (P1 🎯 MVP) — Planejamento, Loop, CLI & Operação A Real (T014–T019)
   │
   ├──▶ Phase 4: US3 (P2) — Resiliência, Retries e Limite de Iterações (T020–T021)
   │        │
   │        ▼
   │    Phase 5: US2 (P2) — Generalização Operações B e C Reais (T022)  [LIVE-LLM]
   │
   └──▶ Phase 6: US4 (P3) — Testes de Evidência e Coleta Real (T023–T024)  [T024 LIVE-LLM]
            │
            ▼
Phase 7: Documentação, Validação Final e Tag v0.4 (T025–T028)
```

### Dependências Críticas de Execução Real (`[LIVE-LLM]`)
- **T012** (`src/accounting_agent/llm/openrouter.py`) exige `OPENROUTER_API_KEY` e `OPENROUTER_MODEL` configuráveis via `.env` (sem respostas fixas ou mockups em `src/`).
- **T019** (Operação A), **T022** (Operações B e C) e **T024** (coleta de evidências reais via CLI) dependem de chave OpenRouter válida no `.env` local e conectividade de rede; **não** devem ser mascaradas por mockups.
- Todas as demais tarefas (`T001`–`T018`, `T020`–`T021`, `T023`, `T025`–`T027` offline) podem ser implementadas e validadas com `pytest` determinístico offline antes da rodada live.

### Parallel Opportunities

```bash
# Phase 1 — Em paralelo após T001:
T002 (.env.example)  ||  T003 (.gitignore)  ||  T004 (LICENSE + estrutura tests/)

# Phase 2 — Em paralelo após T005:
T006 (config.py)  ||  T007 (skills/models.py)

# Phase 2 — Em paralelo após T007/T008:
T009 (skills/double_entry.py)  ||  T010 (skills/ledger.py)  ||  T012 (llm/openrouter.py)

# Phase 3 (US1) — Em paralelo antes de T016/T017:
T014 (agents/prompts.py)  ||  T015 (agents/evidence.py)

# Phase 7 — Em paralelo antes de T027:
T025 (README.md)  ||  T026 (specs/README.md + docs/historico-interacoes.md)
```

---

## Implementation Strategy

1. **MVP First (Phases 1 → 2 → 3 / US1):** completar Setup, Fundação e US1 até obter a **Operação A obrigatória** rodando de verdade com OpenRouter, plano logado, ferramentas e validação determinística.
2. **Resiliência e Generalização (Phases 4 → 5 / US3 → US2):** blindar o *agent loop* contra falhas técnicas, erros de validação e estouro de iterações, e validar generalização real nas **Operações B e C**.
3. **Evidências e Entrega `v0.4` (Phases 6 → 7 / US4 → Polish):** validar sanitização de segredos, coletar as evidências reais em `output/evidencias/`, atualizar `README.md`, rodar `pytest`, fazer merge na `main` e marcar a tag **`v0.4`**.
