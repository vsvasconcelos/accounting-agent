# Phase 0 Research: Workflow Agentic de Planejamento e Execução (Ciclo 1 — AccountingAgent 0.4)

> **Sobre este documento:** Consolida as investigações e escolhas técnicas feitas durante o planejamento (`/speckit-plan`), registrando alternativas avaliadas antes da geração do código.

**Feature**: `001-cycle1-planning-execution` | **Date**: 2026-12-19

Este documento consolida as decisões técnicas da Fase 0, eliminando incertezas antes do desenho detalhado (`data-model.md`, `contracts/` e `plan.md`).

---

## 1. Provedor de LLM e Integração LangChain

- **Decision:** Utilizar **OpenRouter** via API compatível com OpenAI usando `langchain-openai` (`ChatOpenAI` com `base_url="https://openrouter.ai/api/v1"` e `api_key=OPENROUTER_API_KEY`), com modelo configurável via `OPENROUTER_MODEL` (padrão sugerido com suporte confiável a *tool/function calling*, ex.: `openai/gpt-4o-mini`) e parâmetros opcionais `OPENROUTER_BASE_URL`, `OPENROUTER_TIMEOUT` e `OPENROUTER_TEMPERATURE` (padrão `0.0` para maior estabilidade em tarefas contábeis).
- **Rationale:**
  - Atende à `constitution.md` (Princípio IV: LangChain como framework base, execução real com LLM real, segredos apenas em variáveis de ambiente).
  - O OpenRouter permite trocar de modelo (OpenAI, Anthropic, Google, etc.) apenas alterando `OPENROUTER_MODEL` no `.env`, sem alterar código ou instalar múltiplos SDKs de provedores.
  - `ChatOpenAI` do `langchain-openai` oferece suporte maduro a `bind_tools()` (*function calling*) e `with_structured_output()` (geração do plano ordenado estruturado).
- **Alternatives considered:**
  - SDK nativo de um único provedor (`openai`, `google-genai` ou `anthropic` diretamente) — maior acoplamento e menos flexibilidade para comparar modelos durante o curso.
  - `LiteLLM` — camada extra desnecessária no Ciclo 1 já que o OpenRouter já unifica provedores via endpoint OpenAI-compatível.

---

## 2. Arquitetura do Agent Loop e Harness no Ciclo 1

- **Decision:** Implementar um **harness enxuto em Python puro sobre `langchain-core` / `langchain-openai`** em `src/accounting_agent/agents/`, com duas etapas explícitas e observáveis:
  1. **Planejamento explícito (`planner.py`):** invoca o LLM real com saída estruturada (Pydantic `ExecutionPlan`) para gerar uma lista ordenada de etapas e a registra imediatamente no log antes de qualquer chamada de ferramenta.
  2. **Loop de execução controlado (`loop.py`):** executa o *agent loop* com `llm.bind_tools(tools)` em um laço `for iteration in range(1, max_iterations + 1)` explícito (padrão `8` iterações configurável), permitindo controle determinístico sobre:
     - contagem exata de iterações (1 iteração = 1 ciclo de chamada ao modelo / despacho de ferramentas);
     - critério explícito de encerramento (lançamento validado e registrado com sucesso, ou falha irrecuperável diagnosticada);
     - política de falhas diferenciada (`Q2` da spec): até **2 tentativas de correção** para erros de validação/dados inválidos (devolvendo o erro estruturado ao agente para ajustar plano/proposta) e **1 retentativa controlada** para falhas técnicas de ferramenta (encerrando imediatamente com mensagem clara se persistir).
- **Rationale:**
  - Mantém transparência total sobre cada passo do *agent loop* (competência avaliada diretamente no Ciclo 1) sem caixas-pretas.
  - Evita dependências pesadas prematuras (como `langgraph`, `AgentExecutor` legado ou `openworker-harness-sdk`), respeitando o princípio YAGNI e o roadmap (grafos de estado e multiagentes entram no Ciclo 4).
- **Alternatives considered:**
  - `AgentExecutor` / `create_tool_calling_agent` do LangChain — dificulta controlar a distinção exata entre 1 retry técnico vs 2 correções de validação e exige callbacks mais verbosos para evidências limpas.
  - `LangGraph` — poderoso, porém desnecessário para um único agente linear com loop simples no Ciclo 1 (planejado para o Ciclo 4).
  - `OpenWorker Harness SDK` — explicitamente descartado neste ciclo para manter o harness 100% enxuto no ecossistema Python.

---

## 3. Persistência do Plano de Contas e dos Lançamentos

- **Decision:**
  - **Plano de contas simplificado:** persistido em arquivo JSON versionado no repositório em `data/plano_de_contas.json` (contendo exatamente as 7 contas do desafio com `codigo`, `nome` e `grupo`), carregado sob demanda por um repositório Python compartilhado (`ChartOfAccountsRepository`) usado tanto pela ferramenta de consulta (`consultar_plano_de_contas`) quanto pelo validador determinístico.
  - **Lançamentos registrados:** persistidos em arquivo JSON local de saída (`output/lancamentos.json`, caminho configurável via `LEDGER_OUTPUT_PATH`), com suporte a modo em memória (`in_memory=True`) para testes unitários/integração isolados.
