# Resumo: "Como os engenheiros da Anthropic transformam ideias em agentes de IA"

Artigo da série *Notes from the Field*, da equipe de engenharia forward-deployed (FDE) da Anthropic, publicado em 17/12/2026, por Abby Sticha e colaboradores.

Link: https://www.anthropic.com/engineering-workflows/turn-ideas-into-agents
Link traduzido: https://elisaterumi.substack.com/p/de-uma-ideia-a-um-agente-de-ia-em

## Visão geral

- Empresas conseguem protótipos de agentes funcionais em dias, mas levá-los à produção demora muito mais, sobretudo em setores regulados.
- O gargalo raramente é o build: é o trabalho em volta do agente (acesso a sistemas, tempo de especialistas, aprovação de risco e compliance).
- Sem um método claro, surgem atrasos típicos: lacunas de acesso a dados, critérios de aceite em mudança e revisão de segurança na véspera do go-live.
- A metodologia proposta tem **5 fases e 13 passos**.

## Fase 1: Priorizar o caso de uso

- Parte-se de uma estratégia de IA definida: ambição (quão longe ir) e ritmo (transformar por partes, em paralelo ou de forma AI-native).
- **Checkpoint 1: o caso é "agent-shaped"?**
  - Primeiro descartar alternativas: produtos existentes, modelos de ML (previsão), solvers de otimização, código determinístico, ou uma chamada simples de API.
  - *Forma técnica*: orquestração (múltiplos passos e sistemas com raciocínio entre eles), julgamento (ambiguidade/política), steerability (existência de SOP), saída verificável, e definição clara de gatilho, entradas e "pronto".
  - *Forma comercial*: valor mensurável, volume/frequência que justifique ROI, tolerância a erros, controles compensatórios e durabilidade de um ano.
- **Checkpoint 2: está pronto para construir?**
  - Requisitos: sistemas/ambientes de teste nomeados, conhecimento do processo (SOPs e edge cases), acesso a dados de produção (idealmente com snapshots), pessoas (business DRI, SMEs com tempo dedicado, engenheiro, patrocinador executivo) e trilha de segurança/compliance iniciada cedo.
  - A maior parte do risco de cronograma está nessa lista; acessos e revisões de segurança devem começar no dia 1.
  - Casos prontos ganham equipe dedicada; não prontos entram em "Delay".

## Fase 2: Descobrir e desenhar

- **Descoberta (passo 02):** sessões de imersão com SMEs e engenheiros, observando o fluxo ponta a ponta e registrando métricas de base (volume, tempo de ciclo, taxa de erro). Produz o **ARD (Agent Requirement Document)**: problema de negócio, fluxo atual, escopo, guardrails, critérios de avaliação, segurança e papéis/risco/prazo. Dica: começar o ARD no dia 1, usando lacunas como pauta das sessões.
- **Arquitetura do agente (03):** reimaginar o processo antes de desenhar o agente (o que muda, o que fica com pessoas, onde há revisão humana, o que acontece com casos que o agente não resolve). Definir gatilhos, ferramentas, pontos de decisão e sub-agentes.
- **Plataforma (04):** servidores MCP (agrupados por sistema de origem, com ferramentas voltadas às tarefas do agente), runtime sandboxed (isolamento, credenciais, rede) e infraestrutura de suporte (containers, estado de sessão, observabilidade). Pode ser hospedado pela Anthropic, por terceiro ou on-premises. Dica: uma plataforma centralizada por empresa/unidade, reutilizada entre agentes.
- **Critérios de aceite (05):** metas de acurácia, lista de erros críticos acordada com risco/compliance, checkpoints human-in-the-loop, entitlements, interação/escalação e métricas de negócio. Acordar por escrito antes do build e travar as metas antes do teste de produção (a barra móvel é causa comum de atraso).

## Fase 3: Construir, avaliar e provar em produção

- **Protótipo (06):** "day zero prototype" a partir do SOP e do ARD (system prompt, skills, ferramentas, conhecimento). SMEs reagem mais rápido a um protótipo do que a uma especificação escrita.
- **Evals (07):** medir contra um *golden dataset* de casos reais.
  - Melhor fonte: snapshot dos sistemas de produção, servidos via MCP mocks fiéis; evitar depender de dados sintéticos além dos primeiros protótipos.
  - Regras: congelar entradas como o agente as vê, manter as proporções de produção, guardar o raciocínio (não só o rótulo), versionar e travar o conjunto, manter um conjunto *held-out*, e combinar o tratamento de dados sensíveis.
  - Transformar critérios de aceite em *graders* (código ou rubrica de SME), ponderados pelo custo do erro.
- **Hillclimbing (08):** iterar até bater os critérios: rodar o conjunto completo, ler os traces com SMEs, agrupar falhas por causa raiz (corrigir o modo mais comum, não o caso mais recente), e ajustar prompt/ferramentas/skills. Corrigir também o ground truth quando estiver errado; usar releases versionadas; definir orçamento e regra de parada.
- **Ambiente de produção (09):** promover o stack, apontar as ferramentas para os sistemas reais, integrar sistemas vizinhos, implementar gatilhos, UI, identidade e controles de acesso; rodar um smoke test.
- **Shadow mode (10):** rodar o agente em casos reais sem agir sobre as saídas, com SMEs avaliando agente e processo humano na mesma rubrica. Erros encontrados alimentam o golden dataset. Entrar em shadow mode o quanto antes.

## Fase 4: Go live

- **Sign-off (11):** com critérios acordados na Fase 2 e evidências da Fase 3, a decisão go/no-go deve ser quase mecânica; registra-se a decisão com evidências e formalizam-se as aprovações.
- Falhas comuns: ausência de um único dono da decisão, e operações não prontas (sem dono nomeado, gatilho de rollback ou time treinado).

## Fase 5: Sustentar

- **Rollout (12):** escolher entre lançamento total, por tipos de caso (começando onde o agente foi melhor) ou piloto temporal. Reduzir revisão humana gradualmente conforme o agente ganha confiança. Planejar cutover (incluindo casos em andamento) e gatilho de rollback acionável sem reunião. Treinar usuários (o que o agente faz, escalada, override) e investir em gestão de mudança (o "porquê" para cada grupo).
- **Manutenção (13):** nomear um dono antes do go-live (geralmente tech lead + SME lead), que mantém runbooks, evals, prompts e rollback atualizados. Integrar o agente ao processo de releases da empresa. Responsabilidades contínuas: medir o agente (QA amostral, evals de regressão, alertas de drift e custo por caso) e manter o agente e o SOP sincronizados nas duas direções.

## Conclusões do artigo

- O processo repetível é um entregável tão valioso quanto o agente: checkpoints de priorização, MCP servers, runtime, suíte de evals, critérios de aceite, runbooks e uma equipe experiente no método.
- O build raramente é o maior gargalo; o são ambiente, acessos, disponibilidade de especialistas, escopo e sign-offs.
- Como encurtar o caminho: checar prontidão técnica antes do kickoff, alocar tempo real dos SMEs e acordar critérios de aceite com os aprovadores desde o início.