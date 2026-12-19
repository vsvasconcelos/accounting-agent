# Quickstart & Validation Guide: AccountingAgent 0.4 (Ciclo 1)

> **Sobre este documento:** Roteiro prático para configurar variáveis de ambiente (`.env`), executar o agente com LLM real e rodar a suíte de validação (`pytest`).

**Feature**: `001-cycle1-planning-execution` | **Date**: 2026-12-19

Guia de validação ponta a ponta para comprovar que o workflow agentic atende a todos os requisitos da [spec.md](./spec.md) e do desafio do Ciclo 1.

---

## 1. Pré-requisitos e Setup

1. Python **3.11+** instalado e ambiente virtual ativo:
   ```bash
   python -m venv .venv
   source .venv/bin/activate
   pip install -e ".[dev]"
   ```
2. Configurar credenciais reais do OpenRouter (o arquivo `.env` permanece ignorado pelo `.gitignore`):
   ```bash
   cp .env.example .env
   # Preencher OPENROUTER_API_KEY e (opcionalmente) OPENROUTER_MODEL no .env
   ```

---

## 2. Validação Automatizada (`pytest`)

Executar a suíte determinística (unitários + testes de resiliência do *agent loop*):

```bash
pytest
```

**Resultado esperado:** todos os testes em `tests/unit/` e `tests/integration/` passam (cobrindo carregador do plano de contas, validador de partidas dobradas, casos de borda, política de retries e limite de 8 iterações), sem depender de rede.

Executar os testes reais ponta a ponta contra o OpenRouter (requer `OPENROUTER_API_KEY` válida):

```bash
pytest -m live -s
```

---

## 3. Validação Manual Ponta a Ponta (Evidências do Desafio)

### Cenário P1 — Operação A (Obrigatória)

```bash
accounting-agent "Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária."
```

**Verificar no terminal e no arquivo salvo em `output/evidencias/`:**
- Plano explícito em lista ordenada registrado **antes** da primeira chamada de ferramenta.
- Chamada à ferramenta `consultar_plano_de_contas`.
- Chamada à ferramenta `registrar_lancamento_contabil` com validação determinística aprovada.
- Lançamento final: Débito `4.1.2` (*Despesa com aluguel*), Crédito `1.1.2` (*Bancos conta movimento*), Valor `R$ 2.500,00`, histórico e justificativa curta.
- Registro persistido em `output/lancamentos.json` e zero exposição de `OPENROUTER_API_KEY`.

### Cenário P2 — Operações B e C (Generalização)

```bash
# Operação B
accounting-agent "Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro."

# Operação C
accounting-agent "Recebimento de R$ 1.200,00 de um cliente, referente a uma duplicata, depositado na conta bancária."
```

**Verificar:**
- Operação B: Débito `4.1.1` (*Despesa com material de escritório*), Crédito `1.1.1` (*Caixa*), `R$ 480,00`.
- Operação C: Débito `1.1.2` (*Bancos conta movimento*), Crédito `1.1.3` (*Clientes (duplicatas a receber)*), `R$ 1.200,00`.

### Cenário P2 — Resiliência a Entrada Incompleta / Fora do Plano

```bash
accounting-agent "Pagamento de aluguel sem informar valor."
```

**Verificar:** o agente não inventa valor nem lançamento aprovado, encerra com mensagem clara dentro do limite de iterações (`exit code 1`) e registra o motivo no arquivo de evidência.

---

## 4. Referências

- Entidades e regras de validação: [data-model.md](./data-model.md)
- Contratos de ferramentas, CLI e evidências: [contracts/tools-and-cli.md](./contracts/tools-and-cli.md)
