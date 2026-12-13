# <img src="https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExdW5sMWh0ZnZrejdzbWRiZzJlYXd5MzFwNHhiM3MzejdzbXRoZXQxYiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/mAoyF8LZzVGdjhBEel/giphy.gif" alt="dados_1" width="50" height="50" /> Radar de Expansão - Inteligência Geográfica & Expansão de Academias

**Onde abrir as próximas 5 academias?** Um lakehouse que cruza dados oficiais do IBGE e do Banco Central e entrega um ranking de municípios para uma rede de academias decidir com dado, e não com achismo.

Projeto Integrador 2 da pós-graduação em Engenharia de Dados e IA (Xperiun) — Squad **LegoDados**, dando continuidade ao cenário da consultoria **Bússola Pública** do Projeto 1.

> 🚧 **Em construção.** Entrega final em **20/12/2026**. As Etapas 1 a 6 já foram implementadas e integradas na `main` (PRs #1 a #7); a Etapa 7 (Dashboard Streamlit) e o fechamento executivo da Etapa 8 estão em andamento.

<p align="center">
  <img src="docs/visuais/capa_projeto.jpeg" alt="Capa do Projeto — Radar de Expansão" width="100%" />
</p>

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white" alt="Python" />
  <img src="https://img.shields.io/badge/Pandas-2.2%2B-150458?style=for-the-badge&logo=pandas&logoColor=white" alt="Pandas" />
  <img src="https://img.shields.io/badge/PostgreSQL-16-4169E1?style=for-the-badge&logo=postgresql&logoColor=white" alt="PostgreSQL" />
  <img src="https://img.shields.io/badge/Neon-Serverless%20DB-00E599?style=for-the-badge&logo=neon&logoColor=black" alt="Neon" />
  <img src="https://img.shields.io/badge/Streamlit-1.40%2B-FF4B4B?style=for-the-badge&logo=streamlit&logoColor=white" alt="Streamlit" />
  <img src="https://img.shields.io/badge/n8n-Workflow%202.x-EA4B71?style=for-the-badge&logo=n8n&logoColor=white" alt="n8n" />
  <img src="https://img.shields.io/badge/Ruff-Lint%20%26%20Format-D7FF64?style=for-the-badge&logo=ruff&logoColor=black" alt="Ruff" />
  <img src="https://img.shields.io/badge/Pytest-132%20Unit%20Tests-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white" alt="Pytest" />
</p>

---

## <img src="https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExY3JlbXUyamoxYzZ6djdzbXNjZWRqN2oyemEzdTl1cTdwYm41MjBoeiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/pZa9CW8MamvXimkK77/giphy.gif" alt="dados_2" width="30" height="30" /> Propósito, O Problema & O Cliente Escolhido

### <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExMmk1dDBpMHJ5aDV5NGlvcnRmajZuZGp6M2o0bzd4dzMzNDhsa2x0aiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/e6XuKC7wDiuMUROmfH/giphy.gif" alt="dados_2.1" width="20" height="20" /> O Problema
Redes de varejo e serviços costumam escolher a próxima cidade no feeling: *"parece que está crescendo"*, *"o concorrente abriu lá"*, *"tem uma faculdade grande"*. Os dados oficiais para decidir com critério são públicos e gratuitos, mas estão espalhados em APIs com formatos aninhados, valores ausentes (`"..."`, `".."`, `"-"`, `"X"`) e periodicidades diferentes (população e PIB anuais; juros e câmbio diários; inflação mensal). Falta engenharia de dados.

### <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExMmk1dDBpMHJ5aDV5NGlvcnRmajZuZGp6M2o0bzd4dzMzNDhsa2x0aiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/e6XuKC7wDiuMUROmfH/giphy.gif" alt="dados_2.2" width="20" height="20" /> O Cliente Escolhido
Uma **rede de academias de mensalidade acessível** (cliente hipotético da Bússola Pública) que planeja abrir **5 novas unidades no próximo ano** em municípios com **100.000 habitantes ou mais** (sem teto populacional, pois capitais comportam várias unidades da mesma rede).

- **Universo analisado:** todos os **5.571 municípios** do Brasil na base do IBGE, com **338 municípios elegíveis** (289 entre 100 mil e 500 mil habitantes e 49 acima de 500 mil).
- **Critérios e pesos definidos em [config/ranking.toml](config/ranking.toml)** (notas de 0 a 100 por `percent_rank()` entre os elegíveis):

| Critério | Peso | Indicador | Por que importa para uma academia |
|---|---:|---|---|
| **Poder de compra** | **35%** | PIB per capita do ano mais recente | Mensalidade é gasto discricionário — o primeiro a ser cortado quando a renda aperta. |
| **Tamanho de mercado** | **25%** | População estimada do ano mais recente | Modelo de volume: quanto mais habitantes, maior a demanda potencial. |
| **Densidade** | **15%** | Habitantes por km² (população recente ÷ área Censo 2022) | O aluno treina perto de casa ou do trabalho. |
| **Crescimento** | **15%** | Crescimento anual da população (2024 em diante) | Cidades em expansão trazem novas matrículas antes da saturação. |
| **Dinamismo econômico** | **10%** | Crescimento real anual do PIB (desde 2019), descontado o IPCA | Economia crescendo acima da inflação sustenta emprego e reduz cancelamentos. |

- **Momento econômico (Selic, IPCA e Dólar):** como equipamentos importados (esteiras, máquinas) oscilam com o dólar e o financiamento de obra oscila com a Selic, a camada Gold avalia mensalmente 3 testes (juros em queda/estabilidade em 12m, IPCA 12m $\le 4{,}5\%$ e variação do dólar em 12m $\le 5{,}0\%$) para classificar o cenário em **`favoravel`**, **`neutro`** ou **`cautela`**. Detalhes completos no [prd.md](prd.md).

---

## <img src="https://media0.giphy.com/media/v1.Y2lkPTc5MGI3NjExOWF6N3pqZXR6b2lsZmFhYzl0YmdsaWhmZGhpNDhxOHM5bWJsMzR2aiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/tU4owzSq8CRsG7M0Kr/giphy.gif" alt="dados_3" width="30" height="30" /> Arquitetura do Lakehouse & Andamento das Etapas

<p align="center">
  <img src="docs/visuais/arquitetura.jpeg" alt="Capa do Projeto — Radar de Expansão" width="100%" />
</p>

O Lakehouse roda no **Neon** (PostgreSQL serverless) dividido nos schemas `bronze`, `silver` e `gold`. Detalhes técnicos completos no [spec.md](spec.md).

### <img src="https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExZzNjYnloaWFtNDI1dzc2bHdodHdndjFnMXpoYW5tNTNtaXdpODhzaCZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/SByyzeb09JLGMrv5hH/giphy.gif" alt="dados_3.1" width="20" height="20" /> Andamento das Etapas

| Etapa | Status | Resumo e Onde |
|---|---|---|
| **1. Planejamento com IA** | ✅ Mesclada na `main` (PR #1) | [prd.md](prd.md) · [spec.md](spec.md) · [agents.md](agents.md) · [config/ranking.toml](config/ranking.toml) |
| **2. Exploração das APIs** | ✅ Feita (24/11) e mesclada (PR #2) | 23 chamadas reais, 9 amostras e 11 achados em [docs/exploracao_apis.md](docs/exploracao_apis.md) |
| **3. Camada Bronze** | ✅ Carga oficial na `production` (29/11) | 71 chamadas, ~32 MB JSON (~8 MB em disco), lote `sucesso`; cópia na `dev` ([sql/01_schemas_bronze.sql](sql/01_schemas_bronze.sql) · [src/ingestao/](src/ingestao/)) |
| **4. Camada Silver** | ✅ Mesclada (PR #5) · 🟡 Validada na `dev` | 5.571 municípios, 250.672 fatos municipais e 4.958 macro na carga de 30/11 (4.972 após incremental de 07/12). Falta aplicar na `production` ([sql/02_silver.sql](sql/02_silver.sql) · [src/transformacao/silver.py](src/transformacao/silver.py)) |
| **5. Camada Gold** | ✅ Mesclada (PR #6) · 🟡 Validada na `dev` | 338 elegíveis; Top 5: **Itajaí-SC (86,8), Betim-MG (84,6), Osasco-SP (83,6), Sorocaba-SP (81,9) e Barueri-SP (81,7)**; 84 meses macro. Falta aplicar na `production` ([sql/03_gold.sql](sql/03_gold.sql) · [src/transformacao/gold.py](src/transformacao/gold.py)) |
| **6. Automação n8n** | ✅ Mesclada (PR #7) · 🟡 Validada na `dev` | Modo incremental (5 chamadas em 19s na `dev`) + workflow de 17 nós (Docker e Windows sem Docker) + print manual. Falta ligar agendamento na `production` e capturar print agendado ([n8n/](n8n/) · [src/ingestao/incremental.py](src/ingestao/incremental.py)) |
| **7. Dashboard Streamlit** | ⏳ Pendente | Usuário `app_leitura` + 5 páginas em `src/app/` + deploy no Streamlit Cloud |
| **8. GitHub, README & Pitch** | 🔁 Em andamento contínuo | Este arquivo, consolidação de `prompts/` e pitch executivo de até 6 slides |

O squad se alinha semanalmente às segundas-feiras às 21h. Prazo, frentes, marcos e riscos: [docs/cronograma.md](docs/cronograma.md).

---

## <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExYTF5N3c1MzBmZG9sZDB4MnY2eXMzd3h6Y2U5Y2NjYXRseDI0NTliZiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/IKYAori8HlbcMknPbS/giphy.gif" alt="dados_4" width="30" height="30" /> Decisões Técnicas de Engenharia

- **Imutabilidade da Bronze (Cofre Append-Only):** `bronze.resposta_api` armazena o `payload` em `jsonb` exatamente como veio da API, acompanhado de `hash_payload` (SHA-256). Triggers no PostgreSQL (`tg_resposta_api_append_only` e `tg_resposta_api_sem_truncate`) bloqueiam `UPDATE`, `DELETE` e `TRUNCATE`. Qualquer correção de dado acontece na Silver.
- **Resiliência e Lotes nas APIs (IBGE & BCB):**
  - O IBGE retorna HTTP `500` genérico ao pedir todos os anos × todos os municípios; o coletor ([src/ingestao/ibge.py](src/ingestao/ibge.py)) divide em lotes de **1 agregado + 1 ano + `N6[all]`** e faz *fallback* automático para **27 chamadas por UF** caso ocorra erro `5xx`.
  - O BCB exige `dataInicial` e `dataFinal` com no máximo 10 anos; o coletor ([src/ingestao/bcb.py](src/ingestao/bcb.py)) usa janelas de **1 ano civil**, divide a janela ao meio em caso de HTTP `502` persistente e, apenas no modo incremental, trata HTTP `404` (*Value(s) not found*, comum em fins de semana) como "nada novo".
  - Cliente HTTP único ([src/ingestao/http.py](src/ingestao/http.py)) com `timeout=120s`, 3 retentativas (`2s`, `4s`, `8s`) e `Cache-Control: no-cache` para evitar `304` sem corpo no BCB.
- **Silver Transacional, Marca d'Água e PIB Negativo Oficial:**
  - Carga via `COPY` em tabela temporária + `INSERT ... ON CONFLICT DO UPDATE` condicionado a `id_resposta_bronze` mais recente, controlada por marca d'água em `silver.controle_carga`.
  - Todas as checagens de qualidade (contagem de municípios igual à API, zero fatos órfãos, população e área $> 0$, zero duplicatas) rodam na **mesma transação**.
  - Na exploração real, o PIB municipal de **Guamaré-RN (2012)** veio oficial como **$-19.046$ mil R$** (consumo intermediário maior que a produção em polo de petróleo). A Silver mantém o valor com aviso em log, e a Gold anula o crescimento real do PIB quando a razão é não positiva.
- **Recálculo Atômico da Gold & Parâmetros Externos:**
  - As 3 tabelas da Gold são recalculadas integralmente dentro de uma transação única (`DELETE` + `COPY` + 6 checagens de qualidade antes do commit), lendo pesos, cortes e anos-base exclusivamente de [config/ranking.toml](config/ranking.toml).
- **Isolamento `dev` vs. `production` no Neon & n8n Portável:**
  - O `.env` separa `DATABASE_URL_DEV` e `DATABASE_URL_PRODUCTION`, mantendo `DATABASE_URL=${DATABASE_URL_DEV}` por padrão e instruindo conferência via `show neon.branch_id;`.
  - O workflow do n8n ([n8n/radar_expansao_semanal.json](n8n/radar_expansao_semanal.json)) lê `RADAR_COMANDO_PIPELINE` do ambiente, rodando de forma idêntica tanto no Docker ([n8n/docker-compose.yml](n8n/docker-compose.yml)) quanto no Windows sem Docker ([n8n/iniciar_windows.ps1](n8n/iniciar_windows.ps1)).

---

## <img src="https://media2.giphy.com/media/v1.Y2lkPTc5MGI3NjExMHQ0Z3MybWZ5amhjMGhneWFhYTVmM2dudzJlbTRxcHY0ejhrYzcwdyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/YW4zs0HFfPKs4kX9H7/giphy.gif" alt="dados_5" width="30" height="30" /> Modelo de Dados (Bronze, Silver e Gold)

### <img src="https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExbW02ODRiOGs0bHlwNDduYWNqYzF0bmRlM3M1NTVlcjNxbnMzMmQyOSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/CBc1HQ44P0uXYIBUai/giphy.gif" alt="dados_5.1" width="20" height="20" /> Camadas e Tabelas (DDL em [sql/](sql/))

| Camada | Tabela | Propósito | DDL |
|---|---|---|---|
| **Bronze** | `bronze.lote_ingestao` | Registro de cada execução (`modo`, `origem_disparo`, `status`, `qtd_chamadas`, erros) | [01_schemas_bronze.sql](sql/01_schemas_bronze.sql) |
| **Bronze** | `bronze.resposta_api` | JSON bruto intacto (`jsonb`), `parametros`, `url`, `hash_payload` e `id_resposta` (chave de linhagem) | [01_schemas_bronze.sql](sql/01_schemas_bronze.sql) |
| **Silver** | `silver.dim_regiao` / `silver.dim_uf` | Regiões (5) e Estados (27) do IBGE | [02_silver.sql](sql/02_silver.sql) |
| **Silver** | `silver.dim_municipio` | 5.571 municípios (UF extraída via região imediata/intermediária, suportando `microrregiao` nula) | [02_silver.sql](sql/02_silver.sql) |
| **Silver** | `silver.dim_calendario` | Calendário diário de `01/01/2001` a `31/12/2030` | [02_silver.sql](sql/02_silver.sql) |
| **Silver** | `silver.fato_indicador_municipal` | Formato longo `(id_municipio, ano, indicador)` para `populacao`, `pib` e `area_km2` | [02_silver.sql](sql/02_silver.sql) |
| **Silver** | `silver.fato_indicador_macro` | Formato longo `(data, indicador)` para `selic_meta`, `cambio_dolar` e `ipca_mensal` | [02_silver.sql](sql/02_silver.sql) |
| **Silver** | `silver.controle_carga` | Marca d'água (`ultimo_id_resposta`) para processamento incremental | [02_silver.sql](sql/02_silver.sql) |
| **Gold** | `gold.indicadores_municipio` | 5.571 linhas com população, crescimento, PIB per capita, densidade, porte e elegibilidade | [03_gold.sql](sql/03_gold.sql) |
| **Gold** | `gold.ranking_expansao` | 338 municípios elegíveis com notas por critério, `nota_final` e posições BR/UF/Região | [03_gold.sql](sql/03_gold.sql) |
| **Gold** | `gold.contexto_macro` | Evolução mensal (jan/2020 até hoje) de Selic, câmbio, IPCA 12m e `sinal_momento` | [03_gold.sql](sql/03_gold.sql) |

### <img src="https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExbW02ODRiOGs0bHlwNDduYWNqYzF0bmRlM3M1NTVlcjNxbnMzMmQyOSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/CBc1HQ44P0uXYIBUai/giphy.gif" alt="dados_5.2" width="20" height="20" /> Mapeamento das Perguntas de Negócio (`prd.md`)

| # | Pergunta | Tabela Gold | Tela do Streamlit |
|---|---|---|---|
| **P1** | Se a rede abrir 5 academias no próximo ano, quais municípios são os melhores candidatos, e por quê? | `gold.ranking_expansao` | Ranking |
| **P2** | Quais são os 10 municípios de maior potencial em cada estado ou região? | `gold.ranking_expansao` | Ranking (filtro UF / região) |
| **P3** | Quais cidades com mais de 100 mil habitantes combinam alta densidade e alta renda (notas > 50)? | `gold.ranking_expansao` | Densidade × renda |
| **P4** | Quais cidades com mais de 100 mil habitantes têm PIB per capita acima da média do próprio estado? | `gold.indicadores_municipio` | Município |
| **P5** | Quais cidades com mais de 100 mil habitantes mais cresceram em população desde 2024? | `gold.indicadores_municipio` | Município |
| **P6** | Qual região concentra mais municípios entre os 50 primeiros do ranking? | `gold.ranking_expansao` | Ranking |
| **P7** | A Selic subiu ou caiu nos últimos 12 meses? Financiar obra e equipamentos está mais caro? | `gold.contexto_macro` | Cenário econômico |
| **P8** | A inflação (IPCA em 12 meses) está acelerando? A renda do aluno está sendo apertada? | `gold.contexto_macro` | Cenário econômico |
| **P9** | O dólar subiu nos últimos 12 meses? Montar uma unidade ficou mais caro? | `gold.contexto_macro` | Cenário econômico |
| **P10** | O momento econômico favorece expandir agora ou esperar? | `gold.contexto_macro` | Cenário econômico |

---

## <img src="https://media0.giphy.com/media/v1.Y2lkPTc5MGI3NjExbmplZXQ0ZXpxOWducmZuYzRoOW1ydHZqMWw1cWhmbmFveXV3NWI0MyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/ibR3MmyluJ83F9KwoU/giphy.gif" alt="dados_6" width="30" height="30" /> Como Usamos IA Neste Projeto

Adotamos desenvolvimento orientado à especificação (*spec-driven*) antes de escrever código, mantendo rastreabilidade completa do que a IA produziu e do que foi corrigido pelo squad:

- **[agents.md](agents.md)** (e [CLAUDE.md](CLAUDE.md)): manual de regras de engenharia, convenções de nomes em português sem acento, restrições de segurança (zero segredos no código/Git, proibição de alterar a bronze ou testar na `production`) e padrão de commits/PRs.
- **[prompts/](prompts/):** registro honesto por etapa (`01_planejamento.md` a `06_n8n.md`) documentando o prompt usado, o que a IA entregou e **os ajustes humanos feitos** (ex.: mudança de farmácias para academias, troca de Supabase para Neon, correção de `KeyError` na UF por `microrregiao` nula, tratamento de `304`/`404` no BCB e PIB municipal negativo).

*(Balanço final consolidado e `prompts/07_streamlit.md` / `08_readme.md`: `[Em breve]` na conclusão das Etapas 7 e 8.)*

---

## <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExZDM2OGVhdWJnZ2ZqYWxmZjE5eDQzajIzMWVjNzJpYWs2c2FhdnQwYyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/QoVfQlYfpr1O2NBtfb/giphy.gif" alt="dados_7" width="30" height="30" /> Fluxo Colaborativo, Git & Boas Práticas de Engenharia

### <img src="https://media0.giphy.com/media/v1.Y2lkPTc5MGI3NjExdnZ4YzV2czFuNnNta3h2bDQ1aGRxcHN6c3NyMnZnbDM0MnV0cmdkNiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/APsj6I3pHHHmaKITVK/giphy.gif" alt="dados_7.1" width="20" height="20" /> Estratégia de Branches & Pull Requests
- **Branches dedicadas por etapa:** nenhuma alteração vai direto para a `main`. Cada etapa nasce em sua própria branch, que permanece preservada no repositório como registro histórico:
  - `feature/Etapa-1-Planejamento-com-IA` (PR #1 — mesclado em 30/11)
  - `feature/Etapa-2-Exploracao-das-APIs` (PR #2 — mesclado em 30/11)
  - `feature/Etapa-3-Camada-Bronze` (PRs #3 e #4 — mesclados em 01/12 e 06/12)
  - `feature/Etapa-4-Camada-Silver` (PR #5 — mesclado em 06/12)
  - `feature/Etapa-5-Camada-Gold` (PR #6 — mesclado em 07/12)
  - `feature/Etapa-6-Automacao-n8n` (PR #7 — mesclado em 07/12)
  - `Etapa-8-readme` (evolução do README e documentação executiva)
- **Revisão por pares & Merge Commit:** todos os PRs passam por revisão de outro integrante do squad e são integrados com **merge commit** (nunca *squash*), preservando os commits individuais no histórico.
- **Alinhamento com o banco:** branches de desenvolvimento testam exclusivamente na branch `dev` do Neon (`br-raspy-darkness-…`); a branch `production` (`br-aged-frost-…`) recebe apenas cargas oficiais combinadas.

### <img src="https://media0.giphy.com/media/v1.Y2lkPTc5MGI3NjExdnZ4YzV2czFuNnNta3h2bDQ1aGRxcHN6c3NyMnZnbDM0MnV0cmdkNiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/APsj6I3pHHHmaKITVK/giphy.gif" alt="dados_7.2" width="20" height="20" />  Padrão de Commits Descritivos
Seguimos o padrão **Conventional Commits** em português e no imperativo (`<tipo>(<escopo>): <o que muda>`). Exemplos reais extraídos do `git log` deste repositório:

- `d60f853` — `feat(sql): cria tabelas da gold`
- `83cff89` — `feat(gold): calcula indicadores, ranking e contexto macro a partir da silver`
- `4cd681c` — `feat(ingestao): aceita janela sem dado do BCB na carga incremental`
- `d61484b` — `fix(n8n): usa Node 24 na imagem, minimo exigido pelo n8n 2.x`
- `381c006` — `test(silver): testa conversoes e achatamento com as amostras`
- `b620e11` — `docs(spec): registra PIB negativo, area com 3 casas e --etapas`

### <img src="https://media0.giphy.com/media/v1.Y2lkPTc5MGI3NjExdnZ4YzV2czFuNnNta3h2bDQ1aGRxcHN6c3NyMnZnbDM0MnV0cmdkNiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/APsj6I3pHHHmaKITVK/giphy.gif" alt="dados_7.3" width="20" height="20" />  Quality Gates Antes do Merge
Antes de abrir ou aprovar qualquer PR, o código precisa passar integralmente em:
- `ruff check .` (linting com regras `E`, `F`, `I`, `UP`, `B`, `SIM`)
- `ruff format --check .` (formatação padronizada em 100 colunas)
- `mypy src` (tipagem estrita com `strict = true`)
- `pytest -q` (**132 testes unitários** sem rede e sem banco usando as amostras de `docs/exploracao/amostras/`, além de **13 testes de integração** opcionais com `RODAR_INTEGRACAO=1` em transação com *rollback*)

---

## <img src="https://media2.giphy.com/media/v1.Y2lkPTc5MGI3NjExdmJrYW9jZzdidDhoN3ZwZzE1NmNmeWNoaWVhY3o5c2g4b2M5d2pwdSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/UdscJ9GmPdN7R5A0wI/giphy.gif" alt="dados_8" width="30" height="30" /> Dashboard Streamlit & Entregáveis Executivos (Etapas 7 e 8)

- **Link público no Streamlit Cloud:** `[Em breve — Etapa 7]`
- **Pitch Executivo (até 6 slides):** `[Em breve — Etapa 8]`

| Tela Planejada ([spec.md §7](spec.md#7-dashboard-streamlit)) | Perguntas Atendidas | Prévia |
|---|---|---|
| **Ranking** (Top 20, Top 5 destacado, filtros UF/região/porte) | P1, P2, P6 | `[Em breve]` |
| **Densidade × Renda** (dispersão dos elegíveis com quadrante destacado) | P3 | `[Em breve]` |
| **Município** (indicadores individuais e comparação com a média da UF) | P4, P5 | `[Em breve]` |
| **Cenário Econômico** (sinal do momento + Selic, IPCA 12m e dólar) | P7 a P10 | `[Em breve]` |
| **Como o Ranking Funciona** (critérios, pesos, limitações e última atualização) | Transparência | `[Em breve]` |

---

## <img src="https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExbWNudXA2aXQ4czczYzh6bjF1MW9lemk1dWs3enVybHMyNXE3N24xMyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/Jx3kkMqtQbfPlVbKVR/giphy.gif" alt="dados_8" width="30" height="30" /> Evidências de Execução

| Evidência | Descrição |
|---|---|
| ![Execução bem-sucedida do workflow no n8n](docs/prints/n8n_execucao_sucesso.png) | **Execução de 07/12/2026 (disparada à mão):** o banco estava em dia e o workflow encerrou em *"Nada novo"* após comparar as 5 APIs com o Neon. |
| `[Em breve]` | **Execução agendada do n8n na `production` (segunda-feira às 06:00):** captura mostrando o disparo automático semanal e atualização das camadas. |
| `[Em breve]` | **Carga oficial Silver e Gold na `production`:** validação das contagens finais e linhagem no banco de produção. |

---

## <img src="https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExNGljYTR0aWpyaWgwZG1zdmd4cWxhbmRtZHdhZWxibzVzenYxOW5nNiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/tZzr3CLspr6OSPaWTc/giphy.gif" alt="dados_9" width="30" height="30" /> Como Rodar o Projeto & Qualidade de Código

### <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExeDNpNHRmMDF2dDlhZnZtbHhjdGFrZHhlcGw2eHV0eXR1Ym5kZzlmaSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/2X8oQAALobx6ydWnxn/giphy.gif" alt="dados_9.1" width="20" height="20" />  1. Ambiente

```bash
python -m venv .venv
.venv\Scripts\activate               # Linux/Mac: source .venv/bin/activate
pip install -r requirements-dev.txt
```

### <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExeDNpNHRmMDF2dDlhZnZtbHhjdGFrZHhlcGw2eHV0eXR1Ym5kZzlmaSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/2X8oQAALobx6ydWnxn/giphy.gif" alt="dados_9.2" width="20" height="20" /> 2. Exploração das APIs (Etapa 2)

Não precisa de banco nem de chave.

```bash
python -m src.exploracao.explorar_apis
```

### <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExeDNpNHRmMDF2dDlhZnZtbHhjdGFrZHhlcGw2eHV0eXR1Ym5kZzlmaSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/2X8oQAALobx6ydWnxn/giphy.gif" alt="dados_9.3" width="20" height="20" /> 3. Banco e bronze (Etapa 3)

1. Copie o `.env.example` para `.env` (`copy` no Windows, `cp` no Linux/Mac).
2. Preencha `DATABASE_URL_DEV` e `DATABASE_URL_PRODUCTION` com as connection strings **diretas** (host sem `-pooler`) de cada branch. Elas ficam no botão *Connect* do console. Deixe `DATABASE_URL=${DATABASE_URL_DEV}`: o pipeline e os testes rodam na **`dev`**. O `.env` nunca vai para o Git.
3. As tabelas da bronze já existem nas duas branches. Num projeto Neon novo, crie-as com [sql/01_schemas_bronze.sql](sql/01_schemas_bronze.sql) pelo *SQL Editor* ou com o `psql`. O script pode rodar mais de uma vez.
4. Para testar a carga completa, das APIs até a gold (71 chamadas e cerca de 1 minuto):

   ```bash
   python -m src.pipeline --modo completo
   ```

5. Confira o resultado no Neon:

   ```sql
   select status, qtd_chamadas, finalizado_em - iniciado_em as duracao
   from bronze.lote_ingestao order by iniciado_em desc limit 1;
   ```

A bronze guarda o JSON de cada resposta exatamente como veio e não aceita `UPDATE`, `DELETE` nem `TRUNCATE`. A versão técnica está no [spec.md §9](spec.md#9-stack-e-como-rodar).

### <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExeDNpNHRmMDF2dDlhZnZtbHhjdGFrZHhlcGw2eHV0eXR1Ym5kZzlmaSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/2X8oQAALobx6ydWnxn/giphy.gif" alt="dados_9.4" width="20" height="20" /> 4. Silver (Etapa 4)

A silver transforma o JSON da bronze em modelo estrela: dimensões de região, UF, município e calendário, e fatos municipais (população, PIB e área) e macro (Selic, dólar e IPCA).

1. Crie as tabelas com [sql/02_silver.sql](sql/02_silver.sql), pelo *SQL Editor* do Neon ou com o `psql`. O script pode rodar mais de uma vez.
2. Processe a bronze que já existe, sem chamar as APIs (leva cerca de 10 segundos):

   ```bash
   python -m src.pipeline --modo completo --etapas silver
   ```

   Com `--modo incremental`, só as respostas novas da bronze são lidas. A marca d'água fica em `silver.controle_carga`.

A carga roda numa transação só. Se uma checagem de qualidade falha (municípios faltando, fato sem município, população ≤ 0, chave duplicada), nada da silver muda.

### <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExeDNpNHRmMDF2dDlhZnZtbHhjdGFrZHhlcGw2eHV0eXR1Ym5kZzlmaSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/2X8oQAALobx6ydWnxn/giphy.gif" alt="dados_9.5" width="20" height="20" /> 5. Gold (Etapa 5)

A gold tem as três tabelas que o dashboard lê, cada uma respondendo perguntas do [prd.md](prd.md#3-perguntas-de-negócio-que-o-projeto-responde):

| Tabela | Linhas | Perguntas |
|---|---|---|
| `gold.indicadores_municipio` | 5.571, uma por município | P4, P5 |
| `gold.ranking_expansao` | os elegíveis (338 hoje), com a nota de cada critério | P1, P2, P3, P6 |
| `gold.contexto_macro` | um mês por linha, de jan/2020 até hoje | P7 a P10 |

1. Crie as tabelas com [sql/03_gold.sql](sql/03_gold.sql), pelo *SQL Editor* do Neon ou com o `psql`. O script pode rodar mais de uma vez.
2. Recalcule a gold a partir da silver, sem chamar as APIs:

   ```bash
   python -m src.pipeline --modo completo --etapas gold
   ```

3. Veja o top 5:

   ```sql
   select posicao_brasil, nome_municipio, sigla_uf, nota_final
   from gold.ranking_expansao order by posicao_brasil limit 5;
   ```

Pesos, corte de população e anos-base vêm do [config/ranking.toml](config/ranking.toml). A gold é recalculada inteira numa transação: se uma checagem falha, a versão anterior continua valendo.

### <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExeDNpNHRmMDF2dDlhZnZtbHhjdGFrZHhlcGw2eHV0eXR1Ym5kZzlmaSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/2X8oQAALobx6ydWnxn/giphy.gif" alt="dados_9.6" width="20" height="20" /> 6. Automação (Etapa 6)

Toda segunda às 06:00, o n8n compara o último período de cada API com o que está no banco e, se houver novidade, roda o pipeline **incremental**: só o que é novo entra na bronze, e a silver e a gold são atualizadas em seguida.

Para rodar o incremental à mão:

```bash
python -m src.pipeline --modo incremental
```

Para subir o n8n (no Docker ou no Windows sem Docker, com `.\n8n\iniciar_windows.ps1`), importar o workflow e ligar o agendamento, siga o [n8n/README.md](n8n/README.md).

### <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExeDNpNHRmMDF2dDlhZnZtbHhjdGFrZHhlcGw2eHV0eXR1Ym5kZzlmaSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/2X8oQAALobx6ydWnxn/giphy.gif" alt="dados_9.7" width="20" height="20" /> 7. Testes e qualidade

```bash
ruff check .
ruff format --check .
mypy src
pytest -q
```

O `pytest -q` usa as amostras de `docs/exploracao/amostras/` e não acessa rede nem banco. Os testes de gravação na bronze usam a branch `dev` e só rodam se você pedir:

```bash
$env:RODAR_INTEGRACAO="1"; pytest -q     # Windows (PowerShell)
RODAR_INTEGRACAO=1 pytest -q             # Linux/Mac
```

Esses testes rodam dentro de uma transação desfeita no fim, então nada fica gravado.

---

## <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExNW42MXE1YmRyMW1kM283cDVzaDgwYXNqNWNnZXZ2Y3k1cm5jbXBuMSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/GZOpWWBRQNijCnZ40W/giphy.gif" alt="dados_10" width="30" height="30" /> Estrutura de Pastas do Repositório

```text
bussola-radar-expansao-lakehouse-AI/
├── config/
│   └── ranking.toml                 # Pesos, corte de população e janelas do ranking
├── docs/
│   ├── exploracao/
│   │   ├── amostras/                # 9 respostas JSON para testes sem rede/banco
│   │   └── resultados_exploracao.json
│   ├── prints/                      # Evidências do n8n e do dashboard
│   ├── visuais/                     # Capa do projeto e fotos do squad (team/)
│   ├── cronograma.md                # Divisão semanal e frentes do squad
│   └── exploracao_apis.md           # Os 11 achados reais das APIs IBGE e BCB
├── n8n/
│   ├── Dockerfile                   # n8n 2.x + Node 24 + Python venv
│   ├── docker-compose.yml
│   ├── iniciar_windows.ps1          # Opção local no Windows sem Docker
│   ├── radar_expansao_semanal.json  # Workflow exportado (17 nós)
│   └── README.md
├── prompts/                         # Registro do processo com IA (Etapas 1 a 6)
├── sql/
│   ├── 01_schemas_bronze.sql        # Schemas e tabelas append-only da bronze
│   ├── 02_silver.sql                # Modelo estrela + controle_carga
│   └── 03_gold.sql                  # Tabelas analíticas + grant app_leitura
├── src/
│   ├── app/                         # Dashboard Streamlit (Etapa 7)
│   ├── exploracao/                  # explorar_apis.py (Etapa 2)
│   ├── ingestao/                    # http.py, ibge.py, bcb.py, bronze.py, incremental.py
│   ├── transformacao/               # silver.py e gold.py
│   ├── config.py                    # Leitura do .env e config/ranking.toml
│   ├── db.py                        # Engine SQLAlchemy (psycopg2)
│   └── pipeline.py                  # CLI único (--modo, --origem, --etapas)
├── tests/                           # 132 testes unitários + 13 de integração
├── .env.example
├── agents.md                        # Regras da casa para qualquer IA
├── CLAUDE.md                        # Importa agents.md automaticamente
├── prd.md                           # Requisitos de negócio e perguntas P1–P10
├── pyproject.toml                   # Configuração do Ruff, Mypy (--strict) e Pytest
├── requirements.txt
├── requirements-dev.txt
└── spec.md                          # Especificação técnica completa
```

---

## <img src="https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExbjNsbTJxZjE3enBqaXdkazhmd2tvaHk3OHYwbDJnd2lobzU2bHVnNiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/d6uGi1NwMjClVJTZBH/giphy.gif" alt="dados_11" width="30" height="30" /> Equipe — Squad LegoDados

<table align="center">
  <tr>
    <td align="center" width="25%">
      <img src="docs/visuais/team/Micael.jpeg" width="120px;" alt="Foto de Micael José de Lima"/><br />
      <strong>Micael José de Lima</strong><br />
      <sub>Engenheiro de dados </sub><br /><br />
      <a href="https://github.com/micaellimaj"><img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub Micael"/></a>
      <a href="https://www.linkedin.com/in/micael-lima-data-analytics-ia-engineer/"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn Micael"/></a>
    </td>
    <td align="center" width="25%">
      <img src="docs/visuais/team/Guilherme.jpeg" width="120px;" alt="Foto de Guilherme Sobral Santos"/><br />
      <strong>Guilherme Sobral Santos</strong><br />
      <sub>Engenheiro de dados </sub><br /><br />
      <a href="https://github.com/Sobral-git"><img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub Guilherme"/></a>
      <a href="https://www.linkedin.com/in/guilherme-sobral-santos/"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn Guilherme"/></a>
    </td>
    <td align="center" width="25%">
      <img src="docs/visuais/team/Heitor.jpeg" width="120px;" alt="Foto de Heitor Graciani Nogueira"/><br />
      <strong>Heitor Graciani Nogueira</strong><br />
      <sub>Engenheiro de dados </sub><br /><br />
      <a href="https://github.com/heitorgraciani"><img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub Heitor"/></a>
      <a href="https://www.linkedin.com/in/heitor-graciani-nogueira-35201b10a/"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn Heitor"/></a>
    </td>
    <td align="center" width="25%">
      <img src="docs/visuais/team/Marlom.jpeg" width="120px;" alt="Foto de Marlon Santana da Silva Vargas"/><br />
      <strong>Marlon Santana da Silva Vargas</strong><br />
      <sub>Engenheiro de dados </sub><br /><br />
      <a href="https://github.com/Mssvargas"><img src="https://img.shields.io/badge/GitHub-181717?style=flat-square&logo=github&logoColor=white" alt="GitHub Marlon"/></a>
      <a href="https://www.linkedin.com/in/marlonssv/"><img src="https://img.shields.io/badge/LinkedIn-0A66C2?style=flat-square&logo=linkedin&logoColor=white" alt="LinkedIn Marlon"/></a>
    </td>
  </tr>
</table>

### <img src="https://media0.giphy.com/media/v1.Y2lkPTc5MGI3NjExaWM4OTI4cHBvM3E0YjZrYWUxMGRvaHloNG14NHRtcmFxODd0bGd3dyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/2ERQJUhiqRRU2vQ7wk/giphy.gif" alt="dados_11.1" width="20" height="20" /> Agradecimentos
Agradecimentos à **Xperiun** pela proposta prática do Projeto Integrador 2 e a todo o **Squad LegoDados** pela colaboração contínua entre planejamento, engenharia de dados, qualidade de código e automação.

<p align="center">
  <img src="https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExamY0YXhrNXNqdDI2YzcxOGQyN2I4ZmFwZjh2cXg2M2s5dW1ycWJobSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9Zw/xT1R9BwVj5mkcEZRkY/giphy.gif" alt="Agradecimentos" width="60%" />
</p>

<br />
<p align="center">
  <kbd>
    <b>🧱 Bloco por bloco, dado por dado: neste Natal, o Squad LegoDados entrega engenharia, IA e inteligência geográfica para transformar potencial de mercado em expansão real. 🎄</b>
  </kbd>
</p>