# Cronograma e divisão do squad

| | |
|---|---|
| **Início** | terça, 24/11/2026 |
| **Entrega** | domingo, 20/12/2026 |
| **Prazo** | 27 dias corridos, contando hoje: 3 semanas cheias e mais 6 dias |
| **Dias úteis** | 19 (ter 24/11 a sex 18/12) |
| **Ritmo** | 2 etapas por semana. Cada semana fecha no domingo com um marco verificável. |

## Visão geral

| Semana | Período | Etapas | Marco de domingo |
|---|---|---|---|
| **S1** | ter 24/11 → dom 29/11 | **1. Planejamento** · **2. Exploração** | Repositório no GitHub; prd, spec e agents revisados pelos 4 e na `main`; Neon com os 3 schemas nas branches `dev` e `production` |
| **S2** | seg 30/11 → dom 06/12 | **3. Bronze** · **4. Silver** | Carga completa na bronze; silver populada e com as checagens passando |
| **S3** | seg 07/12 → dom 13/12 | **5. Gold** · **6. n8n** | Ranking calculado; n8n rodando sozinho com print da execução |
| **S4** | seg 14/12 → dom 20/12 | **7. Streamlit** · **8. README** + pitch | App publicado até qua 16/12; README e pitch até sex 18/12; entrega no domingo |

Duas frentes **começam antes** da semana delas, porque o enunciado avisa: "deixar o n8n para
a última semana" é erro comum.

- **n8n:** montagem e teste do Execute Command na S1, esqueleto na S2, completo na S3.
- **Streamlit:** esqueleto com dados fictícios no formato da gold já na S3.

A **Etapa 8** (Git e README) é contínua: commits pequenos desde o primeiro dia, e o README
cresce a cada semana.

## Frentes: quem é dono de quê

É uma sugestão: troquem à vontade conforme a afinidade de cada um. Ser dono de uma frente
quer dizer responder por ela, não fazer tudo sozinho.

| Pessoa | Frente principal | Etapas | Também |
|---|---|---|---|
| **Marlon Vargas** | Planejamento, gold e entrega | 1, 2, 5, 8 + pitch | Guardião do prd e do spec; revisor de PR |
| **Heitor Nogueira** | Ingestão e banco | 3 + modo incremental | Neon (schemas, branch `dev`, usuário de leitura) |
| **Guilherme Santos** | Transformação silver e qualidade | 4 + testes | Rastreabilidade gold → bronze; página "Cenário econômico" |
| **Micael Lima** | Automação e app | 6, 7 | Docker do n8n (reaproveitar a Fase 1); deploy no Streamlit Cloud |

## Tarefas por semana

### S1: Planejamento e Exploração (ter 24/11 → dom 29/11)

As Etapas 1 e 2 já têm rascunho pronto no repositório. Esta semana é de **revisar, ajustar
e montar a infraestrutura**.

| Quem | Tarefa | Até |
|---|---|---|
| Todos | Ler prd.md, spec.md e agents.md e comentar (PR ou mensagem) | qui 26/11 |
| Todos | Rodar `python -m src.exploracao.explorar_apis` na própria máquina | qui 26/11 |
| Todos | Registrar ao menos 1 prompt próprio em `prompts/` | dom 29/11 |
| Micael | ✅ Repositório do squad criado (`micaellimaj/bussola-radar-expansao-lakehouse-AI`) | feito |
| Micael | ✅ Projeto Neon do squad criado (conta dele) | feito |
| Marlon | Subir as Etapas 1 e 2 por PR; pedir ao Micael a proteção da `main` (PR com 1 revisão) | qua 25/11 |
| Micael | Dar acesso ao projeto Neon para o squad (*Settings → Project permissions*) | qua 25/11 |
| Marlon | Incorporar as revisões e fechar a versão 1.0 dos três documentos | sáb 28/11 |
| Heitor | Criar a branch `dev` no Neon, rodar `sql/01_schemas_bronze.sql` (na branch Git `feature/Etapa-3-Camada-Bronze`) nela e depois na `production`, testar as conexões direta e pooled | sex 27/11 |
| Heitor | Compartilhar a connection string **só por mensagem privada**, nunca no grupo nem no Git | sex 27/11 |
| Guilherme | Protótipo em pandas que achata o JSON do IBGE a partir de `docs/exploracao/amostras/` e valida o modelo silver do spec | dom 29/11 |
| Micael | Subir o n8n no Docker e confirmar que o *Execute Command* roda Python (no n8n 2.x ele vem desabilitado) | dom 29/11 |

**Marco S1:** documentos na `main`, Neon com bronze, silver e gold criados, risco do n8n
resolvido.

### S2: Bronze e Silver (seg 30/11 → dom 06/12)

