# Feature Specification: Workflow Agentic de Planejamento e Execução (Ciclo 1 — AccountingAgent 0.4)

> **Sobre este documento:** A *Spec* (`spec.md`) define **o que** esta entrega deve fazer e **por quê**, com requisitos funcionais, histórias de usuário e critérios de aceite — sem amarrar detalhes de implementação. Ela é criada no início de cada feature/ciclo (via `/speckit-specify`), refinada com `/speckit-clarify` e serve de contrato para o planejamento (`plan.md`), as tarefas (`tasks.md`) e a implementação.

**Feature Branch**: `001-cycle1-planning-execution`

**Created**: 2026-12-17

**Status**: Draft

**Input**: User description: "Especificar o workflow agentic do AccountingAgent 0.4 para o Desafio do Ciclo 1 (Planning e Execução), que é um agente que recebe uma operação contábil simples, monta um plano, executa esse plano com ferramentas e entrega um lançamento contábil correto, rodando de verdade. O AccountingAgent 0.4 cobre de ponta a ponta: (1) receber a operação contábil em texto livre, contemplando a Operação A obrigatória ('Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária') e as operações opcionais de generalização — Operação B ('Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro') e Operação C ('Recebimento de R$ 1.200,00 de um cliente, referente a uma duplicata, depositado na conta bancária'); (2) planejar antes de agir, gerando explicitamente um plano em lista ordenada de etapas e registrando-o no log; (3) executar o plano com ferramentas via function calling (no mínimo duas, incluindo: "consultar o plano de contas simplificado sem embuti-lo no prompt" e "registrar o lançamento"); (4) funcionar em agent loop com critério de encerramento e limite máximo de iterações; (5) tratar falhas — se uma ferramenta falhar ou devolver dado inválido, o agente reage (tenta de novo, ajusta o plano ou encerra com mensagem clara), sem travar e sem inventar resultado; (6) entregar o lançamento em partidas dobradas, com contas de débito e crédito do plano de contas, valor, histórico e justificativa curta; (7) validar com código determinístico (total de débitos igual ao de créditos e contas existentes no plano); e (8) rodar de verdade com LLM real usando LangChain como framework base (sem resposta fixa no código ou mockup), gerando logs/evidências de execução com plano, chamadas de ferramentas e lançamento final, em conformidade com a constitution.md."

## Clarifications

### Session 2026-12-17

- Q: Como o plano de contas simplificado e os lançamentos contábeis registrados devem ser persistidos no Ciclo 1? → A: Plano de contas em arquivo estruturado local versionado no repositório + lançamentos registrados persistidos em arquivo local de saída (com suporte a modo em memória nos testes).
- Q: Como o agente deve reagir quando uma ferramenta retornar falha técnica (erro de execução) ou dado/validação inválida durante o loop? → A: Em erro de validação/dado inválido, registrar no log, ajustar o plano/proposta e tentar corrigir (até 2 tentativas dentro do limite global); em falha técnica de ferramenta, fazer 1 retentativa e encerrar com mensagem clara se persistir.
- Q: Qual deve ser o limite máximo padrão de iterações do *agent loop* e o que conta como uma iteração? → A: Limite padrão de 8 iterações (configurável), contando cada ciclo de chamada ao modelo / execução de ferramenta.
- Q: Em qual formato e destino as evidências de execução (plano, chamadas de ferramentas e lançamento final) devem ser entregues? → A: Saída formatada no terminal + salvamento automático de arquivo de evidência legível por execução em pasta local de logs/evidências (sem expor segredos).

## User Scenarios & Testing *(mandatory)*

### User Story 1 - Processar Operação Contábil Obrigatória (Operação A) com Plano e Ferramentas (Priority: P1)

Um profissional contábil ou avaliador informa em texto livre a operação obrigatória do Ciclo 1 — *"Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária"*. O agente primeiro elabora e registra um plano ordenado de etapas antes de executar qualquer ação, depois consulta dinamicamente o plano de contas simplificado por meio de ferramenta dedicada (sem possuir o plano embutido nas instruções), valida deterministicamente o lançamento proposto e entrega o lançamento contábil em partidas dobradas acompanhado de justificativa curta e logs completos da execução.

