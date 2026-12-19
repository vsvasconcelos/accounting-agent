# Contracts: Tools, CLI & Evidence Format (Ciclo 1 — AccountingAgent 0.4)

> **Sobre este documento:** Especifica os contratos externos e de integração do ciclo — schemas das ferramentas via *function calling*, variáveis de ambiente (`.env`), interface CLI e estrutura do arquivo de evidência gerado em cada execução.

**Feature**: `001-cycle1-planning-execution` | **Date**: 2026-12-19

---

## 1. Contratos das Ferramentas (LangChain Function Calling)

Todas as ferramentas são registradas via `langchain_core.tools` com schemas Pydantic explícitos e retornam JSON estruturado (string serializada) para consumo determinístico pelo LLM e pelo *agent loop*.

### Tool 1: `consultar_plano_de_contas`

Consulta o plano de contas simplificado a partir de `data/plano_de_contas.json` (nunca embutido no prompt).

- **Input Schema:**
  ```json
  {
    "filtro": "string | null (opcional: filtra por código, parte do nome ou grupo; vazio/null retorna todas as contas)"
  }
  ```
- **Output Schema (sucesso):**
  ```json
  {
    "status": "sucesso",
    "total_contas": 7,
    "contas": [
      {"codigo": "1.1.1", "nome": "Caixa", "grupo": "Ativo"},
      {"codigo": "1.1.2", "nome": "Bancos conta movimento", "grupo": "Ativo"}
    ]
  }
  ```
- **Output Schema (erro técnico):**
  ```json
  {
    "status": "erro_tecnico",
    "mensagem": "Não foi possível carregar o plano de contas: <detalhe>"
  }
  ```

### Tool 2: `registrar_lancamento_contabil`

Executa a validação determinística de partidas dobradas (contra a mesma fonte `data/plano_de_contas.json`) e, somente se válido, persiste o lançamento no arquivo local de saída (ou em memória nos testes).

- **Input Schema:**
  ```json
  {
    "conta_debito": "string (código da conta, ex.: '4.1.2')",
    "conta_credito": "string (código da conta, ex.: '1.1.2')",
    "valor_debito": "number | string decimal (ex.: 2500.00)",
    "valor_credito": "number | string decimal (ex.: 2500.00)",
    "historico": "string (descrição clara do lançamento)",
    "justificativa": "string (justificativa curta da escolha das contas)"
  }
  ```
- **Output Schema (sucesso — dispara critério de encerramento do loop):**
  ```json
  {
    "status": "registrado",
    "validacao": {
      "valido": true,
      "erros": []
    },
    "lancamento": {
      "id": "<uuid>",
      "timestamp": "2026-12-19T12:00:00-03:00",
      "conta_debito": {"codigo": "4.1.2", "nome": "Despesa com aluguel", "grupo": "Despesa"},
      "conta_credito": {"codigo": "1.1.2", "nome": "Bancos conta movimento", "grupo": "Ativo"},
      "valor": "2500.00",
      "historico": "Pagamento do aluguel do escritório referente a novembro de 2026 por transferência bancária",
      "justificativa": "Reconhecimento da despesa de aluguel (4.1.2) com saída de recursos bancários (1.1.2)."
    }
  }
  ```
- **Output Schema (erro de validação — recuperável até 2 tentativas):**
  ```json
  {
    "status": "erro_validacao",
    "validacao": {
      "valido": false,
      "erros": [
        "Conta de débito '9.9.9' não existe no plano de contas.",
        "Total de débitos (2500.00) difere do total de créditos (2000.00)."
      ]
    }
  }
  ```
- **Output Schema (erro técnico — 1 retentativa, depois encerra):**
  ```json
  {
    "status": "erro_tecnico",
    "mensagem": "Falha ao persistir o lançamento: <detalhe>"
  }
  ```

---

## 2. Contrato de Configuração (`.env` / `config.py`)

| Variável | Obrigatória | Padrão | Descrição |
| :--- | :---: | :--- | :--- |
| `OPENROUTER_API_KEY` | Sim (em execução real) | — | Chave de API do OpenRouter (nunca versionada, sempre sanitizada nos logs) |
| `OPENROUTER_MODEL` | Não | `openai/gpt-4o-mini` | Modelo OpenRouter com suporte confiável a *tool calling* |
| `OPENROUTER_BASE_URL` | Não | `https://openrouter.ai/api/v1` | Endpoint base OpenAI-compatível do OpenRouter |
| `OPENROUTER_TIMEOUT` | Não | `30` | Timeout em segundos por chamada ao LLM |
| `OPENROUTER_TEMPERATURE` | Não | `0.0` | Temperatura do modelo |
| `AGENT_MAX_ITERATIONS` | Não | `8` | Limite máximo de iterações do *agent loop* |
| `CHART_OF_ACCOUNTS_PATH` | Não | `data/plano_de_contas.json` | Caminho do arquivo JSON do plano de contas |
| `LEDGER_OUTPUT_PATH` | Não | `output/lancamentos.json` | Caminho do arquivo JSON de lançamentos registrados |
| `EVIDENCE_OUTPUT_DIR` | Não | `output/evidencias` | Pasta onde cada execução salva seu arquivo Markdown de evidência |

---

## 3. Contrato da Interface CLI (`accounting-agent` / `python -m accounting_agent`)

```bash
# Executar uma operação em texto livre
python -m accounting_agent "Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária."

# Ou via script instalado pelo pyproject.toml
accounting-agent "Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária."

# Opções suportadas
# --max-iterations N        Sobrescreve o limite de iterações desta execução
# --evidence-dir PATH       Sobrescreve a pasta de gravação da evidência
# --ledger-path PATH        Sobrescreve o arquivo de persistência de lançamentos
```

- **Exit codes:**
  - `0` — execução concluída com lançamento validado e registrado (`status_final == "sucesso"`).
  - `1` — entrada inválida, erro de configuração (ex.: `OPENROUTER_API_KEY` ausente), falha técnica irrecuperável, erro de validação esgotado ou limite de iterações atingido.

---

## 4. Contrato do Arquivo de Evidência (`output/evidencias/evidencia_<timestamp>_<slug>.md`)

Cada execução gera um arquivo Markdown autossuficiente contendo:
1. **Metadados da Execução:** `run_id`, data/hora, modelo (`OPENROUTER_MODEL`), limite de iterações e status final.
2. **Operação Recebida:** texto livre exato informado pelo usuário.
3. **Plano Explícito Gerado (antes da execução):** lista ordenada de etapas + critério de encerramento.
4. **Execução do Agent Loop (Chamadas de Ferramentas):** tabela/blocos cronológicos com iteração, nome da ferramenta, argumentos de entrada, status e retorno sanitizado.
5. **Validação Determinística e Resultado Final:** lançamento em partidas dobradas (`Débito`, `Crédito`, `Valor`, `Histórico`, `Justificativa`) ou mensagem clara de encerramento em caso de falha.
