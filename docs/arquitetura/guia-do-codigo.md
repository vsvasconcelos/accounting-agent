# Guia Didático do Código (`v0.4`) — *Code Walkthrough*

> **Sobre este documento:** Este é o *Code Walkthrough* comentado da versão `v0.4` do **AccountingAgent** (Ciclo 1: *Planning* e Execução). Ele foi pensado para guiar a leitura humana do código em `src/accounting_agent/` e `data/plano_de_contas.json` em ordem lógica — complementando os diagramas e o mapa resumido em [`docs/arquitetura/README.md`](README.md), as especificações em [`specs/README.md`](../../specs/README.md) e as decisões arquiteturais em [`docs/adr/README.md`](../adr/README.md).

---

## Como usar este guia

A leitura foi organizada em **4 blocos progressivos**, acompanhando o caminho real de uma operação contábil desde o comando digitado no terminal até a gravação da evidência em Markdown:

1. **Bloco 1** — Porta de entrada, configuração e conexão LLM
2. **Bloco 2** — Coração contábil determinístico
3. **Bloco 3** — Ponte entre o código e o LLM
4. **Bloco 4** — Orquestração, resiliência e evidências

---

## Bloco 1 — Porta de entrada, configuração e conexão LLM

### O que este bloco resolve
Recebe a operação contábil digitada pelo usuário no terminal, carrega as configurações do ambiente (`.env`) com prioridade para eventuais flags da CLI e prepara o cliente HTTP/LLM real apontando para o OpenRouter. Ao final da execução, traduz o resultado do agente em um código de saída padrão do sistema operacional (`0` para sucesso, `1` para falha).

### Passo a passo dos arquivos

1. **[`src/accounting_agent/__main__.py`](../../src/accounting_agent/__main__.py)** — *Entrada via módulo Python*
   - Permite rodar `python -m accounting_agent "..."` delegando imediatamente para `main()` de `cli.py` e repassando o retorno para `sys.exit()`.
2. **[`src/accounting_agent/cli.py`](../../src/accounting_agent/cli.py)** — *Interface de linha de comando (`accounting-agent`)*
   - `build_parser()` define o argumento posicional obrigatório `operacao` e as flags opcionais `--max-iterations`, `--evidence-dir` e `--ledger-path`.
   - `main(argv)` lê os argumentos, monta o dicionário `overrides` apenas com as flags efetivamente informadas, chama `load_settings(**overrides)`, executa `run_accounting_agent(...)` e devolve `0` se `trace.status_final == "sucesso"` ou `1` caso contrário.
3. **[`src/accounting_agent/config.py`](../../src/accounting_agent/config.py)** — *Configuração centralizada e segura*
   - `Settings(BaseSettings)` lê automaticamente variáveis de ambiente e o arquivo `.env`, definindo padrões seguros (`openrouter_model`, `openrouter_base_url`, `agent_max_iterations = 8`, caminhos de dados/saída).
   - `require_openrouter_api_key()` desempacota `openrouter_api_key` no último momento possível e lança `ConfigurationError` se a chave estiver ausente, vazia ou ainda com o texto de exemplo (`sk-or-v1-substitua...`).
   - `load_settings(**overrides)` é o ponto único usado pela CLI e pelos testes para construir `Settings` com sobrescritas explícitas.
4. **[`src/accounting_agent/llm/openrouter.py`](../../src/accounting_agent/llm/openrouter.py)** — *Factory do modelo real*
   - `create_openrouter_llm(settings)` chama `settings.require_openrouter_api_key()` e instancia `ChatOpenAI` (`langchain-openai`) com `base_url` apontando para o OpenRouter (`https://openrouter.ai/api/v1`), conforme [ADR-0002](../adr/0002-adocao-openrouter-via-langchain-openai.md).

**Conexão no fluxo:** `__main__.py` → `cli.main()` → `config.load_settings(**overrides)` → `agents/loop.py` (que aciona `openrouter.create_openrouter_llm(cfg)`).

### Glossário — Conceitos de Python e arquitetura usados aqui

