---
status: "Aceito"
date: 2026-11-30
decision-makers: ["@vsvasconcelos"]
supersedes: null
superseded-by: null
---

# ADR-0001: Adoção de ADRs em Markdown (MADR) integrados ao GitHub Spec Kit

## Contexto e Problema

O **AccountingAgent** evolui ao longo de 6 ciclos (24 semanas) combinando LLMs, regras determinísticas fiscais/contábeis, RAG, multiagentes, guardrails e produção. Precisamos registrar decisões arquiteturais de forma durável no repositório e garantir que o fluxo de **Spec-Driven Development** (GitHub Spec Kit) consulte e respeite essas decisões durante planejamento e implementação.

Extensões externas de ADR para o Spec Kit (como `adrkit`) dependem de Node.js/npm e impõem travas estritas de versão do Spec Kit (`<1.2.0`), incompatíveis com a versão `1.4.5` instalada neste projeto.

## Condutores da Decisão

- Manter a stack enxuta e centrada em **Python 3.11+** sem exigir Node.js apenas para documentação arquitetural.
- Evitar acoplamento frágil a travas de versão de extensões de terceiros do Spec Kit.
- Garantir que agentes de IA (Antigravity / Spec Kit) consultem e validem decisões automaticamente.
- Manter histórico legível, versionado em Git e auditável por humanos.

## Opções Consideradas

1. **Instalar extensão externa `adrkit` via `--dev` (modificando o manifesto)** — adiciona dependência de Node.js (`@adrkit/cli`) e requer manutenção manual de compatibilidade a cada atualização do Spec Kit.
2. **ADRs nativos em `docs/adr/` (formato MADR) + Constituição do Spec Kit + skill dedicada em `.agents/skills/adr/`** — zero dependências externas, 100% versionado em Git, integrado diretamente ao Antigravity e às regras da constituição.
3. **Anotações soltas no `README.md` ou `docs/` sem estrutura formal** — dificulta rastreabilidade, status e verificação automatizada por agentes.

## Decisão Escolhida

Opção escolhida: **"ADRs nativos em `docs/adr/` (formato MADR) + Constituição do Spec Kit + skill dedicada em `.agents/skills/adr/`"**, porque entrega toda a governança arquitetural necessária com zero dependências extras e total compatibilidade com o Antigravity e o Spec Kit 1.4.5+.

### Consequências

- **Positivas:**
  - Nenhuma dependência adicional de runtime (sem Node.js/npm).
  - Imune a quebras por atualização de versão do `specify-cli`.
  - Agentes consultam `docs/adr/` diretamente via constituição e skill `adr`.
- **Negativas / Trade-offs:**
  - Não utiliza avaliador binário externo de conformidade; a validação é feita pelo agente seguindo a skill `adr` e revisão humana.
- **Neutras / Próximos passos:**
  - Manter o índice em `docs/adr/README.md` atualizado sempre que um novo ADR for criado ou alterado.

## Validação e Referências

- Template base: [`docs/adr/0000-template.md`](0000-template.md)
- Skill do agente: [`.agents/skills/adr/SKILL.md`](../../.agents/skills/adr/SKILL.md)
- Constituição do projeto: [`.specify/memory/constitution.md`](../../.specify/memory/constitution.md)
