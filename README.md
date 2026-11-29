# 🤖 AccountingAgent

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Status](https://img.shields.io/badge/Status-Em%20Desenvolvimento-yellow)](#%EF%B8%8F-roadmap-dos-ciclos-24-semanas)

Agente de IA voltado para automação, classificação e auditoria de rotinas fiscais e contábeis no cenário brasileiro — desenvolvido como projeto integrador da formação **Engenharia de Agentes de IA em Produção** (*AI for Experts* — **I2A2**).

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

![Mapa Mental das Aulas - Engenharia de Agentes de IA em Produção](mapamental.png)

---

## 🗺️ Roadmap dos Ciclos (24 Semanas)

| Ciclo       |  Aulas  | Foco Principal                                                      |     Status     |
| :---------- | :-----: | :------------------------------------------------------------------ | :------------: |
| **Ciclo 1** |  1 a 4  | Fundamentos de Agentes (*agent loop*, *tools* e planejamento)       | 🔄 Em andamento |
| **Ciclo 2** |  5 a 8  | Tools, Skills, *Context Engineering*, saídas estruturadas e MCP     |  ⏳ Planejado   |
| **Ciclo 3** | 9 a 12  | Memória persistente, *Agentic RAG* e gestão de conhecimento         |  ⏳ Planejado   |
| **Ciclo 4** | 13 a 16 | Sistemas Multiagentes (orquestração, cooperação e grafos de estado) |  ⏳ Planejado   |
| **Ciclo 5** | 17 a 20 | *Harness*, Segurança, Guardrails, Observabilidade e Avaliação       |  ⏳ Planejado   |
| **Ciclo 6** | 21 a 24 | Produção (API REST, Docker, HITL, testes de carga) e **Demo Day**   |  ⏳ Planejado   |

---

## 📁 Estrutura do Repositório

```text
accounting-agent/
├── pyproject.toml              # Metadados do projeto, dependências e configuração de ferramentas
├── README.md                   # Documentação principal do repositório
├── .env.example                # Modelo de variáveis de ambiente (chaves de API e configurações)
├── src/
│   └── accounting_agent/       # Código-fonte principal do pacote
│       ├── llm/                # Clientes, provedores e abstrações de modelos de linguagem
│       ├── agents/             # Definição dos agentes, loops de decisão e orquestração
│       ├── tools/              # Ferramentas executáveis pelos agentes (extração, cálculos, consultas)
│       ├── skills/             # Capacidades modulares e fluxos especializados de domínio contábil
│       └── config.py           # Carregamento e validação de configurações da aplicação
├── tests/                      # Testes unitários, de integração e avaliações automatizadas
└── docs/                       # Documentação técnica, registros de experimentos e anotações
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

### 4. Configurar variáveis de ambiente

Copie o arquivo de exemplo e preencha com suas credenciais (o arquivo `.env` permanece ignorado pelo Git):

```bash
cp .env.example .env
```

### 5. Executar os testes

```bash
pytest
```

---

## 📚 Documentação e Experimentos

Os registros de experimentos de limites dos modelos (variação estocástica, alucinação por ausência de contexto, injeção de contexto) e decisões arquiteturais estão documentados no diretório [`docs/`](docs/).

---
# 🤖 AccountingAgent

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Status](https://img.shields.io/badge/Status-Em%20Desenvolvimento-yellow)](#%EF%B8%8F-roadmap-dos-ciclos-24-semanas)

Agente de IA voltado para automação, classificação e auditoria de rotinas fiscais e contábeis no cenário brasileiro — desenvolvido como projeto integrador da formação **Engenharia de Agentes de IA em Produção** (*AI for Experts* — **I2A2**).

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

![Mapa Mental das Aulas - Engenharia de Agentes de IA em Produção](mapamental.png)

---

## 🗺️ Roadmap dos Ciclos (24 Semanas)

| Ciclo       |  Aulas  | Foco Principal                                                      |     Status     |
| :---------- | :-----: | :------------------------------------------------------------------ | :------------: |
| **Ciclo 1** |  1 a 4  | Fundamentos de Agentes (*agent loop*, *tools* e planejamento)       | 🔄 Em andamento |
| **Ciclo 2** |  5 a 8  | Tools, Skills, *Context Engineering*, saídas estruturadas e MCP     |  ⏳ Planejado   |
| **Ciclo 3** | 9 a 12  | Memória persistente, *Agentic RAG* e gestão de conhecimento         |  ⏳ Planejado   |
| **Ciclo 4** | 13 a 16 | Sistemas Multiagentes (orquestração, cooperação e grafos de estado) |  ⏳ Planejado   |
| **Ciclo 5** | 17 a 20 | *Harness*, Segurança, Guardrails, Observabilidade e Avaliação       |  ⏳ Planejado   |
| **Ciclo 6** | 21 a 24 | Produção (API REST, Docker, HITL, testes de carga) e **Demo Day**   |  ⏳ Planejado   |

---

## 📁 Estrutura do Repositório

```text
accounting-agent/
├── pyproject.toml              # Metadados do projeto, dependências e configuração de ferramentas
├── README.md                   # Documentação principal do repositório
├── .env.example                # Modelo de variáveis de ambiente (chaves de API e configurações)
├── src/
│   └── accounting_agent/       # Código-fonte principal do pacote
│       ├── llm/                # Clientes, provedores e abstrações de modelos de linguagem
│       ├── agents/             # Definição dos agentes, loops de decisão e orquestração
│       ├── tools/              # Ferramentas executáveis pelos agentes (extração, cálculos, consultas)
│       ├── skills/             # Capacidades modulares e fluxos especializados de domínio contábil
│       └── config.py           # Carregamento e validação de configurações da aplicação
├── tests/                      # Testes unitários, de integração e avaliações automatizadas
└── docs/                       # Documentação técnica, registros de experimentos e anotações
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

### 4. Configurar variáveis de ambiente

Copie o arquivo de exemplo e preencha com suas credenciais (o arquivo `.env` permanece ignorado pelo Git):

```bash
cp .env.example .env
```

### 5. Executar os testes

```bash
pytest
```

---

## 📚 Documentação e Experimentos

Os registros de experimentos de limites dos modelos (variação estocástica, alucinação por ausência de contexto, injeção de contexto) e decisões arquiteturais estão documentados no diretório [`docs/`](docs/).

---

## 📄 Licença

Este projeto é distribuído sob a licença **MIT**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 👤 Autor

Desenvolvido por **[@vsvasconcelos](https://github.com/vsvasconcelos)** durante a formação **Engenharia de Agentes de IA em Produção — I2A2**.# 🤖 AccountingAgent

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](pyproject.toml)
[![Status](https://img.shields.io/badge/Status-Em%20Desenvolvimento-yellow)](#%EF%B8%8F-roadmap-dos-ciclos-24-semanas)

Agente de IA voltado para automação, classificação e auditoria de rotinas fiscais e contábeis no cenário brasileiro — desenvolvido como projeto integrador da formação **Engenharia de Agentes de IA em Produção** (*AI for Experts* — **I2A2**).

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

![Mapa Mental das Aulas - Engenharia de Agentes de IA em Produção](mapamental.png)

---

## 🗺️ Roadmap dos Ciclos (24 Semanas)

| Ciclo       |  Aulas  | Foco Principal                                                      |     Status     |
| :---------- | :-----: | :------------------------------------------------------------------ | :------------: |
| **Ciclo 1** |  1 a 4  | Fundamentos de Agentes (*agent loop*, *tools* e planejamento)       | 🔄 Em andamento |
| **Ciclo 2** |  5 a 8  | Tools, Skills, *Context Engineering*, saídas estruturadas e MCP     |  ⏳ Planejado   |
| **Ciclo 3** | 9 a 12  | Memória persistente, *Agentic RAG* e gestão de conhecimento         |  ⏳ Planejado   |
| **Ciclo 4** | 13 a 16 | Sistemas Multiagentes (orquestração, cooperação e grafos de estado) |  ⏳ Planejado   |
| **Ciclo 5** | 17 a 20 | *Harness*, Segurança, Guardrails, Observabilidade e Avaliação       |  ⏳ Planejado   |
| **Ciclo 6** | 21 a 24 | Produção (API REST, Docker, HITL, testes de carga) e **Demo Day**   |  ⏳ Planejado   |

---

## 📁 Estrutura do Repositório

```text
accounting-agent/
├── pyproject.toml              # Metadados do projeto, dependências e configuração de ferramentas
├── README.md                   # Documentação principal do repositório
├── .env.example                # Modelo de variáveis de ambiente (chaves de API e configurações)
├── src/
│   └── accounting_agent/       # Código-fonte principal do pacote
│       ├── llm/                # Clientes, provedores e abstrações de modelos de linguagem
│       ├── agents/             # Definição dos agentes, loops de decisão e orquestração
│       ├── tools/              # Ferramentas executáveis pelos agentes (extração, cálculos, consultas)
│       ├── skills/             # Capacidades modulares e fluxos especializados de domínio contábil
│       └── config.py           # Carregamento e validação de configurações da aplicação
├── tests/                      # Testes unitários, de integração e avaliações automatizadas
└── docs/                       # Documentação técnica, registros de experimentos e anotações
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

### 4. Configurar variáveis de ambiente

Copie o arquivo de exemplo e preencha com suas credenciais (o arquivo `.env` permanece ignorado pelo Git):

```bash
cp .env.example .env
```

### 5. Executar os testes

```bash
pytest
```

---

## 📚 Documentação e Experimentos

Os registros de experimentos de limites dos modelos (variação estocástica, alucinação por ausência de contexto, injeção de contexto) e decisões arquiteturais estão documentados no diretório [`docs/`](docs/).

---

## 📄 Licença

Este projeto é distribuído sob a licença **MIT**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 👤 Autor

Desenvolvido por **[@vsvasconcelos](https://github.com/vsvasconcelos)** durante a formação **Engenharia de Agentes de IA em Produção — I2A2**.
## 📄 Licença

Este projeto é distribuído sob a licença **MIT**. Consulte o arquivo [LICENSE](LICENSE) para mais detalhes.

---

## 👤 Autor

Desenvolvido por **[@vsvasconcelos](https://github.com/vsvasconcelos)** durante a formação **Engenharia de Agentes de IA em Produção — I2A2**.