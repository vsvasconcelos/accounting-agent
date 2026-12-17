# AccountingAgent Constitution

> **Sobre este documento:** A *Constitution* define os princípios e regras inegociáveis do projeto no Spec-Driven Development (SDD). Ela funciona como contrato-base para humanos e agentes de IA, garantindo que especificações, planos, tarefas e implementações permaneçam alinhados ao domínio e às decisões arquiteturais vigentes. É criada no início do projeto (via `/speckit-constitution`) e alterada apenas de forma versionada e justificada.

## Core Principles

### I. Arquitetura Neuro-Simbólica & Harness-First
O **AccountingAgent** combina raciocínio probabilístico (LLMs) com regras determinísticas de domínio fiscal e contábil brasileiro. Cálculos tributários, validações estruturais e regras legais conhecidas **DEVEM** ser executados por código determinístico/ferramentas verificáveis — nunca delegados exclusivamente à geração livre do LLM. Todo fluxo agêntico deve operar com observabilidade, limites claros e guardrails de segurança (*Harness*).

### II. Human-in-the-Loop (HITL) & Auditabilidade (NON-NEGOTIABLE)
Rotinas fiscais e contábeis exigem rastreabilidade completa. Toda proposta de lançamento ou classificação gerada pelo agente **DEVE** incluir saída estruturada, justificativa explícita, evidências de origem e grau de confiança. Ações de impacto contábil/fiscal devem respeitar checkpoints de aprovação humana (*Human-in-the-Loop*) com trilha de auditoria preservada.

### III. Fluxo de Maturidade em 6 Etapas & Modularidade
O sistema evolui de forma incremental seguindo as 6 etapas — **Receber → Interpretar → Propor → Validar → Aprovar → Operar** — com responsabilidades isoladas nos pacotes de `src/accounting_agent/`:
- `llm/`: clientes, provedores e abstrações de modelos de linguagem;
- `agents/`: loops de decisão, planejamento e orquestração;
- `tools/`: ferramentas determinísticas executáveis (extração, cálculos, consultas);
- `skills/`: capacidades modulares e fluxos especializados de domínio contábil;
- `config.py`: carregamento e validação centralizada de configurações.

### IV. Qualidade, Testes & Experimentação Documentada
- Stack principal em **Python 3.11+**, gerenciada via `pyproject.toml`.
- Funcionalidades novas e correções devem incluir testes automatizados em `tests/` executáveis com `pytest`.
- Experimentos de limites de modelos (variação estocástica, alucinação por ausência de contexto, injeção de contexto) devem ser registrados em `docs/`.
- Credenciais e chaves de API **NUNCA** podem ser versionadas; usar variáveis de ambiente documentadas em `.env.example` com `.env` ignorado pelo Git.

### V. Governança por Architectural Decision Records (ADRs)
Decisões arquiteturais significativas são registradas em `docs/adr/` no formato **MADR** (`docs/adr/0000-template.md`), indexadas em `docs/adr/README.md` e operadas pela skill `.agents/skills/adr/SKILL.md`:
- **Antes de planejar (`speckit-plan`):** o agente **DEVE** consultar os ADRs vigentes (`Aceito`) e descartados (`Rejeitado`/`Substituído`) em `docs/adr/` para garantir alinhamento.
- **Após planejar:** todo `plan.md` deve ser verificado contra os ADRs vigentes; qualquer conflito exige revisão do plano ou proposição explícita de um novo ADR que marque o anterior como `Substituído`.
- **Imutabilidade:** ADRs antigos nunca são apagados — apenas atualizados em status (`Substituído` ou `Depreciado`).

## Restrições Técnicas e de Segurança

- **Domínio:** conformidade fiscal e contábil brasileira (incluindo transição da Reforma Tributária).
- **Segurança:** validação rigorosa de entradas externas (PDFs, XMLs, imagens/OCR), prevenção contra prompt injection em documentos fiscais e proteção de dados sensíveis em logs.
- **Simplicidade (YAGNI):** introduzir dependências externas apenas quando justificadas; evitar runtimes adicionais desnecessários fora do ecossistema Python.

## Fluxo de Desenvolvimento (Spec-Driven Development)

1. Especificar a feature com `speckit-specify` (e refinar com `speckit-clarify` quando houver ambiguidades).
2. Consultar `docs/adr/` e planejar com `speckit-plan`, validando conformidade com esta constituição e com os ADRs vigentes.
3. Registrar novas decisões arquiteturais relevantes em `docs/adr/` (via skill `adr`).
4. Quebrar em tarefas com `speckit-tasks`, validar consistência com `speckit-analyze` e implementar com `speckit-implement`.

## Governance

- Esta constituição prevalece sobre práticas informais e orienta todas as fases do Spec Kit (`specify`, `plan`, `tasks`, `implement`).
- Alterações nesta constituição exigem justificativa explícita, atualização da versão semântica abaixo e, quando envolverem mudança arquitetural relevante, registro correspondente em `docs/adr/`.
- Toda revisão de PR ou plano deve verificar conformidade com os princípios I–V e com os ADRs vigentes em `docs/adr/`.

**Version**: 1.0.0 | **Ratified**: 2026-11-30 | **Last Amended**: 2026-11-30