- **`__init__.py`:** arquivo (geralmente vazio) que marca uma pasta como **pacote Python**, permitindo imports organizados como `from accounting_agent.config import load_settings`.
- **`__main__.py`:** arquivo especial que o Python executa automaticamente quando você chama um pacote como módulo (`python -m accounting_agent`).
- ***Parser* / `argparse` / `build_parser()`:** o *parser* é o "tradutor" da linha de comando; `argparse` (biblioteca padrão do Python) valida os argumentos digitados, converte tipos (`int`, `Path`) e gera o `--help` automaticamente.
- **Desempacotamento `**overrides`:** pega um dicionário Python (ex.: `{"agent_max_iterations": 4}`) e passa cada par chave/valor como argumento nomeado (`Settings(agent_max_iterations=4)`). Como só incluímos chaves não-`None`, as flags não passadas na CLI preservam o valor vindo do `.env`.
- **`SecretStr`:** tipo do Pydantic que guarda senhas/chaves de API ocultando o conteúdo real em `print()`, `repr()` e logs (`SecretStr('**********')`), exigindo `.get_secret_value()` explícito apenas onde a chave precisa ser usada.
- **Efeitos colaterais (*side effects*):** qualquer interação da função com o "mundo externo" além de calcular e retornar um valor — por exemplo, ler `.env`, chamar uma API HTTP, imprimir no terminal ou gravar arquivos em disco. Documentá-los deixa claro o que é puro e o que exige cuidado em testes.
- **Padrão *Factory* (`create_openrouter_llm`):** função dedicada a construir e configurar um objeto externo (`ChatOpenAI`), isolando o resto do código dos detalhes do provedor.
- **Código de saída POSIX (`0`/`1`):** convenção de terminais Linux/macOS/Windows onde `0` significa "deu tudo certo" e qualquer número diferente de zero (como `1`) sinaliza erro para scripts e pipelines.

### 3 perguntas rápidas de revisão

1. Por que `openrouter_api_key` em `Settings` tem valor padrão `None` em vez de ser obrigatória já na importação da classe?
2. O que garante que uma flag não passada na CLI (como `--max-iterations`) não sobrescreva o valor configurado no `.env`?
3. Por que usamos `ChatOpenAI` (do pacote `langchain-openai`) para conversar com o OpenRouter?

<details>
<summary>Ver respostas</summary>

1. Para permitir instanciar `Settings()` em testes unitários offline sem precisar de um `.env` real; a obrigatoriedade só trava a execução em `require_openrouter_api_key()` quando uma chamada real ao LLM vai acontecer.
2. Em `cli.py`, o dicionário `overrides` só recebe as chaves cujos argumentos vieram diferentes de `None`, antes de ser desempacotado em `load_settings(**overrides)`.
3. Porque o OpenRouter expõe uma API 100% compatível com o protocolo OpenAI — basta apontar `base_url` para `https://openrouter.ai/api/v1` ([ADR-0002](../adr/0002-adocao-openrouter-via-langchain-openai.md)).

</details>

---

## Bloco 2 — Coração contábil determinístico

### O que este bloco resolve
Define as estruturas de dados oficiais do domínio, carrega o plano de contas a partir de um arquivo JSON fora do prompt, aplica todas as regras de partidas dobradas em código puro (sem envolver o LLM) e persiste os lançamentos aprovados. É aqui que o sistema garante exatidão matemática e auditabilidade contábil.

### Passo a passo dos arquivos

1. **[`src/accounting_agent/skills/models.py`](../../src/accounting_agent/skills/models.py)** — *Contratos tipados do domínio*
   - `quantize_money()` converte `Decimal`, `int`, `float` ou `str` para `Decimal` com 2 casas decimais usando `ROUND_HALF_UP`.
   - `Account`, `PlanStep` e `ExecutionPlan` modelam o plano de contas e o plano pré-execução.
   - `AccountingEntryProposal` representa o **rascunho não confiável** enviado pelo LLM; `AccountingEntry` representa o **lançamento aprovado**, carregando instâncias reais de `Account` e o selo `validado_deterministicamente: Literal[True] = True`.
   - `ValidationResult`, `ToolCallRecord` e `ExecutionTrace` registram o veredito determinístico e o histórico completo da execução.
2. **[`data/plano_de_contas.json`](../../data/plano_de_contas.json)** — *Fonte única de verdade (7 contas)*
   - Lista JSON versionada com as 7 contas simplificadas do Ciclo 1 (`1.1.1` Caixa, `1.1.2` Bancos conta movimento, `1.1.3` Clientes, `2.1.1` Fornecedores, `3.1.1` Receita de serviços, `4.1.1` Despesa com material de escritório e `4.1.2` Despesa com aluguel), mantida fora dos prompts ([ADR-0003](../adr/0003-persistencia-json-plano-de-contas-e-lancamentos.md)).
