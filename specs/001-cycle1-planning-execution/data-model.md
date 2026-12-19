# Data Model: Workflow Agentic de Planejamento e Execução (Ciclo 1 — AccountingAgent 0.4)

> **Sobre este documento:** Define as entidades de domínio, seus campos, restrições de validação determinística (partidas dobradas) e o diagrama de transições de estado do *agent loop*, servindo de contrato estrutural para os modelos em `src/accounting_agent/skills/models.py`.

**Feature**: `001-cycle1-planning-execution` | **Date**: 2026-12-19

Todas as entidades abaixo são modeladas com **Pydantic v2** e valores monetários com `Decimal` (precisão de 2 casas decimais), garantindo tipagem forte, serialização limpa para JSON/Markdown e validação determinística.

---

## 1. `Account` (Conta Contábil)

Representa uma conta do plano de contas simplificado carregado de `data/plano_de_contas.json`.

| Campo | Tipo | Restrições | Descrição |
| :--- | :--- | :--- | :--- |
| `codigo` | `str` | Obrigatório, padrão `^\d+\.\d+\.\d+$`, único | Código identificador da conta (ex.: `"4.1.2"`) |
| `nome` | `str` | Obrigatório, não vazio | Nome oficial da conta (ex.: `"Despesa com aluguel"`) |
| `grupo` | `Literal["Ativo", "Passivo", "Receita", "Despesa"]` | Obrigatório | Grupo contábil da conta |

**Regra de integridade:** o arquivo `data/plano_de_contas.json` deve conter exatamente as 7 contas definidas no enunciado do Ciclo 1 (`1.1.1`, `1.1.2`, `1.1.3`, `2.1.1`, `3.1.1`, `4.1.1`, `4.1.2`), sem códigos duplicados.

---

## 2. `PlanStep` e `ExecutionPlan` (Plano de Execução Explícito)

Representa a lista ordenada de etapas gerada pelo agente antes de invocar ferramentas.

### `PlanStep`
| Campo | Tipo | Restrições | Descrição |
| :--- | :--- | :--- | :--- |
| `ordem` | `int` | `>= 1`, sequencial | Número da etapa na lista ordenada |
| `acao` | `str` | Obrigatório, não vazio | Descrição objetiva da etapa a executar |
| `ferramenta_prevista` | `str \| None` | Opcional | Nome da ferramenta esperada (se aplicável) |

### `ExecutionPlan`
| Campo | Tipo | Restrições | Descrição |
| :--- | :--- | :--- | :--- |
| `operacao_resumo` | `str` | Obrigatório, não vazio | Resumo curto da operação recebida |
| `etapas` | `list[PlanStep]` | Mínimo 2 etapas, ordenadas | Lista ordenada de etapas antes da execução |
| `criterio_encerramento` | `str` | Obrigatório, não vazio | Condição explícita de conclusão do loop |

---

## 3. `AccountingEntryProposal` e `AccountingEntry` (Lançamento em Partidas Dobradas)

### `AccountingEntryProposal` (Entrada da ferramenta de validação/registro)
| Campo | Tipo | Restrições | Descrição |
| :--- | :--- | :--- | :--- |
| `conta_debito` | `str` | Obrigatório, não vazio | Código da conta debitada (ex.: `"4.1.2"`) |
| `conta_credito` | `str` | Obrigatório, não vazio | Código da conta creditada (ex.: `"1.1.2"`) |
| `valor_debito` | `Decimal` | `> 0`, 2 casas decimais | Valor lançado a débito |
| `valor_credito` | `Decimal` | `> 0`, 2 casas decimais | Valor lançado a crédito |
| `historico` | `str` | Obrigatório, não vazio | Descrição clara do fato contábil |
| `justificativa` | `str` | Obrigatório, não vazio | Justificativa curta da classificação contábil |

### `AccountingEntry` (Lançamento aprovado e persistido)
| Campo | Tipo | Restrições | Descrição |
| :--- | :--- | :--- | :--- |
| `id` | `str` | UUID / identificador único | Identificador do lançamento registrado |
| `timestamp` | `datetime` | ISO-8601 UTC/local | Data e hora do registro |
| `operacao_original` | `str` | Obrigatório | Texto livre original submetido pelo usuário |
| `conta_debito` | `Account` | Conta existente no plano | Objeto completo da conta debitada (`codigo`, `nome`, `grupo`) |
| `conta_credito` | `Account` | Conta existente no plano | Objeto completo da conta creditada (`codigo`, `nome`, `grupo`) |
| `valor` | `Decimal` | `> 0`, 2 casas decimais | Valor validado (`valor_debito == valor_credito`) |
| `historico` | `str` | Não vazio | Histórico do lançamento |
| `justificativa` | `str` | Não vazio | Justificativa curta |
| `validado_deterministicamente` | `bool` | Sempre `True` quando persistido | Confirmação explícita da validação em código |

