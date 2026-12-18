# AccountingAgent Constitution

> **Sobre este documento:** A *Constitution* define os princípios e regras inegociáveis do projeto no Spec-Driven Development (SDD). Ela funciona como contrato-base para humanos e agentes de IA, garantindo que especificações, planos, tarefas e implementações permaneçam alinhados ao domínio e às decisões arquiteturais vigentes. É criada no início do projeto (via `/speckit-constitution`) e alterada apenas de forma versionada e justificada.

## Core Principles

### I. Arquitetura Neuro-Simbólica, Partidas Dobradas & Harness-First

O **AccountingAgent** combina raciocínio probabilístico (LLMs) com regras determinísticas de domínio fiscal e contábil brasileiro. Tudo o que não exige raciocínio do agente **DEVE** ser resolvido por funções determinísticas em código — cálculos tributários, validações estruturais e regras legais conhecidas nunca podem ser delegados exclusivamente à geração livre do LLM. Não use um agente quando uma função determinísticaresolve o problema!

- Todo lançamento contábil proposto ou registrado **DEVE** seguir o método das **partidas dobradas**, contendo obrigatoriamente: **débito**, **crédito**, **valor**, **histórico** e **justificativa curta**.
- Validações determinísticas em código **DEVEM** verificar, no mínimo, que o total de débitos é igual ao total de créditos e que todas as contas informadas existem no plano de contas vigente antes de aceitar ou registrar qualquer lançamento.
- Todo fluxo agêntico **DEVE** operar sob um *Harness* com observabilidade, limites operacionais explícitos e guardrails de segurança.

### II. Human-in-the-Loop (HITL) & Auditabilidade (NON-NEGOTIABLE)

Rotinas fiscais e contábeis exigem rastreabilidade completa de ponta a ponta.

- Toda proposta de lançamento ou classificação gerada pelo agente **DEVE** incluir saída estruturada, justificativa explícita, evidências de origem e grau de confiança.
- A execução do agente **DEVE** produzir logs claros e auditáveis contendo: o plano gerado, cada chamada de ferramenta (com parâmetros, resultados e eventuais erros) e o resultado final.
- Ações de impacto contábil ou fiscal **DEVEM** respeitar checkpoints de aprovação humana (*Human-in-the-Loop*) com trilha de auditoria preservada.

### III. Fluxo de Maturidade em 6 Etapas & Modularidade

O sistema evolui de forma incremental seguindo as 6 etapas — **Receber → Interpretar → Propor → Validar → Aprovar → Operar** — com responsabilidades isoladas nos pacotes de `src/accounting_agent/`:

- `llm/`: clientes, provedores e abstrações de modelos de linguagem;
- `agents/`: loops de decisão, planejamento e orquestração;
- `tools/`: ferramentas determinísticas executáveis (extração, cálculos, consultas, validações e registros);
- `skills/`: capacidades modulares e fluxos especializados de domínio contábil;
- `config.py`: carregamento e validação centralizada de configurações.

### IV. Qualidade, Testes, Execução Real & Engenharia de Repositório

- **Execução real obrigatória:** fluxos do agente **DEVEM** executar com LLM real e ferramentas executáveis reais; respostas fixas no código (*hardcoded*) ou mockups mascarando execução do agente são **PROIBIDOS** em código de produção/demonstração.
- **Stack e dependências:** Python **3.11+** gerenciado via `pyproject.toml`, adotando **LangChain** como framework base de orquestração/ferramentas quando aplicável.
- **Testes automatizados:** funcionalidades novas e correções **DEVEM** incluir testes em `tests/` executáveis com `pytest`.
- **Segredos e configuração:** credenciais e chaves de API **NUNCA** podem ser versionadas; **DEVEM** ser carregadas apenas via variáveis de ambiente, com `.env` listado no `.gitignore` e variáveis documentadas em `.env.example`.
- **Documentação, versionamento e licença:** manter `README.md` atualizado com instruções claras de execução, experimentos de limites dos modelos documentados em `docs/`, commits frequentes, tags semânticas de versão por marco (como `v0.4`) e distribuição sob licença **MIT**.