| Quem | Tarefa | Até |
|---|---|---|
| Heitor | `src/ingestao/http.py` (timeout e retentativa), `ibge.py` (lotes por ano com fallback por UF), `bcb.py` (janelas anuais), `bronze.py` | qua 02/12 |
| Heitor | Carga completa na bronze (~71 chamadas) e registro em `bronze.lote_ingestao` | qui 03/12 |
| Guilherme | `sql/02_silver.sql` + `src/transformacao/silver.py`: dimensões, calendário, fatos, nulos, tipos, sem duplicidade | sáb 05/12 |
| Guilherme | Testes pytest das regras e checagens de qualidade | dom 06/12 |
| Micael | n8n v0: agendamento → consulta ao Postgres → Execute Command da ingestão | dom 06/12 |
| Marlon | Revisar os PRs; começar `sql/03_gold.sql` e `gold.indicadores_municipio` | dom 06/12 |

**Marco S2:** `select count(*) from silver.dim_municipio` = 5.571, fatos sem órfãos, e o
pipeline roda bronze → silver sem erro.

### S3: Gold e n8n (seg 07/12 → dom 13/12)

| Quem | Tarefa | Até |
|---|---|---|
| Marlon | `gold.ranking_expansao` e `gold.contexto_macro` lendo o `config/ranking.toml` | qua 09/12 |
| Marlon | Conferir o top 20: algum município estranho? Ajustar só pelo prd e pelo toml | qui 10/12 |
| Heitor | Modo incremental + `src/pipeline.py --modo incremental --origem n8n` | qua 09/12 |
| Micael | n8n completo: verifica novidade → incremental → silver → gold; agendado; exportado em `n8n/`; print | dom 13/12 |
| Guilherme | Teste de linhagem gold → silver → bronze; conferência do IPCA 12m com a variável 2265 | sex 11/12 |
| Guilherme + Micael | Esqueleto do Streamlit (4 páginas) com dados fictícios no formato da gold | dom 13/12 |

**Marco S3:** ranking pronto e o n8n executou sozinho pelo agendamento, com print.

> 📌 O IBGE costuma publicar o PIB dos Municípios em meados de dezembro. Se o PIB 2024 sair
> durante a S3 ou a S4, é a prova ao vivo de que o n8n pega o dado novo sozinho.

### S4: Streamlit, README e pitch (seg 14/12 → dom 20/12)

| Quem | Tarefa | Até |
|---|---|---|
| Micael | Streamlit ligado na gold (usuário só leitura) + deploy no Streamlit Cloud | qua 16/12 |
| Guilherme | Páginas "Cenário econômico" e "Como o ranking funciona" | qua 16/12 |
| Heitor | Teste de "clone limpo": rodar o projeto do zero seguindo só o README | qui 17/12 |
| Heitor | Revisão final de `.gitignore`, `.env.example` e `requirements.txt`; varredura de segredos no histórico | qui 17/12 |
| Marlon | README final: problema, cliente, arquitetura, prints, link do app, como rodar, "Como usamos IA" | sex 18/12 |
| Marlon | Pitch de até 6 slides | sex 18/12 |
| Todos | Consolidar `prompts/` (cada um revisa os próprios) | sex 18/12 |
| Todos | Ensaio do pitch e revisão cruzada | sáb 19/12 |
| Todos | **Entrega** (com folga: até 12h) | **dom 20/12** |

## Combinados sugeridos

- **Check-in assíncrono diário** no grupo: fiz, vou fazer, estou travado em.
- **Reunião de 30 min no domingo à noite** para fechar o marco da semana e abrir a próxima.
- **Ninguém dá push na `main`.** Tudo por PR, com revisão de outra pessoa.
- **Senha só em mensagem privada** ou gerenciador de senhas.
- **Mudou regra? Muda o spec ou o prd no mesmo PR.**

## Riscos e o que fazer

| Risco | Sinal | Resposta |
|---|---|---|
| *Execute Command* desabilitado no n8n 2.x | Nó não aparece | `NODES_EXCLUDE=[]` no Docker; plano B no spec §6 |
| API do IBGE ou do BCB instável | 500 / 502 | Retentativa + divisão do lote; a bronze guarda tudo, então não é preciso chamar de novo |
| Compute do Neon gratuito dorme após ~5 min sem uso | Primeira consulta mais lenta | Normal; o cache do Streamlit esconde |
| Um teste estraga a base oficial | Dados estranhos na `production` | Desenvolver só na branch `dev`; *Reset from parent* se estragar |
| Divergência sobre critérios do ranking | Discussão volta toda semana | Decidir hoje; depois, só por PR no prd e no toml |
| Alguém fica sem tempo numa semana | Marco de domingo não fecha | O dono da frente avisa até quarta; outro assume a tarefa |

---

## Decisões da reunião de 24/11

| Decisão | Detalhe |
|---|---|
| **Cliente** | Rede de academias de mensalidade acessível ([prd.md](../prd.md)) |
| **Banco** | **Neon** no lugar do Supabase: projeto do squad, criado pelo Micael na conta dele, banco `neondb`, branch `production`. Todas as etapas rodam só nele. |
| **Repositório** | `micaellimaj/bussola-radar-expansao-lakehouse-AI` (privado), criado pelo Micael. É o entregável do squad. |

**Em aberto até qui 26/11**, na revisão dos documentos: os pesos do ranking (prd §4.2) e a
divisão das frentes acima.