3. **[`src/accounting_agent/skills/chart_of_accounts.py`](../../src/accounting_agent/skills/chart_of_accounts.py)** — *Leitura e busca do plano de contas*
   - `ChartOfAccountsRepository` expõe `load_all()` (valida formato JSON, schema Pydantic e unicidade de códigos), `list_accounts(filtro)` (busca sem acentos/maiúsculas e trata curingas literais como `"none"`, `"null"`, `"*"`, `"all"`, `"todas"`, `"todos"` retornando o plano completo) e `get_by_code(codigo)`.
4. **[`src/accounting_agent/skills/double_entry.py`](../../src/accounting_agent/skills/double_entry.py)** — *Validador determinístico de partidas dobradas*
   - `validate_double_entry(proposal, chart_repo)` checa em bloco (sem parar no primeiro erro): valores > `0`, `valor_debito == valor_credito`, existência da conta de débito e da conta de crédito no mesmo `chart_repo`, `conta_debito != conta_credito`, e preenchimento de `historico` e `justificativa`.
   - `validate_proposal()` é um atalho que retorna apenas o `ValidationResult`.
5. **[`src/accounting_agent/skills/ledger.py`](../../src/accounting_agent/skills/ledger.py)** — *Persistência dos lançamentos*
   - `LedgerRepository` salva e lista `AccountingEntry` em `output/lancamentos.json` usando `entry.model_dump(mode="json")`, ou opera apenas em RAM quando instanciado com `in_memory=True` nos testes.

**Conexão no fluxo:** `tools/accounting_tools.py` instancia `AccountingEntryProposal` (`models.py`) → valida via `validate_double_entry()` (`double_entry.py` + `chart_of_accounts.py` + `data/plano_de_contas.json`) → promove para `AccountingEntry` → persiste via `LedgerRepository.save()` (`ledger.py`).

### Glossário — Conceitos de Python e arquitetura usados aqui

- **`Decimal` com `ROUND_HALF_UP`:** `float` binário pode produzir imprecisões em dinheiro (como `0.1 + 0.2 == 0.30000000000000004`). `Decimal` faz aritmética decimal exata e `ROUND_HALF_UP` aplica o arredondamento comercial tradicional em 2 casas decimais.
- **Pydantic v2 (`BaseModel`, `Field`, `field_validator`):** biblioteca que valida e converte dados automaticamente na entrada. O decorador `@field_validator(..., mode="before")` intercepta o valor bruto (por exemplo, `2500` ou `"2500.00"` vindo do JSON do LLM) *antes* da validação padrão, normalizando-o com `quantize_money()`.
- **Selo de tipo (`Literal[True]`):** garante na definição do modelo que `AccountingEntry.validado_deterministicamente` só pode assumir o valor `True`, separando por tipo o que é rascunho (`AccountingEntryProposal`) do que foi aprovado.
- **Fonte única de verdade (*Single Source of Truth*):** tanto a consulta do agente (`consultar_plano_de_contas`) quanto o validador (`validate_double_entry`) leem o mesmo `data/plano_de_contas.json` — nunca há códigos duplicados no código ou no prompt.
- **Acúmulo de erros sem *short-circuit*:** em vez de retornar no primeiro problema encontrado, `validate_double_entry()` coleta todos os erros da proposta em uma lista para que o agente consiga corrigir tudo em uma única iteração.
- **Padrão *Repository* + `in_memory=True`:** encapsula o acesso a disco em uma classe (`ChartOfAccountsRepository`, `LedgerRepository`). O modo `in_memory=True` permite testar a lógica sem criar arquivos temporários.
- **`model_dump(mode="json")`:** serializa objetos Pydantic convertendo `Decimal` e `datetime` para strings seguras em JSON sem perder precisão.

### 3 perguntas rápidas de revisão

1. Por que `ChartOfAccountsRepository.list_accounts()` trata `"none"`, `"null"` e `"todas"` como busca completa?
2. Qual é a diferença conceitual entre `AccountingEntryProposal` e `AccountingEntry`?
3. Por que `validate_double_entry()` não dá `return` logo no primeiro erro encontrado?

<details>
<summary>Ver respostas</summary>