---

## 4. `ValidationResult` (Resultado da Validação Determinística)

| Campo | Tipo | Restrições | Descrição |
| :--- | :--- | :--- | :--- |
| `valido` | `bool` | Obrigatório | `True` apenas se todas as regras determinísticas passarem |
| `erros` | `list[str]` | Lista vazia se `valido == True` | Mensagens objetivas das violações encontradas |

**Regras determinísticas verificadas (FR-008):**
1. `valor_debito > 0` e `valor_credito > 0`;
2. `valor_debito == valor_credito` (partidas dobradas equilibradas);
3. `conta_debito` existe no plano de contas carregado de `data/plano_de_contas.json`;
4. `conta_credito` existe no plano de contas carregado de `data/plano_de_contas.json`;
5. `conta_debito != conta_credito`;
6. `historico.strip()` e `justificativa.strip()` não vazios.

---

## 5. `ToolCallRecord` e `ExecutionTrace` (Registro de Execução / Evidência)

### `ToolCallRecord`
| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `iteracao` | `int` | Número da iteração do *agent loop* (`1..max_iterations`) |
| `timestamp` | `datetime` | Momento da chamada |
| `ferramenta` | `str` | Nome da ferramenta invocada |
| `argumentos` | `dict[str, Any]` | Parâmetros sanitizados enviados pelo LLM |
| `status` | `Literal["sucesso", "erro_validacao", "erro_tecnico"]` | Classificação determinística do retorno |
| `resultado` | `str` | Resposta retornada ao agente (ou mensagem de erro sanitizada) |

### `ExecutionTrace` (Resultado consolidado do workflow)
| Campo | Tipo | Descrição |
| :--- | :--- | :--- |
| `run_id` | `str` | Identificador da execução |
| `started_at` / `finished_at` | `datetime` | Início e término da execução |
| `operacao_entrada` | `str` | Texto livre informado pelo usuário |
| `modelo` | `str` | Identificador do modelo configurado (`OPENROUTER_MODEL`) |
| `plano` | `ExecutionPlan \| None` | Plano explícito gerado antes da ação |
| `iteracoes_executadas` | `int` | Total de iterações consumidas (`<= max_iterations`) |
| `max_iteracoes` | `int` | Limite configurado (padrão `8`) |
| `chamadas_ferramentas` | `list[ToolCallRecord]` | Histórico cronológico de chamadas de ferramentas |
| `status_final` | `Literal["sucesso", "erro_validacao", "erro_ferramenta", "limite_iteracoes", "entrada_invalida", "erro_configuracao"]` | Estado terminal explícito |
| `lancamento` | `AccountingEntry \| None` | Preenchido apenas quando `status_final == "sucesso"` |
| `mensagem_final` | `str` | Resumo final ou motivo claro do encerramento |
| `arquivo_evidencia` | `str \| None` | Caminho do arquivo Markdown de evidência gravado em disco |

---

## 6. Transições de Estado do Agent Loop

```text
[ENTRADA]
   │
   ├─(vazia/inválida)──▶ [ENCERRADO: entrada_invalida]
   │
   ▼
[PLANEJAMENTO] ──(gera ExecutionPlan e registra no log)──▶ [LOOP: iteracao = 1..max_iteracoes]
                                                               │
                 ┌─────────────────────────────────────────────┘
                 ▼
         [CHAMADA AO LLM (com tools)]
                 │
                 ├─(sem tool_calls e sem lançamento validado)──▶ [ENCERRADO: mensagem clara (ex.: conta inexistente/dados faltantes)]
                 │
                 ├─(tool_call: consultar_plano_de_contas)
                 │     ├─ sucesso ──▶ registra ToolCallRecord ──▶ próxima iteração
                 │     └─ erro técnico ──▶ 1 retry ──▶ se persistir: [ENCERRADO: erro_ferramenta]
                 │
                 ├─(tool_call: registrar_lancamento_contabil)
                 │     ├─ validação OK + persistido ──▶ [ENCERRADO: sucesso]
                 │     ├─ erro_validacao (tentativas <= 2) ──▶ devolve erro ao LLM para ajustar ──▶ próxima iteração
                 │     ├─ erro_validacao (tentativas > 2) ──▶ [ENCERRADO: erro_validacao]
                 │     └─ erro técnico ──▶ 1 retry ──▶ se persistir: [ENCERRADO: erro_ferramenta]
                 │
                 └─(iteracao == max_iteracoes sem sucesso)──▶ [ENCERRADO: limite_iteracoes]
```
