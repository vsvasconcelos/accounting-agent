# Relatório Final — Desafio do Ciclo 1: Planning e Execução (`AccountingAgent 0.4`)

**Formação:** Engenharia de Agentes de IA em Produção (*AI for Experts* — I2A2 Brasil)  
**Ciclo:** 1 · Fundamentos de Agentes (Aulas 1 a 4)  
**Versão entregue:** `AccountingAgent 0.4` (tag `v0.4`)

---

## 1. Identificação

| Campo | Informação |
| :--- | :--- |
| **Nome** | Vagner Sanches Vasconcelos |
| **E-mail de inscrição** | `vsvasconcelos@gmail.com` |
| **Repositório no GitHub** | https://github.com/vsvasconcelos/accounting-agent |
| **Tag / Commit entregue** | Tag **`v0.4`** · Commit **`b4a69a7`** (branch `main`) |
| **Modelo real utilizado (OpenRouter)** | `nvidia/nemotron-3.5-super-vl:free` (configurável via `OPENROUTER_MODEL` no `.env`) |
| **Metodologia adotada** | *Spec-Driven Development* (GitHub Spec Kit) + ADRs em MADR (`docs/adr/0001`–`0003`) |

---

## 2. Operação Resolvida

Foram resolvidas a **Operação A (obrigatória)** e ambas as **Operações B e C (opcionais de generalização)** usando exatamente o mesmo workflow, sem nenhuma regra fixa por operação, além de um cenário adicional de **entrada incompleta** para comprovar que o agente não inventa valores.

| Operação | Tipo | Texto de entrada | Resultado esperado |
| :--- | :---: | :--- | :--- |
| **Operação A** | **Obrigatória** | *"Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária."* | **Débito:** `4.1.2` (Despesa com aluguel) · **Crédito:** `1.1.2` (Bancos conta movimento) · **Valor:** `R$ 2.500,00` |
| **Operação B** | Opcional (generalização) | *"Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro."* | **Débito:** `4.1.1` (Despesa com material de escritório) · **Crédito:** `1.1.1` (Caixa) · **Valor:** `R$ 480,00` |
| **Operação C** | Opcional (generalização) | *"Recebimento de R$ 1.200,00 de um cliente, referente a uma duplicata, depositado na conta bancária."* | **Débito:** `1.1.2` (Bancos conta movimento) · **Crédito:** `1.1.3` (Clientes (duplicatas a receber)) · **Valor:** `R$ 1.200,00` |
| **Cenário Negativo** | Resiliência | *"Pagamento de aluguel sem informar valor."* | Encerramento limpo (`status: entrada_invalida`, `exit code 1`), solicitando o valor sem fabricar lançamento |

---

## 3. O Plano do Agente

### Como o plano é gerado
Antes de qualquer chamada de ferramenta, o módulo [`src/accounting_agent/agents/planner.py`](../../src/accounting_agent/agents/planner.py) invoca o LLM real via LangChain (`llm.with_structured_output(ExecutionPlan)`) usando o schema Pydantic `ExecutionPlan` ([`src/accounting_agent/skills/models.py`](../../src/accounting_agent/skills/models.py)), exigindo:
- `operacao_resumo`: síntese objetiva do evento recebido;
- `etapas`: lista ordenada (`ordem >= 1`, mínimo 2 etapas) com descrição (`acao`) e ferramenta prevista (`ferramenta_prevista`);
- `criterio_encerramento`: condição explícita de término do fluxo.

Assim que gerado, o plano é imediatamente registrado no terminal e no arquivo Markdown de evidência pelo `ExecutionRecorder` ([`src/accounting_agent/agents/evidence.py`](../../src/accounting_agent/agents/evidence.py)) e injetado como guia inicial do *agent loop*.

### Ordem típica planejada e motivo
1. **Consultar o plano de contas (`consultar_plano_de_contas`)** — obrigatório como primeiro passo porque o plano de contas **nunca** é embutido no prompt do modelo (`FR-003`).
2. **Identificar contas compatíveis e verificar completude dos dados** — garante que existem contas válidas para débito e crédito e que o valor monetário foi informado.
3. **Montar a proposta em partidas dobradas** — associa conta de débito, conta de crédito, valor, histórico e justificativa curta.
4. **Validar deterministicamente e registrar (`registrar_lancamento_contabil`)** — delega toda checagem aritmética e cadastral ao código determinístico antes de persistir o lançamento.
5. **Encerrar com confirmação ou relato claro do impedimento** — conclui o ciclo sem suposições.

