---
status: "Aceito"
date: 2026-12-19
decision-makers: ["@vsvasconcelos"]
supersedes: null
superseded-by: null
---

# ADR-0002: Adoção do OpenRouter via LangChain (`ChatOpenAI`) e Harness Enxuto em Python

## Contexto e Problema

No Ciclo 1 (`AccountingAgent 0.4`), o agente precisa executar um workflow real com LLM real, suportando planejamento estruturado (*structured output*) e chamadas de ferramentas (*function calling*) usando **LangChain** como framework base (conforme `constitution.md` v1.1.0), mantendo as credenciais fora do código e a arquitetura simples e auditável no ecossistema Python 3.11+.

Também era necessário decidir se o *harness* do *agent loop* no Ciclo 1 seria construído de forma enxuta em Python sobre `langchain-core`/`langchain-openai` ou utilizando frameworks/SDKs mais pesados (como `LangGraph` ou `OpenWorker Harness SDK`).

## Condutores da Decisão

- Flexibilidade para testar e trocar modelos com suporte confiável a *tool/function calling* apenas via variável de ambiente (`OPENROUTER_MODEL`), sem reescrever código.
- Transparência total sobre o *agent loop* (iteração, critério de parada, limite de 8 iterações e política diferenciada de retries), que é competência avaliada diretamente no Ciclo 1.
- Simplicidade (YAGNI) e ausência de runtimes adicionais fora do ecossistema Python (`ADR-0001`).
- Execução real com LLM real, sem mockups ou respostas fixas em código de produção.

## Opções Consideradas

1. **OpenRouter via `langchain-openai` (`ChatOpenAI` com `base_url` do OpenRouter) + harness enxuto em Python (`src/accounting_agent/agents/`)** — provedor unificado via API OpenAI-compatível, controle total e explícito do *agent loop* e zero dependências pesadas extras.
2. **SDK nativo de um único provedor (OpenAI, Gemini ou Anthropic diretamente)** — maior acoplamento a um único fornecedor e mais trabalho para comparar modelos.
3. **Adotar `LangGraph` ou `OpenWorker Harness SDK` já no Ciclo 1** — adiciona complexidade e dependências desnecessárias antes do Ciclo 4 (multiagentes/grafos de estado) ou exige runtime/SDK fora do escopo enxuto em Python.

## Decisão Escolhida

Opção escolhida: **"OpenRouter via `langchain-openai` (`ChatOpenAI` com `base_url` do OpenRouter) + harness enxuto em Python (`src/accounting_agent/agents/`)"**, porque atende integralmente à `constitution.md` v1.1.0, oferece portabilidade de modelos via `.env` (`OPENROUTER_API_KEY`, `OPENROUTER_MODEL`, `OPENROUTER_BASE_URL`, `OPENROUTER_TIMEOUT`) e mantém o *agent loop* transparente, testável e livre de complexidade prematura.

### Consequências

- **Positivas:**
  - Troca instantânea de modelo via variável de ambiente sem alteração de código.
  - Controle determinístico e legível sobre contagem de iterações, retries diferenciados e geração de evidências.
  - Dependências mínimas em `pyproject.toml` (`langchain-core`, `langchain-openai`, `pydantic`).
- **Negativas / Trade-offs:**
  - Exige selecionar no `OPENROUTER_MODEL` modelos com suporte confiável a *function calling* e *structured output*.
  - Dependência de conectividade e saldo/chave ativa no OpenRouter para execuções reais.
- **Neutras / Próximos passos:**
  - Em ciclos futuros (ex.: Ciclo 4 — Multiagentes), um novo ADR poderá introduzir grafos de estado (como `LangGraph`) se a complexidade de orquestração justificar.

## Validação e Referências

- Especificação do Ciclo 1: [`specs/001-cycle1-planning-execution/spec.md`](../../specs/001-cycle1-planning-execution/spec.md)
- Plano técnico: [`specs/001-cycle1-planning-execution/plan.md`](../../specs/001-cycle1-planning-execution/plan.md)
- Constituição do projeto: [`.specify/memory/constitution.md`](../../.specify/memory/constitution.md)