1. Em execuções reais via OpenRouter, LLMs às vezes enviam strings literais como `{"filtro": "none"}` em vez de `null` quando querem listar todas as contas; tratar esses curingas evita um falso retorno de `0` contas.
2. `AccountingEntryProposal` é o rascunho bruto e não confiável vindo do LLM (pode ter contas inexistentes ou débito ≠ crédito); `AccountingEntry` é o lançamento já validado deterministicamente, com objetos `Account` reais e `validado_deterministicamente = True`.
3. Para devolver ao agente todos os erros de uma só vez, permitindo que ele corrija múltiplos problemas em uma única iteração do *agent loop*.

</details>

---

## Bloco 3 — Ponte entre o código e o LLM

### O que este bloco resolve
Traduz as *skills* determinísticas do Bloco 2 em ferramentas que o LLM consegue invocar via *function calling*, define os contratos textuais (prompts) que separam o planejamento da execução e obriga o modelo a gerar um plano ordenado estruturado antes de tomar qualquer ação.

### Passo a passo dos arquivos

1. **[`src/accounting_agent/tools/accounting_tools.py`](../../src/accounting_agent/tools/accounting_tools.py)** — *Ferramentas LangChain (`StructuredTool`)*
   - `ConsultarPlanoInput` e `RegistrarLancamentoInput` definem os schemas Pydantic que viram o JSON Schema enviado ao LLM. Os exemplos nas descrições são neutros (`'X.X.X'`, `100.00`) para nunca vazar códigos reais do gabarito.
   - `create_accounting_tools(chart_repo, ledger_repo, operacao_original)` cria e devolve a lista `[tool_consultar, tool_registrar]`:
     - `consultar_plano_de_contas(filtro)` consulta `chart_repo` e sempre retorna JSON com `status: "sucesso"` ou `status: "erro_tecnico"`.
     - `registrar_lancamento_contabil(...)` monta `AccountingEntryProposal`, valida via `validate_double_entry()`, promove para `AccountingEntry` e persiste via `ledger_repo.save()`, retornando JSON com `status: "registrado"`, `"erro_validacao"` ou `"erro_tecnico"`.
2. **[`src/accounting_agent/agents/prompts.py`](../../src/accounting_agent/agents/prompts.py)** — *Prompts separados por fase*
   - `PLANNER_SYSTEM_PROMPT` e `PLANNER_USER_PROMPT` instruem o modelo a elaborar um plano ordenado antes de agir, sabendo que ele **não** conhece o plano de contas de memória.
   - `AGENT_SYSTEM_PROMPT` e `build_agent_user_prompt(operacao, plano_formatado)` orientam a execução do plano com ferramentas, exigindo consulta prévia ao plano de contas, correção em caso de `erro_validacao` e recusa limpa quando faltam dados essenciais.
3. **[`src/accounting_agent/agents/planner.py`](../../src/accounting_agent/agents/planner.py)** — *Planejamento explícito pré-ação*
   - `generate_execution_plan(llm, operacao)` usa `llm.with_structured_output(ExecutionPlan)` com `[SystemMessage, HumanMessage]` para obrigar o LLM a retornar um `ExecutionPlan` validado pelo Pydantic antes que o loop comece.

**Conexão no fluxo:** `agents/loop.py` chama `planner.generate_execution_plan()` (usando `PLANNER_*`) → registra o plano → cria as ferramentas via `create_accounting_tools()` → injeta `AGENT_SYSTEM_PROMPT` + `build_agent_user_prompt()` no *agent loop*.

### Glossário — Conceitos de Python e arquitetura usados aqui

- ***Function calling* e `StructuredTool`:** mecanismo pelo qual o LLM não executa código diretamente, mas solicita chamadas estruturadas (nome da ferramenta + argumentos JSON) com base nos schemas Pydantic (`ConsultarPlanoInput`, `RegistrarLancamentoInput`). O nosso código executa a função Python e devolve o resultado em JSON.
- ***Closure* (função interna que captura contexto):** em `create_accounting_tools()`, as funções `consultar_plano_de_contas` e `registrar_lancamento_contabil` são definidas *dentro* da factory para enxergar `chart_repo`, `ledger_repo` e `operacao_original` sem expô-los como parâmetros que o LLM precisaria inventar.
- **`with_structured_output(ExecutionPlan)`:** recurso do LangChain que acopla o JSON Schema do modelo Pydantic à chamada do LLM e já devolve a resposta validada como instância `ExecutionPlan` (evitando parsing manual de texto livre).
- **`SystemMessage` vs `HumanMessage`:** no LangChain, `SystemMessage` fixa as regras e o papel do agente (contrato estável), enquanto `HumanMessage` carrega os dados variáveis da operação recebida.
- **Invariante de não vazamento do plano de contas:** nenhum código ou nome de conta real aparece em `prompts.py` nem nos exemplos de `accounting_tools.py` — o agente é obrigado a consultar o JSON real via ferramenta.

