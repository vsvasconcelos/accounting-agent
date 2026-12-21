# Regras do Workspace — AccountingAgent

## Registro Contínuo de Histórico de Interações

Ao concluir cada interação relevante com o usuário neste projeto (dúvidas respondidas, decisões tomadas, arquivos criados/editados, comandos ou commits executados):

1. Atualize [docs/historico-interacoes.md](docs/historico-interacoes.md) acrescentando um resumo curto e objetivo na seção da data atual (`## YYYY-MM-DD`).
2. Inclua:
   - **Pedido / tema**;
   - **Decisões ou ações realizadas** (e arquivos principais alterados);
   - **Commit(s)**, quando houver.
3. **Nunca apague ou reescreva entradas anteriores** — apenas acrescente novas entradas em ordem cronológica (ou complemente a entrada do mesmo tema no mesmo dia).
4. Mantenha o texto em português, conciso e factual.

## Padrões de Código e Documentação

Ao criar ou editar código Python neste repositório (`src/` e `tests/`):

1. **Conformidade com PEP 8 (via `ruff`):**
   - Nomenclatura: `snake_case` para funções, métodos, variáveis e módulos; `PascalCase` para classes; `UPPER_SNAKE_CASE` para constantes.
   - Imports ordenados (biblioteca padrão → terceiros → pacote local `accounting_agent`) e largura máxima de **100 caracteres** por linha (`line-length = 100`).
2. **Docstrings PEP 257 no estilo Google (em português):**
   - Obrigatórias nas interfaces públicas (classes, funções públicas e *factories*).
   - Documentar `Args`, `Returns`, `Raises` (quando aplicável) e efeitos colaterais relevantes (chamadas de rede/LLM ou I/O em disco).
   - Manter cabeçalho curto de módulo (5–8 linhas) explicitando responsabilidade, fronteira (o que o módulo *não* faz) e referências por ID.
3. **Tipagem explícita Python 3.11+:**
   - Usar `from __future__ import annotations`, tipagem explícita em assinaturas públicas, **Pydantic v2** para modelos de domínio/configuração e **`Decimal`** para valores monetários.
4. **Comentários inline cirúrgicos (`# Por quê:` / `# Invariante:`):**
   - Reservar comentários inline apenas para regras não óbvias, invariantes de segurança/negócio e decisões de *Harness*.
   - **Nunca** comentar o óbvio linha a linha e **nunca** duplicar texto de `spec.md`, `plan.md` ou `docs/adr/` — apenas referenciar por ID (ex.: `ADR-0002`, `ADR-0003`, `FR-003`, `FR-008`, `Princípio VI`).
