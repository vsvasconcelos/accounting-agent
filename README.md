# 🤖 AccountingAgent

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Status](https://img.shields.io/badge/Status-Em%20Desenvolvimento-yellow)](#%EF%B8%8F-roadmap-dos-ciclos-24-semanas)

Agente de IA voltado para automação, classificação e auditoria de rotinas fiscais e contábeis no cenário brasileiro — desenvolvido como projeto integrador da formação **Engenharia de Agentes de IA em Produção** (*AI for Experts* — **[I2A2 Brasil](https://i2a2.org.br/)**).

---

## 🎯 Sobre o Projeto

O **AccountingAgent** busca superar o abismo entre protótipos de demonstração e sistemas agênticos prontos para produção, enfrentando um domínio real e de alta complexidade: a conformidade fiscal e contábil brasileira em meio à transição da Reforma Tributária.

O projeto segue uma abordagem **neuro-simbólica** e orientada a **Harness**, combinando raciocínio probabilístico (LLMs) com regras determinísticas, observabilidade, guardrails de segurança e controle humano (*Human-in-the-Loop*).

---

## 🔄 Fluxo de Maturidade do Agente (6 Etapas)

1. **Receber:** Ingestão multiformato (PDFs, XMLs, imagens/OCR) e extração de dados fiscais.
2. **Interpretar:** Classificação da natureza da operação e consulta a regras tributárias.
3. **Propor:** Geração de lançamentos contábeis estruturados com justificativas e evidências.
4. **Validar:** Autocrítica com cálculo do grau de confiança da decisão proposta.
5. **Aprovar:** Checkpoint estratégico de *Human-in-the-Loop* (HITL) com trilha de auditoria.
6. **Operar:** Exposição via API REST containerizada com Docker para ambiente de produção.

---

## 🧠 Mapa Mental das Aulas

Abaixo está o mapa mental consolidado da trilha **Engenharia de Agentes de IA em Produção**. Este documento visual é um material vivo e **será atualizado continuamente ao longo do andamento das 24 aulas**, acompanhando a evolução arquitetural e técnica do **AccountingAgent**.

[![Mapa Mental das Aulas - Engenharia de Agentes de IA em Produção](assets/mapamental.png)](https://vsvasconcelos.github.io/accounting-agent/)

*Clique na imagem acima para abrir o mapa mental interativo.*

---

## 🗺️ Roadmap dos Ciclos (24 Semanas)

| Ciclo       |  Aulas  | Foco Principal                                                      |     Status     |
| :---------- | :-----: | :------------------------------------------------------------------ | :------------: |
| **Ciclo 1** |  1 a 4  | Fundamentos de Agentes (*agent loop*, *tools* e planejamento)       | ✅ Concluído (`v0.4`) |
| **Ciclo 2** |  5 a 8  | Tools, Skills, *Context Engineering*, saídas estruturadas e MCP     |  ⏳ Planejado   |
| **Ciclo 3** | 9 a 12  | Memória persistente, *Agentic RAG* e gestão de conhecimento         |  ⏳ Planejado   |
| **Ciclo 4** | 13 a 16 | Sistemas Multiagentes (orquestração, cooperação e grafos de estado) |  ⏳ Planejado   |
| **Ciclo 5** | 17 a 20 | *Harness*, Segurança, Guardrails, Observabilidade e Avaliação       |  ⏳ Planejado   |
| **Ciclo 6** | 21 a 24 | Produção (API REST, Docker, HITL, testes de carga) e **Demo Day**   |  ⏳ Planejado   |

---

## 📐 Metodologia: Spec-Driven Development & ADRs

### Spec-Driven Development (GitHub Spec Kit)

Este projeto é desenvolvido utilizando **Spec-Driven Development** (*desenvolvimento orientado por especificação*) com o [**GitHub Spec Kit**](https://github.com/github/spec-kit). Antes de escrever código, cada funcionalidade passa por um ciclo estruturado e versionado no repositório:

1. **Constituição** ([`.specify/memory/constitution.md`](.specify/memory/constitution.md)) — princípios arquiteturais, restrições de domínio e regras de governança que regem todo o projeto.
2. **Especificação (`speckit-specify` / `speckit-clarify`)** — definição clara de requisitos, critérios de aceite e casos de borda em `specs/`.
3. **Planejamento (`speckit-plan`)** — desenho técnico alinhado à constituição e às decisões arquiteturais vigentes.
4. **Tarefas e Implementação (`speckit-tasks` → `speckit-implement`)** — quebra incremental em tarefas executáveis e verificáveis.

### Architectural Decision Records (ADRs)

**ADRs (*Architectural Decision Records*)** são registros curtos e versionados em Git que documentam *por que* decisões arquiteturais relevantes foram tomadas — registrando o contexto, os condutores da decisão, as alternativas consideradas, a opção escolhida e seus *trade-offs*. Decisões antigas nunca são apagadas; quando mudam, um novo ADR é criado e o anterior recebe status `Substituído`, preservando a memória técnica do projeto.

#### Como implementamos ADRs neste projeto

Conforme registrado no [**ADR-0001**](docs/adr/0001-uso-de-adrs-e-spec-driven-development.md), adotamos uma integração nativa e enxuta com o Spec Kit, sem exigir runtimes adicionais (como Node.js/npm) nem depender de travas de versão de extensões externas:

- **Padrão MADR em [`docs/adr/`](docs/adr/):** documentos em Markdown com metadados YAML (`status`, `date`, `supersedes`, `superseded-by`), baseados no template [`docs/adr/0000-template.md`](docs/adr/0000-template.md) e indexados em [`docs/adr/README.md`](docs/adr/README.md).
- **Governança na Constituição:** o Princípio V da [Constituição](.specify/memory/constitution.md) exige que todo planejamento (`speckit-plan`) consulte e valide conformidade com os ADRs vigentes (`Aceito`) e descartados (`Rejeitado`/`Substituído`).
- **Skill dedicada para o agente ([`.agents/skills/adr/SKILL.md`](.agents/skills/adr/SKILL.md)):** automatiza o ciclo de ADRs no Antigravity com três modos — **`context`** (carrega decisões vigentes antes de planejar), **`check`** (valida planos/specs contra os ADRs) e **`draft`/`new`** (gera novos ADRs sequenciais e atualiza o índice automaticamente).

---

## 📦 Pacotes e Módulos (`src/accounting_agent/`)

Em Python, **pacotes** são pastas com `__init__.py` que separam responsabilidades coesas do agente, enquanto **módulos** são arquivos `.py` individuais. No **AccountingAgent**, o fluxo de execução corre de cima para baixo (`cli`/`config` → `agents` → `llm`/`tools` → `skills` determinísticas):

```text
src/accounting_agent/                   # [pacote raiz] Pacote principal do AccountingAgent v0.4
├── __init__.py                         # [módulo] Inicializador do pacote raiz
├── __main__.py                         # [módulo] Ponto de entrada para `python -m accounting_agent`
├── cli.py                              # [módulo] CLI `accounting-agent`, parsing de argumentos e exit code 0/1
├── config.py                           # [módulo] Carregamento de `.env` (`Settings`) e proteção da chave (`SecretStr`)
├── llm/                                # [subpacote] Integração com provedores de LLM
│   ├── __init__.py                     # [módulo] Inicializador do subpacote `llm`
│   └── openrouter.py                   # [módulo] Factory `create_openrouter_llm` (`ChatOpenAI` via OpenRouter)
├── agents/                             # [subpacote] Planejamento, agent loop e observabilidade
│   ├── __init__.py                     # [módulo] Inicializador do subpacote `agents`
│   ├── prompts.py                      # [módulo] Prompts `PLANNER_*` e `AGENT_*` (nunca embute o plano de contas)
│   ├── planner.py                      # [módulo] Plano ordenado pré-execução via `with_structured_output(ExecutionPlan)`
│   ├── loop.py                         # [módulo] Agent loop controlado (máx. 8 iterações, retries 2x validação / 1x técnico)
│   └── evidence.py                     # [módulo] Gravação cronológica (terminal + Markdown) com sanitização `[REDACTED]`
├── tools/                              # [subpacote] Ferramentas expostas ao LLM via function calling
│   ├── __init__.py                     # [módulo] Inicializador do subpacote `tools`
│   └── accounting_tools.py             # [módulo] `StructuredTool`s `consultar_plano_de_contas` e `registrar_lancamento_contabil`
└── skills/                             # [subpacote] Domínio contábil e validações determinísticas puras
    ├── __init__.py                     # [módulo] Inicializador do subpacote `skills`
    ├── models.py                       # [módulo] Modelos Pydantic v2 com `Decimal` (`ROUND_HALF_UP`) e selo de validação
    ├── chart_of_accounts.py            # [módulo] Leitura e filtro do `data/plano_de_contas.json` (7 contas, fora do prompt)
    ├── double_entry.py                 # [módulo] Validador determinístico de partidas dobradas (débito == crédito)
    └── ledger.py                       # [módulo] Repositório de lançamentos (`output/lancamentos.json` ou `in_memory=True`)
```

---

## 🏗️ Arquitetura Visual (`v0.4`)

Os diagramas abaixo são rastreados diretamente no código-fonte de `src/accounting_agent/` (gerados sob demanda com [Archify](https://github.com/tt-a1i/archify) fora das dependências do `pyproject.toml`). Enquanto [`docs/adr/`](docs/adr/) preserva o *porquê* das decisões arquiteturais, estes diagramas mostram o *como* vigente do marco `v0.4`. Para o mapa completo dos 13 módulos, fluxo ponta a ponta em ASCII e suíte de testes, consulte o guia arquitetural em [`docs/arquitetura/README.md`](docs/arquitetura/README.md).

### Arquitetura em Camadas (`v0.4`)

[![Arquitetura em Camadas — AccountingAgent v0.4](assets/v0.4-arquitetura.svg)](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-arquitetura.html)

*Clique na imagem para explorar a versão interativa ([HTML standalone](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-arquitetura.html)) com referências ao código e navegação para o Agent Loop.*

### Fluxo do Agent Loop (`v0.4`)

[![Fluxo do Agent Loop — AccountingAgent v0.4](assets/v0.4-agent-loop.svg)](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-agent-loop.html)

*Clique na imagem para explorar a versão interativa ([HTML standalone](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-agent-loop.html)) mostrando planejamento explícito, function calling, retries diferenciados (`2x` validação / `1x` técnico) e limite de `8` iterações.*

### Diagnóstico Arquitetural — Code Analysis (`v0.4`)

- **Visão alinhada ao diagrama:** [Architecture Diagnosis (GitHub Pages)](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/code-analysis/architecture.html) *(cópia local em [`docs/arquitetura/code-analysis/architecture.html`](docs/arquitetura/code-analysis/architecture.html))*
- **Workbench interativo (Atlas + Achados):** [Code Analysis Workbench (GitHub Pages)](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/code-analysis/analysis/repo.analysis.html) *(cópia local em [`docs/arquitetura/code-analysis/analysis/repo.analysis.html`](docs/arquitetura/code-analysis/analysis/repo.analysis.html))*

---

## 📁 Estrutura do Repositório

```text
accounting-agent/
├── .specify/                   # Configuração, constituição, templates e scripts do GitHub Spec Kit
├── .agents/
│   └── skills/                 # Skills integradas ao Antigravity (speckit-* e adr)
├── data/
│   └── plano_de_contas.json    # Plano de contas simplificado (7 contas, fora do prompt)
├── output/                     # Gerado em execução (ignorado pelo Git)
│   ├── lancamentos.json        # Lançamentos contábeis validados e persistidos
│   └── evidencias/             # Evidências Markdown cronológicas por execução
├── pyproject.toml              # Metadados v0.4.0, dependências Python 3.11+, CLI e pytest
├── README.md                   # Documentação principal do repositório
├── .env.example                # Modelo de variáveis de ambiente (OpenRouter e configurações)
├── src/
│   └── accounting_agent/       # Código-fonte principal do pacote
│       ├── __main__.py         # Execução via `python -m accounting_agent`
│       ├── cli.py              # Interface CLI (`accounting-agent`)
│       ├── config.py           # Carregamento e validação de configurações (.env)
│       ├── llm/                # Factory OpenRouter via LangChain (`ChatOpenAI`)
│       ├── agents/             # Prompts, planner, evidence recorder e agent loop controlado
│       ├── tools/              # Ferramentas LangChain via function calling
│       └── skills/             # Modelos Pydantic, plano de contas, partidas dobradas e ledger
├── tests/
│   ├── unit/                   # Testes unitários determinísticos offline
│   └── integration/            # Testes de resiliência do loop + testes live (`@pytest.mark.live`)
├── specs/                      # Especificações, planos e tarefas gerados pelo Spec Kit
└── docs/                       # Documentação técnica, histórico, referências e experimentos
    ├── adr/                    # Architectural Decision Records (MADR)
    └── arquitetura/            # Diagramas HTML interativos (GitHub Pages) por marco (v0.4, ...)
```

---

## 🚀 Como Executar Localmente

### Pré-requisitos

- Python **3.11+**
- Git
- Chaves de API dos provedores de LLM utilizados

### 1. Clonar o repositório

```bash
git clone https://github.com/vsvasconcelos/accounting-agent.git
cd accounting-agent
```

### 2. Criar e ativar o ambiente virtual

```bash
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
# .venv\Scripts\activate   # Windows
```

### 3. Instalar dependências

```bash
pip install -e ".[dev]"
```

### 4. Configurar variáveis de ambiente (OpenRouter)

Copie o arquivo de exemplo e preencha com sua chave real do [OpenRouter](https://openrouter.ai/) (`OPENROUTER_API_KEY`) e um modelo com suporte confiável a *tool/function calling* em `OPENROUTER_MODEL` (o arquivo `.env` permanece ignorado pelo Git):

```bash
cp .env.example .env
```

### 5. Executar o agente via CLI (AccountingAgent 0.4)

```bash
# Operação A (obrigatória — Ciclo 1)
accounting-agent "Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária."

# Operação B (generalização)
accounting-agent "Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro."

# Operação C (generalização)
accounting-agent "Recebimento de R$ 1.200,00 de um cliente, referente a uma duplicata, depositado na conta bancária."

# Também funciona via módulo Python:
python -m accounting_agent --help
```

Cada execução exibe o plano explícito, as chamadas de ferramentas e o lançamento validado no terminal, salvando automaticamente:
- **Evidência Markdown (sanitizada):** `output/evidencias/evidencia_<timestamp>_<slug>.md`
- **Lançamentos persistidos:** `output/lancamentos.json`

### 6. Executar os testes (`pytest`)

```bash
# Suíte determinística offline (unitários + resiliência do agent loop)
pytest -v

# Testes ponta a ponta reais contra o OpenRouter (requer OPENROUTER_API_KEY no .env)
pytest -m live -s -v
```

---

## 📚 Documentação e Experimentos

- **Arquitetura e Mapa do Código (`v0.4`):** guia consolidado dos 13 módulos, fluxo ponta a ponta, diagramas Archify e testes em [`docs/arquitetura/README.md`](docs/arquitetura/README.md), e leitura guiada passo a passo (*Code Walkthrough*) em [`docs/arquitetura/guia-do-codigo.md`](docs/arquitetura/guia-do-codigo.md).
- **Especificações e Planos (SDD):** índice navegável por ciclo/feature em [`specs/README.md`](specs/README.md).
- **Decisões Arquiteturais (ADRs):** histórico de decisões em [`docs/adr/`](docs/adr/).
- **Experimentos e Histórico:** registros de experimentos em [`docs/`](docs/) e histórico contínuo em [`docs/historico-interacoes.md`](docs/historico-interacoes.md).

---

## 📄 Licença

Este projeto é distribuído sob a licença **MIT**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 👤 Autor

Desenvolvido por **[Vagner Sanches Vasconcelos](https://www.linkedin.com/in/vsvasconcelos)** durante a formação **Engenharia de Agentes de IA em Produção — [I2A2 Brasil](https://i2a2.org.br/)**