**Why this priority**: Representa o fluxo mínimo viável (MVP) obrigatório do Desafio do Ciclo 1 (`AccountingAgent 0.4`). Sem a Operação A funcionando de ponta a ponta com execução real, planejamento explícito, uso de ferramentas e validação determinística, a entrega não atende ao requisito central do ciclo.

**Independent Test**: Pode ser testada isoladamente submetendo o texto exato da Operação A ao workflow e verificando: (a) plano ordenado registrado antes da primeira ação, (b) consulta dinâmica ao plano de contas via ferramenta, (c) validação determinística aprovada e (d) lançamento final com Débito `4.1.2` (*Despesa com aluguel*), Crédito `1.1.2` (*Bancos conta movimento*), valor `R$ 2.500,00`, histórico claro e justificativa curta.

**Acceptance Scenarios**:

1. **Given** o plano de contas simplificado do Ciclo 1 disponível via ferramenta de consulta e o agente configurado com um modelo de linguagem real, **When** o usuário submete o texto *"Pagamento do aluguel do escritório referente a novembro de 2026, no valor de R$ 2.500,00, por transferência bancária"*, **Then** o agente gera e registra no log uma lista ordenada de etapas antes de invocar qualquer ferramenta de execução.
2. **Given** o plano ordenado gerado para a Operação A, **When** o ciclo de execução (*agent loop*) executa as etapas planejadas, **Then** o agente consulta o plano de contas por meio de chamada de ferramenta, identifica as contas `4.1.2` (*Despesa com aluguel*) e `1.1.2` (*Bancos conta movimento*), submete o lançamento à ferramenta de validação/registro determinístico e encerra o ciclo após confirmação de sucesso.
3. **Given** o lançamento validado com sucesso para a Operação A, **When** o resultado final é apresentado ao usuário, **Then** a saída contém conta de débito (`4.1.2`), conta de crédito (`1.1.2`), valor (`2500.00` / `R$ 2.500,00`), histórico descritivo, justificativa curta coerente e total de débitos igual ao total de créditos.

---

### User Story 2 - Generalizar o Fluxo para Operações Adicionais (Operações B e C) (Priority: P2)

O mesmo usuário submete outras operações contábeis simples em texto livre sem alterar regras fixas do agente — especificamente a **Operação B** (*"Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro"*) e a **Operação C** (*"Recebimento de R$ 1.200,00 de um cliente, referente a uma duplicata, depositado na conta bancária"*). O agente aplica o mesmo fluxo de planejamento, consulta ao plano de contas e validação determinística, produzindo os lançamentos corretos para cada cenário.

**Why this priority**: Comprova que o agente realmente raciocina sobre o texto livre e consulta o plano de contas de forma generalizável, em vez de depender de regras engessadas apenas para pagamento de aluguel.

**Independent Test**: Pode ser testada submetendo as Operações B e C individualmente ao mesmo ponto de entrada da Operação A e verificando que cada uma gera plano próprio, chama as ferramentas dinamicamente e produz o lançamento contábil esperado e validado.

**Acceptance Scenarios**:

1. **Given** o mesmo workflow sem regras fixas para a operação, **When** o usuário submete *"Compra de material de escritório à vista, no valor de R$ 480,00, paga em dinheiro"*, **Then** o agente consulta o plano de contas via ferramenta e entrega um lançamento validado com Débito `4.1.1` (*Despesa com material de escritório*), Crédito `1.1.1` (*Caixa*), valor `R$ 480,00`, histórico e justificativa curta.
2. **Given** o mesmo workflow sem regras fixas para a operação, **When** o usuário submete *"Recebimento de R$ 1.200,00 de um cliente, referente a uma duplicata, depositado na conta bancária"*, **Then** o agente consulta o plano de contas via ferramenta e entrega um lançamento validado com Débito `1.1.2` (*Bancos conta movimento*), Crédito `1.1.3` (*Clientes (duplicatas a receber)*), valor `R$ 1.200,00`, histórico e justificativa curta.

---

### User Story 3 - Resiliência a Falhas, Dados Inválidos e Limite de Iterações (Priority: P2)

Durante a execução do ciclo agêntico, uma ferramenta pode falhar temporariamente, retornar um erro de validação (como conta inexistente no plano de contas ou divergência entre débito e crédito) ou a operação de entrada pode ser ambígua/incompleta. O agente reage de forma controlada — ajustando o plano, tentando corrigir dentro do limite máximo de iterações ou encerrando com uma mensagem clara — sem entrar em loop infinito e sem inventar resultados não validados.