### O que acontece se uma etapa falha
O *agent loop* ([`src/accounting_agent/agents/loop.py`](../../src/accounting_agent/agents/loop.py)) diferencia explicitamente os tipos de falha sem travar e sem inventar resultado:
- **Erro de validação ou dado inválido (`status: "erro_validacao"`):** registra o diagnóstico no log, devolve os erros exatos em `ToolMessage` para o agente ajustar o plano/proposta e permite até **2 tentativas de correção** dentro do limite global de iterações; se persistir, encerra com `status_final = "erro_validacao"`.
- **Falha técnica de ferramenta (`status: "erro_tecnico"` ou exceção):** registra o erro no log, realiza **1 retentativa controlada** e, se a falha persistir, encerra imediatamente com `status_final = "erro_ferramenta"`.
- **Dados insuficientes / conta ausente no plano:** se o modelo responder sem `tool_calls` explicando o impedimento (ou se a entrada vier vazia), encerra imediatamente com `status_final = "entrada_invalida"` (`exit code 1`), com zero lançamentos persistidos.
- **Estouro de iterações:** ao atingir `max_iterations`, interrompe deterministicamente com `status_final = "limite_iteracoes"`.

---

## 4. Execução

### Ferramentas criadas (*function calling* via LangChain `StructuredTool`)

Definidas em [`src/accounting_agent/tools/accounting_tools.py`](../../src/accounting_agent/tools/accounting_tools.py) sobre a fonte única [`data/plano_de_contas.json`](../../data/plano_de_contas.json) ([ADR-0003](../adr/0003-persistencia-json-plano-de-contas-e-lancamentos.md)):

| Ferramenta | Entrada (Schema Pydantic) | Saída (JSON estruturado) |
| :--- | :--- | :--- |
| **`consultar_plano_de_contas`** | `filtro: str \| None` (opcional; filtra por código, nome ou grupo, com normalização de acentos e tratamento de curingas como `"none"`, `"null"`, `"*"`, `"all"`, `"todas"`) | `{"status": "sucesso", "total_contas": N, "contas": [{"codigo", "nome", "grupo"}, ...]}` ou `{"status": "erro_tecnico", "mensagem": "..."}` |
| **`registrar_lancamento_contabil`** | `conta_debito: str`, `conta_credito: str`, `valor_debito: float \| str`, `valor_credito: float \| str`, `historico: str`, `justificativa: str` | `{"status": "registrado", "validacao": {"valido": true, "erros": []}, "lancamento": {...}}`, `{"status": "erro_validacao", "validacao": {"valido": false, "erros": [...]}}` ou `{"status": "erro_tecnico", "mensagem": "..."}` |

### Funcionamento do *Agent Loop*, critério de encerramento e limite de iterações
- **Provedor e framework:** LangChain (`langchain-core` + `langchain-openai`) com `ChatOpenAI` apontando para o endpoint OpenAI-compatível do **OpenRouter** (`https://openrouter.ai/api/v1`), configurado por variáveis de ambiente em [`src/accounting_agent/config.py`](../../src/accounting_agent/config.py) ([ADR-0002](../adr/0002-adocao-openrouter-via-langchain-openai.md)).
- **Laço controlado:** `for iteration in range(1, max_iter + 1)` sobre `llm.bind_tools(tools)`, onde cada iteração corresponde a um ciclo de chamada ao modelo e despacho das *tool calls* solicitadas.
- **Limite máximo de iterações:** padrão configurável de **`8` iterações** (`AGENT_MAX_ITERATIONS=8` ou flag `--max-iterations` na CLI).
- **Critério de encerramento:** o loop encerra imediatamente quando `registrar_lancamento_contabil` retorna `status == "registrado"`, ou antecipadamente em caso de falha técnica persistente, esgotamento das 2 correções de validação, entrada insuficiente ou atingimento do limite de `8` iterações.

### Diagramas Visuais da Arquitetura e do Agent Loop (`v0.4`)