### 3 perguntas rápidas de revisão

1. Por que `registrar_lancamento_contabil` captura exceções e devolve JSON (`"erro_validacao"` / `"erro_tecnico"`) em vez de deixar a exceção derrubar o programa?
2. Por que os exemplos no `Field(description=...)` de `RegistrarLancamentoInput` usam `'X.X.X'` e `100.00`?
3. Qual a vantagem de usar `llm.with_structured_output(ExecutionPlan)` em `planner.py` em vez de pedir uma lista numerada em texto livre?

<details>
<summary>Ver respostas</summary>

1. Porque retornar JSON estruturado permite que o *agent loop* distinga erro de negócio (`erro_validacao`, que o LLM pode corrigir) de falha de infraestrutura (`erro_tecnico`, que dispara 1 retentativa controlada) sem travar a execução.
2. Para não vazar códigos ou valores do plano de contas/gabarito dentro do JSON Schema enviado ao modelo, preservando o requisito de descoberta real via `consultar_plano_de_contas` (`FR-003`).
3. Garante que a resposta seja validada pelo Pydantic (`operacao_resumo`, `etapas` com no mínimo 2 itens ordenados e `criterio_encerramento`), pronta para ser logada e iterada com segurança.

</details>

---

## Bloco 4 — Orquestração, resiliência e evidências

### O que este bloco resolve
Conduz o ciclo completo do agente (*agent loop*) com limite rígido de iterações, políticas diferenciadas de recuperação de falhas e critério objetivo de encerramento, gravando cada passo em ordem cronológica no terminal e em arquivo Markdown sanitizado.

### Passo a passo dos arquivos

1. **[`src/accounting_agent/agents/loop.py`](../../src/accounting_agent/agents/loop.py)** — *Orquestrador do Agent Loop controlado*
   - Constantes de guardrail: `MAX_VALIDATION_CORRECTIONS = 2` e `MAX_TECHNICAL_RETRIES = 1`.
   - `_classify_tool_output(raw_output)` classifica o JSON retornado por cada ferramenta em `"sucesso"`, `"erro_validacao"` ou `"erro_tecnico"`.
   - `run_accounting_agent(operacao, *, settings, llm, chart_repo, ledger_repo, recorder, max_iterations)` executa a sequência completa:
     1. Valida entrada vazia antes de chamar o LLM (`entrada_invalida`).
     2. Instancia o LLM real via `create_openrouter_llm(cfg)` (se nenhum `llm` foi injetado) e gera o plano via `generate_execution_plan()`.
     3. Vincula as ferramentas com `llm.bind_tools(tools)` e roda `for iteration in range(1, max_iter + 1)`:
        - Se o LLM responder sem `tool_calls`, encerra limpo como `entrada_invalida` (sem inventar lançamento).
        - Em `erro_tecnico`, executa até **1 retentativa** (`MAX_TECHNICAL_RETRIES`); se persistir, encerra como `erro_ferramenta`.
        - Em `erro_validacao` (ou ferramenta desconhecida), devolve o erro em `ToolMessage` para o agente se corrigir; se ultrapassar **2 tentativas de correção** (`validation_errors_count > 2`), encerra como `erro_validacao`.
        - Quando `registrar_lancamento_contabil` retorna `status == "registrado"`, valida o `AccountingEntry` e encerra imediatamente como `sucesso`.
        - Se o `for` terminar sem sucesso, encerra deterministicamente como `limite_iteracoes`.
     4. A função interna `_finalize()` garante que *todos* os caminhos de saída gravem `finished_at`, sanitizem a mensagem final, imprimam o resumo e salvem a evidência Markdown.