**Why this priority**: É critério explícito de avaliação de maturidade de *agent loop* e *tools* no Ciclo 1, além de ser inegociável para sistemas contábeis confiáveis (Princípios I, II e VI da constituição).

**Independent Test**: Pode ser testada submetendo uma operação com dados inválidos (ex.: valor ausente ou negativo, conta inexistente solicitada) ou simulando falha controlada em uma ferramenta durante testes automatizados, verificando que o agente registra o erro no log, tenta se recuperar ou encerra de forma limpa dentro do limite máximo de iterações sem fabricar lançamento aprovado.

**Acceptance Scenarios**:

1. **Given** o agente propõe uma conta inexistente no plano de contas ou valores em que débito difere de crédito, **When** a validação determinística rejeita o lançamento retornando o motivo exato do erro, **Then** o agente registra a falha no log, ajusta a proposta consultando o plano de contas se necessário e reenvia dentro do limite máximo de iterações.
2. **Given** uma ferramenta retorna falha persistente ou o limite máximo de iterações é atingido antes de obter um lançamento válido, **When** o critério de parada por limite ou falha irrecuperável é acionado, **Then** o agente encerra a execução imediatamente com uma mensagem clara explicando o motivo da interrupção, sem travar e sem apresentar lançamento inventado como válido.
3. **Given** o usuário informa um texto livre sem dados mínimos para contabilização (ex.: sem valor monetário ou sem descrição compreensível da operação), **When** o agente processa a entrada, **Then** o agente não inventa valores nem contas e encerra informando claramente quais informações faltam.

---

### User Story 4 - Trilha de Auditoria e Evidências Completas de Execução (Priority: P3)

Um avaliador ou auditor inspeciona a saída e os logs de uma execução completa do agente para comprovar que houve planejamento prévio, execução real com chamadas de ferramentas (entradas e saídas) e validação determinística do lançamento final, podendo anexar essas evidências diretamente ao relatório do Ciclo 1.

**Why this priority**: As evidências completas de execução são entregável obrigatório do desafio e sustentam a auditabilidade exigida pelo Princípio II da constituição.

**Independent Test**: Pode ser testada executando uma operação completa e inspecionando os logs gerados para confirmar a presença sequencial e legível de: (1) entrada recebida, (2) plano ordenado gerado, (3) cada chamada de ferramenta com argumentos e retorno, (4) resultado da validação determinística e (5) lançamento final ou mensagem de encerramento.

**Acceptance Scenarios**:

1. **Given** uma execução real bem-sucedida da Operação A, **When** o avaliador consulta o log da execução, **Then** o registro exibe em ordem cronológica o plano de etapas, todas as chamadas de ferramentas com suas entradas e saídas, o status da validação determinística e o lançamento contábil final, sem expor credenciais ou segredos.

---

### Edge Cases

