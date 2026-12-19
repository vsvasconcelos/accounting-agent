# Architectural Decision Records (ADRs)

Este diretório armazena os **Architectural Decision Records (ADRs)** do projeto **AccountingAgent**, seguindo o formato [MADR](https://adr.github.io/madr/) integrado ao fluxo de **Spec-Driven Development** (GitHub Spec Kit).

## Como funciona

- **Antes de planejar (`speckit-plan`):** consulte os ADRs vigentes (`Aceito`) e rejeitados/substituídos para garantir alinhamento arquitetural.
- **Ao tomar uma decisão arquitetural relevante:** crie um novo arquivo numerado sequencialmente (`NNNN-titulo-curto.md`) a partir do [template](0000-template.md) e atualize a tabela abaixo.
- **Imutabilidade histórica:** decisões antigas não são apagadas; quando alteradas, crie um novo ADR e atualize o status do anterior para `Substituído por ADR-NNNN`.

## Status possíveis

| Status | Significado |
| :--- | :--- |
| `Proposto` | Em discussão / rascunho; ainda não rege implementações |
| `Aceito` | Decisão vigente que deve ser respeitada por specs, planos e código |
| `Rejeitado` | Alternativa avaliada e descartada (mantida para evitar retrabalho) |
| `Substituído` | Substituída por um ADR mais recente (`superseded-by`) |
| `Depreciado` | Não se aplica mais devido a mudança de contexto do projeto |

## Índice de ADRs

| ID | Título | Status | Data |
| :--- | :--- | :---: | :---: |
| [ADR-0001](0001-uso-de-adrs-e-spec-driven-development.md) | Adoção de ADRs em Markdown (MADR) integrados ao GitHub Spec Kit | `Aceito` | 2026-11-30 |
| [ADR-0002](0002-adocao-openrouter-via-langchain-openai.md) | Adoção do OpenRouter via LangChain (`ChatOpenAI`) e Harness Enxuto em Python | `Aceito` | 2026-12-19 |
| [ADR-0003](0003-persistencia-json-plano-de-contas-e-lancamentos.md) | Persistência em JSON Local do Plano de Contas Simplificado e dos Lançamentos | `Aceito` | 2026-12-19 |