2. **[`src/accounting_agent/agents/evidence.py`](../../src/accounting_agent/agents/evidence.py)** — *Observabilidade e sanitização*
   - `format_plan_lines(plan)` formata o `ExecutionPlan` em lista numerada tanto para o terminal quanto para o prompt inicial do loop.
   - `ExecutionRecorder` centraliza todos os logs (`log_start`, `log_plan`, `log_tool_call`, `log_note`, `log_finish`), renderiza o relatório completo (`render_markdown`) e salva `output/evidencias/evidencia_<timestamp>_<slug>.md` (`save_evidence`).
   - `sanitize()` e `sanitize_obj()` substituem segredos configurados (`OPENROUTER_API_KEY`) e qualquer padrão `sk-or-...` por `[REDACTED]` antes de escrever no `stdout` ou no arquivo Markdown.

**Conexão no fluxo:** `cli.py` chama `run_accounting_agent()` → `loop.py` coordena `planner.py`, `openrouter.py`, `accounting_tools.py` e `evidence.py` → retorna `ExecutionTrace` com `status_final`, `lancamento` e `arquivo_evidencia`.

### Glossário — Conceitos de Python e arquitetura usados aqui

- **`bind_tools(tools)`:** método do LangChain que acopla as definições das ferramentas ao modelo, permitindo que `llm_with_tools.invoke(messages)` devolva uma `AIMessage` contendo `tool_calls`.
- **`AIMessage` e `ToolMessage`:** a conversa do loop é uma lista `messages` que alterna a solicitação do modelo (`AIMessage` com `tool_calls`) e o resultado devolvido pelo nosso código (`ToolMessage` vinculada pelo mesmo `tool_call_id`).
- **Injeção de dependências para testes:** os parâmetros opcionais `llm`, `chart_repo`, `ledger_repo` e `recorder` de `run_accounting_agent()` permitem que `tests/integration/test_agent_loop_resilience.py` teste retries, falhas técnicas e limite de iterações de forma 100% determinística e offline, sem alterar o código de produção (que usa o OpenRouter real por padrão).
- **Guardrails de resiliência (Harness):** regras determinísticas externas ao LLM que impedem loops infinitos (`max_iterations = 8`), retentativas cegas (`MAX_TECHNICAL_RETRIES = 1`, `MAX_VALIDATION_CORRECTIONS = 2`) e invenção de resultados quando faltam dados.
- **Sanitização defensiva (`[REDACTED]`):** barreira aplicada tanto linha a linha em `_emit()` quanto no documento final em `render_markdown()`, usando lista explícita de segredos + expressão regular (`_SECRET_PATTERN`), garantindo zero vazamento de credenciais.

### 3 perguntas rápidas de revisão

1. O que acontece no `loop.py` se o LLM devolver uma resposta em texto sem `tool_calls` (por exemplo, quando o usuário esquece de informar o valor da operação)?
2. Por que `run_accounting_agent()` aceita parâmetros opcionais como `llm`, `chart_repo`, `ledger_repo` e `recorder`?
3. Em quais pontos `ExecutionRecorder` garante que nenhuma chave do OpenRouter vaze nos logs ou no arquivo Markdown?

<details>
<summary>Ver respostas</summary>

1. O loop interpreta que o agente não pôde contabilizar (dados insuficientes ou conta ausente) e chama `_finalize("entrada_invalida", ...)` imediatamente, encerrando com `exit code 1` na CLI e sem inventar nenhum lançamento.
2. Para aplicar **injeção de dependências**: em produção os padrões usam OpenRouter real e arquivos em disco, enquanto nos testes de resiliência offline podemos injetar dublês controlados e `LedgerRepository(in_memory=True)`.
3. Em dois níveis: cada linha impressa no terminal passa por `sanitize()` dentro de `_emit()` (e argumentos passam por `sanitize_obj()`), e o documento completo passa novamente por `sanitize()` no retorno de `render_markdown()` antes de ser salvo em disco.

</details>

---

## Próximos passos de estudo

- Para experimentar os 4 blocos interativamente (localmente no `.venv` ou no Google Colab), abra o notebook [`docs/testes/accounting_agent_v0.4_lab.ipynb`](../testes/accounting_agent_v0.4_lab.ipynb).
- Para visualizar as conexões entre estes módulos em gráficos interativos, abra [`docs/arquitetura/README.md`](README.md).
- Para ver cada regra testada na prática, leia os testes em [`tests/unit/`](../../tests/unit/) e [`tests/integration/test_agent_loop_resilience.py`](../../tests/integration/test_agent_loop_resilience.py).