- **Operação com valor zero ou negativo:** a validação determinística deve rejeitar valores `<= 0` e impedir o registro do lançamento.
- **Conta de débito igual à conta de crédito:** a validação determinística deve rejeitar lançamentos em que a mesma conta é debitada e creditada simultaneamente sem sentido contábil na operação simples.
- **Conta ausente no plano de contas simplificado:** se a operação mencionar algo fora do escopo das 7 contas disponíveis (ex.: pagamento de imposto não cadastrado), o agente não deve inventar código de conta inexistente; deve encerrar com mensagem clara indicando ausência de conta compatível no plano atual.
- **Entrada vazia ou apenas espaços em branco:** o sistema deve rejeitar imediatamente com mensagem clara antes de iniciar iterações desnecessárias.
- **Indisponibilidade de credencial ou falha de comunicação com o modelo de linguagem:** o sistema deve falhar de maneira explícita e amigável, informando o problema de configuração/conectividade sem recorrer a respostas fixas disfarçadas de execução real.
- **Estouro do limite máximo de iterações:** ao atingir o teto configurado de iterações sem concluir o critério de parada, o ciclo deve interromper de forma determinística e registrar no log que o limite foi atingido.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: O sistema **DEVE** aceitar uma operação contábil descrita em texto livre em português (incluindo obrigatoriamente a Operação A e suportando de forma generalizável as Operações B, C e outras operações simples compatíveis com o plano de contas).
- **FR-002**: Antes de invocar qualquer ferramenta de execução de ação, o agente **DEVE** gerar explicitamente um plano em formato de lista ordenada de etapas coerentes com a operação recebida e registrá-lo no log.
- **FR-003**: O sistema **DEVE** armazenar o plano de contas simplificado do Ciclo 1 em um arquivo estruturado local versionado no repositório (contendo exatamente as contas: `1.1.1` Caixa [Ativo], `1.1.2` Bancos conta movimento [Ativo], `1.1.3` Clientes (duplicatas a receber) [Ativo], `2.1.1` Fornecedores [Passivo], `3.1.1` Receita de serviços [Receita], `4.1.1` Despesa com material de escritório [Despesa] e `4.1.2` Despesa com aluguel [Despesa]) e disponibilizá-lo exclusivamente por meio de ferramenta consultável dinamicamente, sem embutir o plano de contas inteiro nas instruções/prompt do modelo.
- **FR-004**: O agente **DEVE** operar com no mínimo duas ferramentas invocáveis dinamicamente durante o ciclo de execução: uma ferramenta para consultar o plano de contas simplificado a partir do arquivo local e uma ferramenta para validar deterministicamente e persistir o lançamento contábil em arquivo local de saída (com suporte a armazenamento em memória para execuções de teste).
- **FR-005**: O sistema **DEVE** executar em um ciclo agêntico controlado (*agent loop*) contendo: (a) critério explícito de encerramento (lançamento validado e registrado ou falha irrecuperável diagnosticada) e (b) limite máximo configurável de iterações com padrão de **8 iterações**, contabilizando cada ciclo de chamada ao modelo / execução de ferramenta.
- **FR-006**: Quando uma ferramenta falhar ou retornar erro de validação/dado inválido, o agente **DEVE** tratar a falha de forma resiliente, sem travar, sem looping infinito e sem inventar resultado:
  - Em **erro de validação ou dado inválido** (ex.: conta inexistente ou débito diferente de crédito), registrar o erro no log, ajustar o plano/proposta e tentar corrigir até **2 tentativas** dentro do limite máximo global de iterações;
  - Em **falha técnica de ferramenta** (erro de execução/acesso), registrar o erro no log, realizar **1 retentativa** controlada e, caso a falha persista, encerrar imediatamente com uma mensagem clara de erro.
- **FR-007**: Todo lançamento contábil entregue **DEVE** seguir o método das partidas dobradas contendo obrigatoriamente: conta de débito (código e nome), conta de crédito (código e nome), valor monetário positivo, histórico descritivo e justificativa curta.
- **FR-008**: A validação contábil **DEVE** ser executada por lógica determinística independente do raciocínio do modelo, verificando obrigatoriamente: (a) total de débitos igual ao total de créditos, (b) existência de todas as contas informadas no plano de contas simplificado, (c) valor estritamente positivo e (d) preenchimento de histórico e justificativa curta.
- **FR-009**: O workflow **DEVE** executar com um modelo de linguagem real e ferramentas reais; respostas pré-programadas (*hardcoded*) ou simulações que mascarem execução real são proibidas nos fluxos de execução do agente.
- **FR-010**: O sistema **DEVE** emitir logs estruturados e legíveis no terminal **e** salvar automaticamente um arquivo de evidência legível por execução em pasta local dedicada, contendo em ordem cronológica: a entrada recebida, o plano ordenado gerado, cada chamada de ferramenta (nome, parâmetros de entrada e resultado ou erro), o resultado da validação determinística e o lançamento final aprovado (ou o motivo claro de encerramento em caso de falha), sem expor segredos.
- **FR-011**: Credenciais de acesso a provedores externos **DEVEM** ser fornecidas exclusivamente via variáveis de ambiente, nunca versionadas no repositório e nunca expostas nos logs de execução.

### Key Entities *(include if feature involves data)*