### V. Governança por Architectural Decision Records (ADRs)

Decisões arquiteturais significativas são registradas em `docs/adr/` no formato **MADR** (`docs/adr/0000-template.md`), indexadas em `docs/adr/README.md` e operadas pela skill `.agents/skills/adr/SKILL.md`:

- **Antes de planejar (`speckit-plan`):** o agente **DEVE** consultar os ADRs vigentes (`Aceito`) e descartados (`Rejeitado`/`Substituído`) em `docs/adr/` para garantir alinhamento.
- **Após planejar:** todo `plan.md` **DEVE** ser verificado contra os ADRs vigentes; qualquer conflito exige revisão do plano ou proposição explícita de um novo ADR que marque o anterior como `Substituído`.
- **Imutabilidade:** ADRs antigos nunca são apagados — apenas atualizados em status (`Substituído` ou `Depreciado`).

### VI. Planejamento Explícito, Agent Loop Resiliente & Function Calling (NON-NEGOTIABLE)

- **Planejamento explícito antes da ação:** antes de executar ferramentas ou propor lançamentos, o agente **DEVE** gerar um plano explícito em forma de **lista ordenada de etapas** e registrá-lo no log.
- **Agent loop controlado:** a execução **DEVE** ocorrer em um *agent loop* com **critério explícito de encerramento** e **limite máximo de iterações** configurável.
- **Resiliência a falhas:** diante de falhas de ferramentas, entradas inconsistentes ou dados inválidos, o agente **DEVE** tratar o erro de forma resiliente — ajustando o plano, tentando novamente dentro do limite de iterações ou encerrando com uma mensagem clara de erro, **sem travar e sem inventar resultado**.
- **Ferramentas via *function calling*:** consultas a planos de contas e dados externos, bem como o registro e a validação de operações, **DEVEM** ser realizados exclusivamente via ferramentas invocadas por *function calling*. É **PROIBIDO** embutir planos de contas inteiros diretamente no prompt do LLM.

## Restrições Técnicas e de Segurança

- **Domínio:** conformidade fiscal e contábil brasileira (incluindo transição da Reforma Tributária).
- **Segurança:** validação rigorosa de entradas externas (PDFs, XMLs, imagens/OCR), prevenção contra *prompt injection* em documentos fiscais e proteção de dados sensíveis em logs.
- **Simplicidade (YAGNI):** introduzir dependências externas apenas quando justificadas; evitar runtimes adicionais desnecessários fora do ecossistema Python.
- **Separação de escopo:** detalhes específicos de exercícios, cenários de teste, planos de contas de exemplo ou roteiros de relatórios **NÃO** pertencem a esta constituição e **DEVEM** residir nas especificações (`specs/`) e planos do respectivo ciclo.

## Fluxo de Desenvolvimento (Spec-Driven Development)

1. Especificar a feature com `speckit-specify` (e refinar com `speckit-clarify` quando houver ambiguidades).
2. Consultar `docs/adr/` e planejar com `speckit-plan`, validando conformidade com esta constituição e com os ADRs vigentes.
3. Registrar novas decisões arquiteturais relevantes em `docs/adr/` (via skill `adr`).
4. Quebrar em tarefas com `speckit-tasks`, validar consistência com `speckit-analyze` e implementar com `speckit-implement`.

## Governance

- Esta constituição prevalece sobre práticas informais e orienta todas as fases do Spec Kit (`specify`, `plan`, `tasks`, `implement`).
- Alterações nesta constituição exigem justificativa explícita, incremento de versão semântica (`MAJOR` para remoções/redefinições incompatíveis, `MINOR` para novos princípios ou expansões relevantes, `PATCH` para ajustes editoriais), atualização de `Last Amended` e, quando envolverem mudança arquitetural relevante, registro correspondente em `docs/adr/`.
- Toda revisão de PR, especificação ou plano **DEVE** verificar conformidade com os Princípios I–VI e com os ADRs vigentes em `docs/adr/`.

**Version**: 1.1.0 | **Ratified**: 2026-11-30 | **Last Amended**: 2026-12-17