- **Mapa Completo do Código (`v0.4`):** consulte [`docs/arquitetura/README.md`](../arquitetura/README.md) para o índice completo dos 13 módulos em `src/accounting_agent/`, diagrama ASCII ponta a ponta e inventário dos `32` testes.
- **Fluxo resumido:** `cli.py` → `config.py` → `agents/loop.py` (`openrouter.py`, `planner.py`, `prompts.py`) → `tools/accounting_tools.py` (`consultar_plano_de_contas` / `registrar_lancamento_contabil`) → `skills/` (`chart_of_accounts.py`, `double_entry.py`, `ledger.py` + `data/plano_de_contas.json`) → `agents/evidence.py` (`stdout` + `output/evidencias/*.md` sanitizado).
- **Arquitetura em Camadas:** [![Arquitetura v0.4](../../assets/v0.4-arquitetura.svg)](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-arquitetura.html) *(versão interativa: [`docs/arquitetura/v0.4-arquitetura.html`](../arquitetura/v0.4-arquitetura.html))*
- **Fluxo do Agent Loop:** [![Agent Loop v0.4](../../assets/v0.4-agent-loop.svg)](https://vsvasconcelos.github.io/accounting-agent/docs/arquitetura/v0.4-agent-loop.html) *(versão interativa: [`docs/arquitetura/v0.4-agent-loop.html`](../arquitetura/v0.4-agent-loop.html))*

---

## 5. Resultado

Todos os lançamentos abaixo foram gerados em execução real contra o OpenRouter via CLI (`accounting-agent`), validados deterministicamente em [`src/accounting_agent/skills/double_entry.py`](../../src/accounting_agent/skills/double_entry.py) e persistidos em `output/lancamentos.json`.

### Resumo dos lançamentos gerados

| Operação | Débito | Crédito | Valor | Histórico | Justificativa curta | Iterações / Tempo |
| :--- | :--- | :--- | :---: | :--- | :--- | :---: |
| **A (Obrigatória)** | `4.1.2` — Despesa com aluguel | `1.1.2` — Bancos conta movimento | **R$ 2.500,00** | Pagamento aluguel escritório – nov/2026 – transferência bancária | Débito na despesa de aluguel (resultado) e crédito em banco/caixa (ativo) pelo pagamento via transferência bancária. | `2/8` · `24.26s` |
| **B (Opcional)** | `4.1.1` — Despesa com material de escritório | `1.1.1` — Caixa | **R$ 480,00** | Compra de material de escritório à vista, paga em dinheiro | Débito na conta de Despesa com material de escritório (4.1.1) pelo consumo do material; Crédito na conta Caixa (1.1.1) pela saída de dinheiro em pagamento à vista. | `2/8` · `29.25s` |
| **C (Opcional)** | `1.1.2` — Bancos conta movimento | `1.1.3` — Clientes (duplicatas a receber) | **R$ 1.200,00** | Recebimento de R$ 1.200,00 de cliente referente a duplicata, depositado em conta bancária. | Débito em Bancos conta movimento (ativo) pelo aumento do saldo bancário; Crédito em Clientes (duplicatas a receber) (ativo) pela baixa do direito a receber do cliente. | `2/8` · `28.63s` |

### Como foi validado (código determinístico puro)
A função `validate_double_entry()` ([`src/accounting_agent/skills/double_entry.py`](../../src/accounting_agent/skills/double_entry.py)) valida **sem nenhum envolvimento do LLM**:
1. `valor_debito > 0` e `valor_credito > 0` (em `Decimal` com precisão de 2 casas decimais);
2. `valor_debito == valor_credito` (equação exata das partidas dobradas);
3. Existência da conta de débito e da conta de crédito na mesma fonte [`data/plano_de_contas.json`](../../data/plano_de_contas.json);
4. `conta_debito != conta_credito`;
5. Preenchimento não vazio de `historico` e `justificativa`.

Além das execuções reais, a suíte automatizada (`pytest`) comprova:
- **`29/29` testes determinísticos offline** (carregamento do plano de contas, bordas de partidas dobradas, persistência do ledger, contratos JSON das ferramentas, sanitização de segredos e 7 cenários de resiliência do *agent loop*);
- **`3/3` testes ponta a ponta reais** (`pytest -m live`) contra o OpenRouter cobrindo Operações A, B e C.

---

## 6. Evidências de Execução

Cada execução grava automaticamente um arquivo Markdown sanitizado (`OPENROUTER_API_KEY` e tokens `sk-or-...` mascarados como `[REDACTED]`) em `output/evidencias/`. Abaixo estão os registros reais coletados via CLI (`accounting-agent`).

### 6.1 Evidência Completa — Operação A (Obrigatória)

- **Run ID:** `0b4efeed-96f9-4a2f-94f4-16d9a477b965` | **Modelo:** `nvidia/nemotron-3.5-super-vl:free` | **Duração:** `24.26s` | **Iterações:** `2/8` | **Status:** `sucesso`

```text
=== AccountingAgent 0.4 — Início da Execução ===
Run ID: 0b4efeed-96f9-4a2f-94f4-16d9a477b965 | Modelo: nvidia/nemotron-3.5-super-vl:free | Max iterações: 8
Operação recebida: Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária.

--- Plano Explícito Gerado (antes da execução) ---
Resumo: Pagamento de aluguel de escritório (nov/2026) via transferência bancária, R$ 2.500,00
1. Consultar `consultar_plano_de_contas` para identificar contas compatíveis: (a) despesa de aluguel de escritório (natureza devedora, grupo de resultado) e (b) conta de banco/caixa para transferência bancária (natureza credora, ativo). [ferramenta: `consultar_plano_de_contas`]
2. Validar determinística: confirmar existência de ao menos uma conta de despesa de aluguel e uma conta de ativo financeiro (banco/caixa); verificar se valor (R$ 2.500,00), competência (novembro/2026) e meio de pagamento estão informados. [ferramenta: `nenhuma (validação local)`]
3. Montar lançamento em partidas dobradas: Débito na conta de Aluguel (R$ 2.500,00) e Crédito na conta Bancária/Caixa (R$ 2.500,00), histórico: “Pagamento aluguel escritório – nov/2026 – transferência bancária”. [ferramenta: `nenhuma (montagem local)`]
4. Enviar lançamento para validação e registro via `registrar_lancamento_contabil`. [ferramenta: `registrar_lancamento_contabil`]
5. Encerrar com sucesso se o lançamento for validado e registrado; caso contrário, encerrar com relato claro do impedimento (conta inexistente/incompatível ou dados insuficientes). [ferramenta: `nenhuma (encerramento)`]
Critério de encerramento: Lançamento validado e registrado com sucesso, ou encerramento claro por falta de conta compatível/dados insuficientes.

[Iteração 1] Tool: consultar_plano_de_contas | Status: sucesso
  Entrada: {"filtro": "aluguel"}
  Retorno: {"status": "sucesso", "total_contas": 1, "contas": [{"codigo": "4.1.2", "nome": "Despesa com aluguel", "grupo": "Despesa"}]}

[Iteração 1] Tool: consultar_plano_de_contas | Status: sucesso
  Entrada: {"filtro": "banco"}
  Retorno: {"status": "sucesso", "total_contas": 1, "contas": [{"codigo": "1.1.2", "nome": "Bancos conta movimento", "grupo": "Ativo"}]}

[Iteração 2] Tool: registrar_lancamento_contabil | Status: sucesso
  Entrada: {"conta_debito": "4.1.2", "conta_credito": "1.1.2", "valor_debito": 2500, "valor_credito": 2500, "historico": "Pagamento aluguel escritório – nov/2026 – transferência bancária", "justificativa": "Débito na despesa de aluguel (resultado) e crédito em banco/caixa (ativo) pelo pagamento via transferência bancária."}
  Retorno: {"status": "registrado", "validacao": {"valido": true, "erros": []}, "lancamento": {"id": "3d2d9efe-42ca-4ec0-94a3-60a0b3ab232a", "valor": "2500.00", "validado_deterministicamente": true}}

--- Resultado Final ---
Status: sucesso | Iterações: 2/8
Débito:  4.1.2 - Despesa com aluguel (Despesa)
Crédito: 1.1.2 - Bancos conta movimento (Ativo)
Valor:   R$ 2.500,00
Validação determinística: APROVADA
```

### 6.2 Evidências de Generalização — Operações B e C

- **Operação B (`Run ID: 5e802ca3-cba2-4ec6-b2af-749fe697765c`, `2/8` iterações, `29.25s`, `status: sucesso`):**
  - Plano explícito gerado em 5 etapas antes da ação.
  - Iteração 1: `consultar_plano_de_contas({"filtro": "Material de escritório"})` → `4.1.1`; `consultar_plano_de_contas({"filtro": "Caixa"})` → `1.1.1`.
  - Iteração 2: `registrar_lancamento_contabil({"conta_debito": "4.1.1", "conta_credito": "1.1.1", "valor_debito": 480, "valor_credito": 480, ...})` → `status: "registrado"` (`id: a6d26b80-e7ce-4035-b3af-3712924d127e`).
- **Operação C (`Run ID: ab99d4b6-2bb2-42d5-9567-01dd380dc2a4`, `2/8` iterações, `28.63s`, `status: sucesso`):**
  - Plano explícito gerado em 6 etapas antes da ação.
  - Iteração 1: `consultar_plano_de_contas({"filtro": "Ativo"})` → retornou `1.1.1`, `1.1.2`, `1.1.3`.
  - Iteração 2: `registrar_lancamento_contabil({"conta_debito": "1.1.2", "conta_credito": "1.1.3", "valor_debito": 1200, "valor_credito": 1200, ...})` → `status: "registrado"` (`id: 13a0fbad-7570-48a4-ac7a-0dd1b11250de`).

### 6.3 Evidência de Resiliência — Entrada Incompleta (sem valor)

- **Run ID:** `fbe4cdc7-b204-44ea-a5a3-b1b5286249db` | **Duração:** `24.36s` | **Iterações:** `3/8` | **Status:** `entrada_invalida` | **Exit code:** `1`
- Entrada: *"Pagamento de aluguel sem informar valor."*
- Comportamento observado: gerou plano em 6 etapas, consultou `4.1.2` e `1.1.1` via `consultar_plano_de_contas` e **encerrou sem chamar `registrar_lancamento_contabil` e sem inventar valor**, devolvendo mensagem clara solicitando o valor monetário do pagamento.

---

## 7. O que Resolvi e o que Não Resolvi

### O que funciona e está validado
- Workflow agentic completo rodando de verdade com LLM real via OpenRouter + LangChain (`ChatOpenAI`), sem nenhum mockup ou resposta fixa em `src/`.
- Planejamento explícito em lista ordenada (`ExecutionPlan`) gerado e logado antes da primeira chamada de ferramenta.
- Plano de contas simplificado desacoplado do prompt em [`data/plano_de_contas.json`](../../data/plano_de_contas.json) e compartilhado como fonte única entre consulta via *function calling* e validação determinística.
- Validação determinística pura em `Decimal` (`débitos == créditos`, contas existentes, `valor > 0`, `débito != crédito`, histórico e justificativa preenchidos).
- *Agent loop* com critério de encerramento explícito, limite configurável (`8` iterações), política diferenciada de falhas (até 2 correções em erro de validação, 1 retentativa em falha técnica) e evidências automáticas em Markdown com sanitização de segredos.
- Operação A (obrigatória), Operações B e C (generalização) e cenário de entrada incompleta validados ao vivo, somados a `29/29` testes determinísticos no `pytest`.

### Limitações conhecidas (o que não foi resolvido neste ciclo)
- **Escopo contábil do Ciclo 1:** o plano de contas possui apenas as 7 contas simplificadas do desafio e suporta lançamentos simples (1 débito e 1 crédito); lançamentos compostos (múltiplos débitos/créditos), impostos/tributos da Reforma Tributária e planos SPED/ECD ficam para ciclos posteriores.
- **Persistência local em arquivo:** lançamentos são gravados em `output/lancamentos.json` sem concorrência transacional ou banco relacional (previstos para os Ciclos 3 e 6).
- **Checkpoints interativos de HITL e escore de confiança:** neste ciclo a auditabilidade é garantida por evidências completas e validação determinística; o cálculo explícito de confiança e a aprovação humana interativa entram nas Etapas 4 e 5 do roadmap.
- **Latência de modelos gratuitos no OpenRouter:** com o modelo gratuito `nvidia/nemotron-3.5-super-vl:free`, as execuções ficaram entre `24s` e `29s` (dentro da meta `< 30s`, porém próximas do teto); modelos pagos rápidos (como `openai/gpt-4o-mini`) reduzem significativamente a latência.

### Aprendizado prático e o que faria diferente
- **Endurecimento de *Harness* descoberto em execução real:** em um dos testes ao vivo via CLI, o LLM enviou `{"filtro": "none"}` (string literal `"none"` em vez de `null`) para `consultar_plano_de_contas`, fazendo a busca por substring retornar `0` contas. Tratamos curingas/nulos literais (`"none"`, `"null"`, `"*"`, `"all"`, `"todas"`, `"todos"`) diretamente em `ChartOfAccountsRepository.list_accounts()` e cobrimos o caso em teste unitário — reforçando a importância de validar e normalizar deterministicamente as entradas que vêm do LLM.
- **Próximo passo natural:** nos próximos ciclos, evoluir para saídas estruturadas de múltiplos lançamentos compostos, memória/RAG sobre regras fiscais brasileiras e checkpoint interativo de aprovação humana (HITL).