- **Rationale:**
  - Atende `Q1` da spec e `FR-003`/`FR-004`: desacopla o plano de contas do prompt e garante fonte única de verdade (*Single Source of Truth*) entre consulta via ferramenta e validação determinística.
  - JSON é nativo da biblioteca padrão do Python (`json`), legível por humanos e auditável diretamente no Git sem exigir banco de dados (SQLite/Postgres).
- **Alternatives considered:**
  - Dicionário Python hardcoded no módulo de ferramentas — mistura dados e código, dificultando auditoria e evolução do plano de contas.
  - YAML ou CSV — YAML exigiria dependência extra (`PyYAML`) apenas para 7 registros; CSV perde tipagem e estrutura para lançamentos com metadados.
  - SQLite — complexidade desnecessária para o escopo do Ciclo 1 (YAGNI).

---

## 4. Validação Contábil Determinística (Partidas Dobradas)

- **Decision:** Isolar a validação contábil em funções/serviços determinísticos puros em `src/accounting_agent/skills/double_entry.py` (chamados internamente pela ferramenta `registrar_lancamento_contabil`), validando via Pydantic + regras de domínio:
  1. Existência da conta de débito e da conta de crédito em `data/plano_de_contas.json`;
  2. Total de débitos estritamente igual ao total de créditos (usando `Decimal` com 2 casas decimais para evitar erros de ponto flutuante);
  3. Valor monetário estritamente positivo (`> 0`);
  4. Conta de débito diferente da conta de crédito (`conta_debito != conta_credito`);
  5. Preenchimento não vazio de `historico` e `justificativa`.
- **Rationale:**
  - Cumpre o Princípio I da `constitution.md` e `FR-007`/`FR-008`: nenhuma regra aritmética ou estrutural fica dependente do LLM.
  - O uso de `Decimal` elimina imprecisões de `float` em valores monetários brasileiros (`R$`).
- **Alternatives considered:**
  - Validar via prompt/LLM — viola diretamente o Princípio I (*Arquitetura Neuro-Simbólica*).
  - Usar `float` — sujeito a erros de arredondamento em operações financeiras.

---

## 5. Formato das Evidências de Execução e Proteção de Segredos

- **Decision:** Criar um gravador de evidências estruturado (`ExecutionRecorder` em `src/accounting_agent/agents/evidence.py`) que:
  - Emite saída limpa e cronológica no terminal (`stdout`);
  - Salva automaticamente ao final de cada execução um arquivo Markdown legível em `output/evidencias/evidencia_<YYYYMMDD-HHMMSS>_<slug>.md` (caminho configurável via `EVIDENCE_OUTPUT_DIR`), pronto para anexar ao relatório do Ciclo 1;
  - Aplica sanitização determinística (*redaction*) de segredos (substituindo qualquer ocorrência de `OPENROUTER_API_KEY` ou padrão `sk-or-...` por `[REDACTED]`) antes de exibir no terminal ou gravar em disco.
- **Rationale:**
  - Atende `Q4` da spec, `FR-010`, `FR-011` e `SC-003`: entrega evidência legível e auditável imediatamente utilizável na Seção 6 do relatório do desafio, com proteção contra vazamento de credenciais.
- **Alternatives considered:**
  - Apenas `logging` texto bruto em `stdout` — exige formatação manual para o relatório e dificulta leitura estruturada.
  - Apenas JSON — menos amigável para leitura direta no relatório do desafio (embora os payloads de entrada/saída das ferramentas sejam exibidos em blocos JSON dentro do Markdown).

---

## 6. Estratégia de Testes (`pytest`) e Conformidade com Execução Real

- **Decision:** Separar os testes em duas camadas em `tests/`:
  - **Testes determinísticos offline (`tests/unit/` e `tests/integration/`):** validam carregador do plano de contas, validador de partidas dobradas, persistência em memória/arquivo, sanitização de logs, `config.py`, e fluxos de resiliência do *agent loop* (erro de validação + 2 retries, falha técnica + 1 retry + parada limpa, estouro de `max_iterations`, entrada vazia). Apenas dentro de `tests/` usa-se um dublê de LLM controlado para testar determinismo do loop — **nunca** em `src/accounting_agent/`.
  - **Testes reais ponta a ponta (`tests/integration/test_live_operations.py`, marcados com `@pytest.mark.live`):** executam o workflow real contra o OpenRouter para a Operação A (obrigatória) e Operações B/C (opcionais) quando `OPENROUTER_API_KEY` estiver configurada.
- **Rationale:**
  - Garante `pytest` rápido, gratuito e determinístico no dia a dia, ao mesmo tempo em que comprova execução real ponta a ponta com LLM real sem nenhum mockup ou resposta fixa em `src/`.