- **Operação Contábil (Entrada)**: Descrição em texto livre de um evento econômico-financeiro fornecido pelo usuário (ex.: pagamento de aluguel, compra à vista, recebimento de duplicata).
- **Plano de Execução**: Lista ordenada de etapas gerada pelo agente antes de agir, descrevendo a sequência lógica necessária para interpretar a operação, consultar contas, validar e registrar o lançamento.
- **Conta Contábil (Plano de Contas Simplificado)**: Registro consultável via ferramenta composto por `código` (ex.: `4.1.2`), `nome` (ex.: `Despesa com aluguel`) e `grupo` (`Ativo`, `Passivo`, `Receita` ou `Despesa`).
- **Lançamento Contábil (Partidas Dobradas)**: Estrutura de saída contendo conta de débito, conta de crédito, valor monetário positivo, histórico descritivo, justificativa curta e status de validação determinística.
- **Resultado de Validação Determinística**: Veredito binário (`válido` ou `inválido`) acompanhado da lista objetiva de violações encontradas (ex.: conta inexistente, débito diferente de crédito, valor inválido).
- **Registro de Execução (Log / Evidência)**: Trilha cronológica da sessão contendo entrada, plano gerado, iterações do ciclo, chamadas de ferramentas (entradas, saídas e erros) e resultado final.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: Para a Operação A (obrigatória), 100% das execuções válidas produzem o lançamento correto (Débito `4.1.2`, Crédito `1.1.2`, valor `R$ 2.500,00`, histórico e justificativa curta) aprovado pela validação determinística.
- **SC-002**: Para as Operações B e C (generalização), 100% das execuções válidas produzem os lançamentos corretos (Operação B: Débito `4.1.1`, Crédito `1.1.1`, `R$ 480,00`; Operação C: Débito `1.1.2`, Crédito `1.1.3`, `R$ 1.200,00`) sem alterações no código ou nas instruções do agente.
- **SC-003**: Em 100% das execuções, tanto a saída do terminal quanto o arquivo de evidência gerado automaticamente contêm explicitamente o plano ordenado registrado antes da primeira chamada de ferramenta, o registro completo de todas as chamadas de ferramentas (entradas e saídas) e o veredito da validação determinística, com zero vazamento de credenciais.
- **SC-004**: Em 100% dos cenários de falha simulada ou dados inválidos (conta inexistente, valor inválido, erro de ferramenta ou estouro do limite de iterações), o agente encerra de forma limpa dentro do limite máximo de iterações sem travar e com 0% de lançamentos inválidos reportados como aprovados.
- **SC-005**: Em 100% das execuções, o plano de contas é obtido via chamada de ferramenta (zero cópia do plano de contas nas instruções do modelo) e a execução completa de uma operação simples é concluída em menos de 30 segundos em condições normais de rede.

## Assumptions

- O plano de contas simplificado do Ciclo 1 é fixo às 7 contas definidas no enunciado do desafio (`1.1.1`, `1.1.2`, `1.1.3`, `2.1.1`, `3.1.1`, `4.1.1` e `4.1.2`); planos de contas amplos (SPED/ECD) e múltiplos lançamentos compostos ficam fora do escopo do Ciclo 1.
- O limite máximo padrão de iterações do *agent loop* é configurável com valor padrão de **8 iterações** (contando cada ciclo de chamada ao modelo / execução de ferramenta), suficiente para planejar, consultar contas, registrar e absorver até 2 correções de validação sem risco de loops infinitos.
- O plano de contas simplificado é versionado em arquivo estruturado local e os lançamentos aprovados são persistidos em arquivo local de saída (sem exigir banco de dados relacional ou API REST, previstos para ciclos posteriores do roadmap), mantendo suporte a modo em memória para testes automatizados.
- O usuário possui conectividade de rede e uma chave de API válida configurada via variáveis de ambiente para execução real com um provedor de LLM.
- O relatório final do desafio (seção 5 do enunciado) consumirá os logs/evidências produzidos por este workflow, mas a redação do relatório é uma atividade documental separada da execução automatizada do agente.
- Em alinhamento ao fluxo incremental de maturidade em 6 etapas da constituição (Princípio III), o Ciclo 1 (`AccountingAgent 0.4`) entrega auditabilidade completa, saída estruturada, justificativa curta, evidências de execução e validação determinística; o cálculo de grau de confiança (Etapa 4) e os checkpoints interativos de aprovação *Human-in-the-Loop* (Etapa 5) entram nos ciclos seguintes do roadmap.
