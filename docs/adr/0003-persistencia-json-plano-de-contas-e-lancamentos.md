---
status: "Aceito"
date: 2026-12-19
decision-makers: ["@vsvasconcelos"]
supersedes: null
superseded-by: null
---

# ADR-0003: Persistência em JSON Local do Plano de Contas Simplificado e dos Lançamentos

## Contexto e Problema

A especificação do Ciclo 1 (`FR-003`, `FR-004` e clarificação `Q1`) proíbe embutir o plano de contas simplificado no prompt do LLM, exigindo que ele seja consultado dinamicamente via ferramenta (*function calling*) e reutilizado pela validação determinística de partidas dobradas. Além disso, os lançamentos aprovados precisam ser persistidos localmente sem exigir infraestrutura de banco de dados no Ciclo 1, suportando modo em memória para testes automatizados.

## Condutores da Decisão

- Fonte única de verdade (*Single Source of Truth*) entre a ferramenta de consulta (`consultar_plano_de_contas`) e o validador determinístico (`double_entry.py`).
- Desacoplamento entre dados contábeis e código-fonte/prompts.
- Zero dependências extras de runtime ou banco de dados no Ciclo 1 (YAGNI).
- Facilidade de inspeção humana, versionamento no Git e isolamento em testes `pytest`.

## Opções Consideradas

1. **Arquivo JSON versionado em `data/plano_de_contas.json` + lançamentos em `output/lancamentos.json` (com modo em memória para testes)** — nativo da biblioteca padrão Python (`json`), legível, tipável via Pydantic e fácil de auditar.
2. **Dicionário Python hardcoded no módulo de ferramentas** — acopla dados ao código-fonte e dificulta manutenção e auditoria.
3. **Banco de dados local (SQLite)** — adiciona migrações/esquemas desnecessários para 7 contas e lançamentos simples do Ciclo 1.
4. **YAML ou CSV** — YAML adicionaria dependência extra; CSV é menos adequado para lançamentos estruturados com metadados.

## Decisão Escolhida

Opção escolhida: **"Arquivo JSON versionado em `data/plano_de_contas.json` + lançamentos em `output/lancamentos.json` (com modo em memória para testes)"**, porque garante fonte única de verdade fora do prompt, legibilidade direta, zero dependências extras e compatibilidade imediata com testes determinísticos offline.

### Consequências

- **Positivas:**
  - Plano de contas auditável no repositório e consumido exclusivamente por `ChartOfAccountsRepository`.
  - Lançamentos registrados em `output/lancamentos.json` (ignorado pelo `.gitignore`) servem de evidência adicional sem poluir o Git.
  - Testes rodam em memória ou em `tmp_path` sem efeitos colaterais no workspace.
- **Negativas / Trade-offs:**
  - Não oferece concorrência transacional multiusuário (não exigida no Ciclo 1).
- **Neutras / Próximos passos:**
  - Em ciclos futuros (ex.: Ciclo 3 — Memória Persistente ou Ciclo 6 — API REST/Produção), esta decisão poderá ser substituída por um ADR adotando banco relacional ou serviço dedicado.

## Validação e Referências

- Modelo de dados: [`specs/001-cycle1-planning-execution/data-model.md`](../../specs/001-cycle1-planning-execution/data-model.md)
- Contratos de ferramentas: [`specs/001-cycle1-planning-execution/contracts/tools-and-cli.md`](../../specs/001-cycle1-planning-execution/contracts/tools-and-cli.md)
- Plano técnico: [`specs/001-cycle1-planning-execution/plan.md`](../../specs/001-cycle1-planning-execution/plan.md)
