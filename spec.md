# Spec — Radar de Expansão

> **Especificação técnica.** Como construímos o que o [prd.md](prd.md) pede. Mudou o
> modelo, um endpoint ou uma regra? Atualize este arquivo **no mesmo pull request**.

| Campo | Valor |
|---|---|
| Versão | 0.1 — rascunho para revisão do squad |
| Data | 24/11/2026 |
| Base da exploração | [docs/exploracao_apis.md](docs/exploracao_apis.md) (chamadas reais em 24/11/2026) |
| Banco | Neon, projeto do squad (criado na conta do Micael), banco `neondb` |

---

## 1. Arquitetura

```mermaid
flowchart LR
    subgraph Fontes["APIs públicas"]
        IBGE["IBGE<br/>localidades + agregados<br/>(população, PIB, área, IPCA)"]
        BCB["Banco Central SGS<br/>(Selic 432, dólar 10813)"]
    end

    subgraph Neon["Neon · PostgreSQL (branch production)"]
        B[("bronze<br/>JSON como veio")]
        S[("silver<br/>modelo estrela")]
        G[("gold<br/>pronto para consumo")]
    end

    N8N["n8n<br/>toda segunda 06:00"] -->|"python -m src.pipeline<br/>--modo incremental"| ING["src/ingestao"]
    IBGE --> ING
    BCB --> ING
    ING --> B
    B --> SIL["src/transformacao/silver.py"] --> S
    S --> GLD["src/transformacao/gold.py"] --> G
    G --> APP["Streamlit Cloud<br/>src/app"]
```

| Camada | O que guarda | Regra de ouro |
|---|---|---|
| **bronze** | A resposta da API exatamente como veio, em `jsonb`, com fonte, endpoint, parâmetros e horário | Só se acrescenta. Nunca se altera nem se apaga. É daqui que se reconstrói tudo sem chamar a API de novo. |
| **silver** | O dado achatado, tipado e sem duplicidade, em modelo estrela | O dado passa a ser "o que o negócio entende": número é número, ausente é nulo, códigos conectam as fontes. |
| **gold** | Três tabelas, cada uma respondendo perguntas do prd.md | Tabela sem pergunta no prd.md não entra. |

## 2. Fontes e endpoints

Todos os endpoints abaixo foram testados em 24/11/2026. Os números de períodos são os
daquela data.

### 2.1 IBGE — `https://servicodados.ibge.gov.br/api`

| Dado | Endpoint | Parâmetros | Lote | Chamadas na carga completa |
|---|---|---|---|---:|
| Regiões | `/v1/localidades/regioes` | — | 1 chamada | 1 |
| Estados | `/v1/localidades/estados` | — | 1 chamada | 1 |
| Municípios | `/v1/localidades/municipios` | — | 1 chamada (5.571 municípios) | 1 |
| Períodos disponíveis | `/v3/agregados/{agregado}/periodos` | agregado ∈ {6579, 5938, 7060} | consulta de controle, **não vai para a bronze** | 3 |
| População estimada | `/v3/agregados/6579/periodos/{ano}/variaveis/9324` | `localidades=N6[all]` | 1 por ano | 22 |
| PIB dos Municípios (mil R$) | `/v3/agregados/5938/periodos/{ano}/variaveis/37` | `localidades=N6[all]` | 1 por ano | 22 |
| Área territorial (km², Censo 2022) | `/v3/agregados/4714/periodos/2022/variaveis/6318` | `localidades=N6[all]` | 1 chamada (período único) | 1 |
| IPCA variação mensal (%) | `/v3/agregados/7060/periodos/{AAAA01}-{AAAA12}/variaveis/63` | `localidades=N1[all]` | 1 por ano, de 2020 em diante | 7 |

### 2.2 Banco Central — `https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados`

| Dado | Código | Parâmetros | Lote | Chamadas na carga completa |
|---|---:|---|---|---:|
| Meta da Selic (% a.a.) | 432 | `formato=json&dataInicial=dd/MM/aaaa&dataFinal=dd/MM/aaaa` | 1 por ano civil, de 2019 em diante | 8 |
| Dólar comercial, compra (R$/US$) | 10813 | idem | 1 por ano civil, de 2019 em diante | 8 |

Selic e dólar começam em 2019 para que a variação em 12 meses já exista em janeiro de 2020,
o primeiro mês do IPCA na tabela 7060.

**Carga completa: 71 chamadas, cerca de 1 minuto, 32 MB de JSON e cerca de 8 MB em disco
na bronze** (o Postgres comprime o `jsonb`). Medido na primeira carga, na branch `dev`, em
29/11/2026. O BCB às vezes leva cerca de 20 s por chamada, e aí a carga passa de 5 minutos.

### 2.3 Como lidamos com os limites das APIs

| Limite (confirmado na exploração) | Estratégia |
|---|---|
| IBGE: pedir todos os anos × todos os municípios devolve **HTTP 500 genérico** (`"Internal server error"`), sem dizer que foi o volume | O lote padrão é **um agregado + um ano + `N6[all]`**, cerca de 5.571 valores, 0,7 MB e 1 a 3 s. Se esse lote falhar com 5xx depois das retentativas, ele é **dividido em 27 chamadas, uma por UF** (`N6[N3[{id_uf}]]`). |
| BCB: série diária sem `dataInicial` ou com janela acima de 10 anos devolve **HTTP 406** | Janelas de **1 ano civil**, sempre com as duas datas. |
| BCB: janela de 10 anos às vezes devolve **HTTP 502** (instabilidade do servidor, não regra da API) | Retentativa. Se o 502 persistir, a janela é dividida ao meio. |
| Timeout e erros temporários das duas APIs | `timeout=120 s` e 3 retentativas com espera de 2, 4 e 8 s para timeout, 429 e 5xx. Erro 4xx que não seja 429 falha na hora, porque indica parâmetro errado. |

Cada chamada com sucesso grava uma linha na bronze. Cada execução grava uma linha em
`bronze.lote_ingestao` com o resultado, para o n8n e para a auditoria.

## 3. Modelo de dados

Convenção de nomes no [agents.md](agents.md#convenções-de-nomes). O DDL da bronze está em
[sql/01_schemas_bronze.sql](sql/01_schemas_bronze.sql). As DDLs da silver e da gold ficam em
`sql/02_silver.sql` e `sql/03_gold.sql` (Etapas 4 e 5) e devem bater com as tabelas abaixo.

### 3.1 Bronze

**`bronze.lote_ingestao`**: uma linha por execução do pipeline.

| Coluna | Tipo | Descrição |
|---|---|---|
| `id_lote` | `uuid` PK | Gerado no início da execução |
| `modo` | `text` | `completo` ou `incremental` |
| `origem_disparo` | `text` | `manual` ou `n8n` |
| `iniciado_em` / `finalizado_em` | `timestamptz` | Início e fim |
| `status` | `text` | `em_andamento`, `sucesso` ou `falha` |
| `qtd_chamadas` | `integer` | Chamadas com sucesso gravadas |
| `mensagem_erro` | `text` | Preenchido em caso de falha |

**`bronze.resposta_api`**: uma linha por chamada com sucesso. **Append-only**: um trigger
bloqueia `UPDATE`, `DELETE` e `TRUNCATE`.

| Coluna | Tipo | Descrição |
|---|---|---|
| `id_resposta` | `bigint` identity PK | Chave da linhagem: silver e gold apontam para ela |
| `id_lote` | `uuid` FK | Execução que trouxe a resposta |
| `fonte` | `text` | `IBGE` ou `BCB` |
| `endpoint` | `text` | Modelo do caminho, ex.: `/v3/agregados/{agregado}/periodos/{periodo}/variaveis/{variavel}` |
| `parametros` | `jsonb` | Valores usados, ex.: `{"agregado": 6579, "variavel": 9324, "periodo": "2026", "localidades": "N6[all]"}` |
| `url` | `text` | URL completa chamada |
| `status_http` | `smallint` | Status da resposta |
| `payload` | `jsonb` | **O JSON inteiro, sem nenhuma alteração** |
| `hash_payload` | `char(64)` | SHA-256 do corpo, para saber se uma nova ingestão trouxe algo diferente |
| `ingerido_em` | `timestamptz` | Data e hora da ingestão |

### 3.2 Silver: modelo estrela

```mermaid
erDiagram
    dim_regiao ||--o{ dim_uf : contem
    dim_uf ||--o{ dim_municipio : contem
    dim_municipio ||--o{ fato_indicador_municipal : mede
    dim_calendario ||--o{ fato_indicador_municipal : "data_referencia"
    dim_calendario ||--o{ fato_indicador_macro : data
```

**`silver.dim_regiao`**

| Coluna | Tipo | Descrição |
|---|---|---|
| `id_regiao` | `smallint` PK | Código IBGE (1 = Norte … 5 = Centro-Oeste) |
| `sigla_regiao` | `text` | N, NE, SE, S, CO |
| `nome_regiao` | `text` | |

**`silver.dim_uf`**

| Coluna | Tipo | Descrição |
|---|---|---|
| `id_uf` | `smallint` PK | Código IBGE de 2 dígitos (31 = MG) |
| `sigla_uf` | `char(2)` único | |
| `nome_uf` | `text` | |
| `id_regiao` | `smallint` FK | |

**`silver.dim_municipio`**

| Coluna | Tipo | Descrição |
|---|---|---|
| `id_municipio` | `integer` PK | Código IBGE de 7 dígitos |
| `nome_municipio` | `text` | |
| `id_uf` | `smallint` FK | Os 2 primeiros dígitos de `id_municipio` |
| `id_regiao_imediata` / `nome_regiao_imediata` | `integer` / `text` | Divisão regional do IBGE de 2017 |
| `id_regiao_intermediaria` / `nome_regiao_intermediaria` | `integer` / `text` | |
| `id_resposta_bronze` | `bigint` | Linhagem |
| `carregado_em` | `timestamptz` | |

**`silver.dim_calendario`**: gerada por código, de 01/01/2001 a 31/12/2030.

| Coluna | Tipo | Descrição |
|---|---|---|
| `data` | `date` PK | |
| `ano`, `trimestre`, `mes` | `smallint` | |
| `ano_mes` | `integer` | 202611 |
| `nome_mes` | `text` | janeiro … dezembro |
| `dia_semana_iso` | `smallint` | 1 = segunda … 7 = domingo |
| `eh_dia_util` | `boolean` | Segunda a sexta (feriados não considerados) |

**`silver.fato_indicador_municipal`**: uma linha por município, ano e indicador (formato
longo, ou seja, "localidade + período + valor").

| Coluna | Tipo | Descrição |
|---|---|---|
| `id_municipio` | `integer` FK | |
| `ano` | `smallint` | |
| `data_referencia` | `date` FK calendário | Convenção: 1º de janeiro do `ano` |
| `indicador` | `text` | `populacao`, `pib` ou `area_km2` |
| `valor` | `numeric(20,3)` | **Nulo** quando a API mandou `...`, `..`, `-` ou `X`. 3 casas porque a área vem com 3 decimais (ex.: 7067.127 km²) |
| `unidade` | `text` | `pessoas`, `mil_reais` ou `km2` |
| `id_agregado`, `id_variavel` | `integer` | 6579/9324, 5938/37 ou 4714/6318 |
| `id_resposta_bronze` | `bigint` | Linhagem |
| `carregado_em` | `timestamptz` | |
| **PK** | | `(id_municipio, ano, indicador)` |

**`silver.fato_indicador_macro`**: uma linha por data e indicador.

| Coluna | Tipo | Descrição |
|---|---|---|
| `data` | `date` FK calendário | Diária para Selic e dólar; 1º dia do mês para o IPCA |
| `indicador` | `text` | `selic_meta`, `cambio_dolar` ou `ipca_mensal` |
| `valor` | `numeric(12,4)` | |
| `unidade` | `text` | `pct_aa`, `reais_por_dolar` ou `pct_mes` |
| `fonte` | `text` | `BCB` ou `IBGE` |
| `codigo_origem` | `text` | `432`, `10813` ou `7060/63` |
| `id_resposta_bronze` | `bigint` | Linhagem |
| `carregado_em` | `timestamptz` | |
| **PK** | | `(data, indicador)` |

**`silver.controle_carga`**: a marca d'água da carga incremental. Tem uma linha por tabela
de destino.

| Coluna | Tipo | Descrição |
|---|---|---|
| `tabela_destino` | `text` PK | Ex.: `fato_indicador_municipal` |
| `ultimo_id_resposta` | `bigint` | Maior `id_resposta` da bronze já processado |
| `atualizado_em` | `timestamptz` | |

### 3.3 Gold

As três tabelas estão em [sql/03_gold.sql](sql/03_gold.sql) e são calculadas por
[src/transformacao/gold.py](src/transformacao/gold.py). Os números são guardados com as
casas decimais do DDL: notas com 1 casa, percentuais com 3, valores em reais com 2.

**`gold.indicadores_municipio`**: uma linha por município (5.571). Responde P4 e P5.

| Coluna | Tipo | Regra |
|---|---|---|
| `id_municipio`, `nome_municipio`, `sigla_uf`, `nome_uf`, `nome_regiao` | | Das dimensões |
| `ano_populacao` | `smallint` | Ano mais recente com população |
| `populacao` | `integer` | |
| `crescimento_pop_aa_pct` | `numeric` | `((pop_ano_recente / pop_2024) ^ (1 / (ano_recente − 2024)) − 1) × 100`, ver §4.2 |
| `ano_pib` | `smallint` | Ano mais recente com PIB |
| `pib_mil_reais` | `numeric` | |
| `ano_populacao_per_capita` | `smallint` | Ano da população usada no denominador, ver §4.2 |
| `pib_per_capita_reais` | `numeric` | `pib_mil_reais × 1000 / população do ano_populacao_per_capita` |
| `pib_per_capita_media_uf_reais` | `numeric` | Soma do PIB da UF ÷ soma da população da UF |
| `pib_per_capita_acima_media_uf` | `boolean` | P4 |
| `crescimento_pib_real_aa_pct` | `numeric` | Ver §4.2 |
| `area_km2` | `numeric` | Área territorial do Censo 2022 |
| `densidade_hab_km2` | `numeric` | `populacao / area_km2`, ver §4.2 |
| `porte` | `text` | `ate_50_mil`, `50_a_100_mil`, `100_a_500_mil`, `acima_500_mil` |
| `eh_elegivel` | `boolean` | População igual ou acima do mínimo do `config/ranking.toml` (sem teto) e os 5 indicadores preenchidos |
| `id_resposta_populacao`, `id_resposta_pib` | `bigint` | Linhagem até a bronze |
| `atualizado_em` | `timestamptz` | |

**`gold.ranking_expansao`**: uma linha por município elegível (338 hoje). Responde P1, P2,
P3 e P6.

| Coluna | Tipo | Regra |
|---|---|---|
| `posicao_brasil`, `posicao_uf`, `posicao_regiao` | `integer` | Ordem por `nota_final` desc; empate → maior população |
| `id_municipio`, `nome_municipio`, `sigla_uf`, `nome_regiao` | | |
| `pib_per_capita_reais`, `populacao`, `densidade_hab_km2`, `crescimento_pop_aa_pct`, `crescimento_pib_real_aa_pct` | | Os valores que geraram as notas, para justificar |
| `nota_poder_compra`, `nota_mercado`, `nota_densidade`, `nota_crescimento`, `nota_dinamismo` | `numeric(5,1)` | `percent_rank() × 100` entre os elegíveis |
| `nota_final` | `numeric(5,1)` | Soma ponderada pelos pesos do `config/ranking.toml` |
| `versao_criterios` | `text` | Ex.: `academias-v1`, lido do toml |
| `calculado_em` | `timestamptz` | |

**`gold.contexto_macro`**: uma linha por mês, de jan/2020 até o mês corrente. Responde
P7 a P10.

| Coluna | Tipo | Regra |
|---|---|---|
| `mes` | `date` PK | 1º dia do mês |
| `selic_meta_fim_mes_pct` | `numeric` | Último valor do mês |
| `cambio_medio_mes` | `numeric` | Média dos dias com cotação |
| `cambio_fim_mes` | `numeric` | Última cotação do mês |
| `ipca_mensal_pct` | `numeric` | |
| `ipca_12m_pct` | `numeric` | `(Π(1 + ipca_mensal/100) nos últimos 12 meses − 1) × 100` |
| `var_selic_12m_pp` | `numeric` | Selic do fim do mês − Selic de 12 meses antes, em pontos percentuais |
| `var_cambio_12m_pct` | `numeric` | `(cambio_medio_mes / cambio_medio de 12 meses antes − 1) × 100` |
| `teste_juros_ok`, `teste_inflacao_ok`, `teste_cambio_ok` | `boolean` | Regras do prd.md §4.3 |
| `sinal_momento` | `text` | `favoravel`, `neutro` ou `cautela`. Nulo se faltar algum dos três indicadores no mês |
| `eh_mes_completo` | `boolean` | Falso para o mês corrente |
| `atualizado_em` | `timestamptz` | |

### 3.4 Linhagem: da gold até a bronze

```sql
-- De onde veio a população de um município no ranking?
select r.nome_municipio, f.ano, f.valor, b.id_resposta, b.url, b.ingerido_em
from gold.ranking_expansao r
join gold.indicadores_municipio i using (id_municipio)
join silver.fato_indicador_municipal f
  on f.id_municipio = i.id_municipio and f.ano = i.ano_populacao and f.indicador = 'populacao'
join bronze.resposta_api b on b.id_resposta = f.id_resposta_bronze
where r.posicao_brasil = 1;
```

## 4. Regras de transformação

### 4.1 Bronze → silver

1. **Escolher a resposta vigente.** Para cada combinação de `fonte + endpoint + parametros`,
   usar a resposta com o maior `ingerido_em`. As anteriores ficam na bronze como histórico.
2. **Achatar o JSON do IBGE.** `payload[*].resultados[*].series[*]` traz `localidade.id` e
   `serie {periodo: valor}`. Cada par vira uma linha `(id_localidade, periodo, valor)`.
3. **Valores ausentes viram nulo.** `...` (não disponível), `..` (não se aplica), `-` e `X`
   (sigilo) → `NULL`. A linha é mantida com valor nulo, para sabermos que a API informou
   ausência. Na exploração, `...` apareceu em municípios que ainda não existiam no ano
   pedido (ex.: Boa Esperança do Norte–MT, criado em 2025).
4. **Tipos.** Valores chegam como texto (`"22724"`, `"13.75"`) e viram `numeric`. Data do
   BCB `dd/MM/aaaa` → `date`. Período do IBGE `AAAA` → `smallint`; `AAAAMM` → `date` no
   1º dia do mês. Código de localidade chega como texto e vira `integer`.
5. **Códigos que conectam as fontes.** `id_municipio` tem 7 dígitos; `id_uf` são os 2
   primeiros; `id_regiao` é o 1º. A UF do município vem de
   `regiao-imediata → regiao-intermediaria → UF`, e não de `microrregiao`, que chega
   **nula** em município criado depois de 2017.
6. **Selic sem futuro.** A série 432 traz datas futuras (até a próxima reunião do Copom). Na
   silver ficam só as datas menores ou iguais à data da ingestão.
7. **Sem duplicidade.** As chaves primárias da silver impedem duplicatas. A carga faz
   `INSERT … ON CONFLICT DO UPDATE` quando a linha vem de uma resposta mais nova.
8. **Área só do Censo 2022.** O agregado 4714 tem um único período (2022). A área vira uma
   linha `indicador = 'area_km2'`, `ano = 2022`. O município criado em 2025 não tem área
   e fica com densidade nula.
9. **Checagens depois da carga** (falham o pipeline se não passarem):
   - quantidade de municípios na dimensão igual à da API;
   - nenhum fato com município fora da dimensão;
   - população e área maiores que zero quando não nulas;
   - nenhuma chave duplicada.

   A silver inteira roda numa transação só: se uma checagem falha, nada da silver muda.
   **PIB menor ou igual a zero não bloqueia.** O IBGE publica PIB municipal negativo,
   por exemplo em Guamaré-RN em 2012 (−19.046 mil R$), num polo de petróleo cujo consumo
   intermediário superou a produção. O valor fica como veio e o pipeline registra um aviso
   no log. Decisão de 30/11/2026, porque o dado oficial contradizia a regra anterior
   (PIB > 0). O ranking não é afetado: a gold usa o PIB de 2019 e do ano mais recente.

### 4.2 Silver → gold

1. **Recalculada inteira a cada execução**, dentro de uma transação. A gold é pequena
   (cerca de 6.300 linhas) e derivada; recalcular é mais simples e seguro que atualizar
   aos pedaços.
2. **Crescimento da população só a partir de 2024.** As estimativas anteriores ao Censo
   2022 têm outra base: a série nacional cai de 213,3 mi (2021) para 212,6 mi (2024) sem
   queda real. `ano_base_crescimento = 2024` fica no `config/ranking.toml`.
3. **Denominador do PIB per capita.** Usa a população do mesmo ano do PIB, se existir. Se
   não existir (não há estimativa para 2007, 2010, 2022 e 2023), usa o **ano disponível
   mais próximo e posterior**. Hoje: PIB 2023 ÷ população 2024. Quando o PIB 2024 sair, a
   regra passa a usar a população 2024 sem mudar código.
4. **Crescimento real do PIB.**
   `fator_ipca = Π(1 + ipca_mensal/100)` de jan/(ano_base+1) a dez/(ano_pib);
   `crescimento_pib_real_aa_pct = (((pib_ano_pib / pib_ano_base) / fator_ipca) ^ (1 / (ano_pib − ano_base)) − 1) × 100`,
   com `ano_base = 2019`. O ano de 2019 evita usar 2020, da pandemia, como base.
5. **Densidade.** `densidade_hab_km2 = populacao do ano mais recente / area_km2 (2022)`. A
   área não muda de um ano para outro, então a densidade acompanha a população recente.
6. **Notas e nota final:** prd.md §4.2, com pesos e limites lidos do `config/ranking.toml`.
   - A nota de cada critério é o `percent_rank()` entre os elegíveis, em ordem crescente
     (o maior valor leva 100). Empate leva a mesma nota.
   - A nota final soma as notas **sem arredondar** e só então é arredondada para 1 casa,
     com "meio para cima".
   - A ordem segue a nota final arredondada, que é a que aparece na tela. No empate, vence
     a maior população; persistindo, o menor `id_municipio`.
   - `posicao_uf` e `posicao_regiao` seguem a mesma ordem dentro de cada grupo.
7. **Sinal do momento:** prd.md §4.3.
   - Cada teste é nulo se faltar o dado do mês ou o de 12 meses antes, e o sinal é nulo se
     algum teste for nulo.
   - O IPCA sai por volta do dia 10 do mês seguinte, então o mês corrente e o anterior
     costumam ficar sem sinal. O Streamlit mostra o **último mês com sinal preenchido**.
8. **PIB zero ou negativo** (spec §4.1, item 9). O PIB per capita fica como a conta dá,
   negativo se for o caso. O crescimento real do PIB fica **nulo**, porque não existe raiz
   de razão negativa. Sem esse indicador, o município não é elegível.
9. **Elegível** = população do ano mais recente igual ou acima de
   `elegibilidade.populacao_min` **e** os 5 indicadores das notas preenchidos. Na
   simulação com os dados de 01/12/2026, os 338 municípios com 100 mil habitantes ou mais
   tinham os 5 indicadores.
10. **Checagens depois da carga** (falham o pipeline e desfazem a gold inteira):
    - `indicadores_municipio` com a mesma quantidade de linhas da `dim_municipio`;
    - `ranking_expansao` com todos os elegíveis, e não vazio;
    - `posicao_brasil` de 1 a n, sem buraco;
    - notas entre 0 e 100;
    - `contexto_macro` sem mês faltando.

## 5. Carga de dados novos (incremental)

| Fonte | Como sabe o que é novo | O que busca |
|---|---|---|
| IBGE localidades | Não verifica: são 3 chamadas pequenas | Sempre as 3. A silver faz *upsert*, então um município novo entra sozinho. |
| IBGE área (4714) | Período único (2022) | Só na carga completa; o incremental não busca de novo |
| IBGE agregados | `GET /periodos` comparado com os períodos já gravados na bronze (`parametros->>'periodo'`), só de lotes com `status = 'sucesso'` | Só os anos que ainda não estão na bronze. No IPCA, a janela do ano muda a cada mês novo (`202601-202609` → `202601-202610`), e o ano inteiro é buscado de novo |
| BCB | Maior `data` da série na silver | De `max(data) + 1` até hoje, em janelas de 1 ano. Janela sem nenhuma data devolve **HTTP 404** (`Value(s) not found`), por exemplo num fim de semana sem cotação do dólar: no incremental, isso é "nada novo" e não falha |
| Silver | `silver.controle_carga.ultimo_id_resposta` | Só as respostas da bronze com `id_resposta` maior. Com `--modo completo`, a marca d'água é ignorada e a bronze inteira é reprocessada (as respostas são gravadas por cima, sem duplicar). |
| Gold | — | Sempre recalculada inteira |

Se nada mudou, a execução termina com `status = sucesso` e `qtd_chamadas` só das
localidades. Rodar duas vezes seguidas **não pode duplicar nada** (idempotência).

## 6. Automação (n8n)

1. **Schedule Trigger**: toda segunda-feira às 06:00 (America/Sao_Paulo).
2. **Postgres**: lê o último período salvo de cada indicador (silver).
3. **HTTP Request**: IBGE `/periodos` (6579, 5938, 7060) e BCB com a janela dos **últimos
   10 dias** (432, 10813), sempre com `dataInicial` e `dataFinal`. O `/dados/ultimos/1` foi
   descartado: em 01/12/2026, o da Selic devolveu **304 sem corpo** para o `fetch` do Node,
   que é o motor HTTP do n8n, mesmo com `Cache-Control: no-cache`. A janela responde 200 e
   ainda corta as datas futuras da Selic.
4. **Code + IF**: existe período ou data mais nova que a do banco? A lista do que é novo
   fica no item, para o print.
5. **Execute Command** (se sim): `python -m src.pipeline --modo incremental --origem n8n`,
   que busca só o que é novo (§5) e atualiza bronze, silver e gold. O início do comando
   (pasta e Python) vem da variável `RADAR_COMANDO_PIPELINE`, para o mesmo workflow rodar
   no Docker e no Windows. Código de saída diferente de zero leva ao nó de falha.
6. **Postgres**: confere a última linha de `bronze.lote_ingestao` com `origem_disparo =
   'n8n'` (status `sucesso`) e traz o top 5 da gold.
7. **Resumo** da execução (novidades, chamadas e top 5). Sem notificação por e-mail por
   enquanto.

**Hospedagem:** n8n local, de dois jeitos. O enunciado não exige Docker.
- **A. Docker**, reaproveitando a montagem da Fase 1 ([n8n/Dockerfile](n8n/Dockerfile) e
  [n8n/docker-compose.yml](n8n/docker-compose.yml)):
  - **Imagem:** base Debian com Node 24, n8n pelo `npm` e Python com o `requirements.txt`
    em `/opt/venv`. A imagem oficial do n8n é *hardened*, sem gerenciador de pacotes nem
    Python.
  - **Código:** o repositório é montado em `/opt/radar`, somente leitura.
- **B. Windows sem Docker** ([n8n/iniciar_windows.ps1](n8n/iniciar_windows.ps1)), para
  máquina sem administrador ou sem virtualização: n8n pelo `npm` (Node 24 ou mais) e o
  pipeline com o `.venv` do próprio repositório. Os dados do n8n ficam em
  `%USERPROFILE%\.n8n-radar`.
- **Banco:** o pipeline usa o `DATABASE_URL_N8N` do `.env`. A credencial Postgres do n8n
  usa a conexão **direta** do Neon, banco `neondb`, SSL `require`, e precisa apontar para
  a **mesma branch**.

O *Execute Command* vem desabilitado no n8n 2.x (`NODES_EXCLUDE`), e os nós não leem
variáveis de ambiente (`N8N_BLOCK_ENV_ACCESS_IN_NODE`). As duas opções religam o nó com
`NODES_EXCLUDE=[]`, como na Fase 1, e liberam a leitura com
`N8N_BLOCK_ENV_ACCESS_IN_NODE=false`. A instância é local e de um usuário só.

O workflow exportado fica em [n8n/radar_expansao_semanal.json](n8n/radar_expansao_semanal.json),
com o passo a passo em [n8n/README.md](n8n/README.md) e o print de uma execução
bem-sucedida em `docs/prints/`.

## 7. Dashboard (Streamlit)

Lê **somente a gold**, com um usuário de banco só de leitura. Segue *Storytelling com Dados*:
título que declara a mensagem, rótulo direto, nada de pizza, medidor, 3D ou eixo
secundário. O tema é escuro e usa a paleta LegoDados (fundo `#05132E`, cards `#0B224A`, bordas
`#1A3A6E`, cor primária e destaque em verde `#00C853`, barras secundárias em verde
`#0E6B37`, vermelho `#E61C24` reservado para alertas). As cores ficam em `src/app/constantes.py` e em
`.streamlit/config.toml`. O logo do squad aparece no topo da barra lateral.

| Página | Conteúdo | Perguntas |
|---|---|---|
| Ranking | Frase-resumo ("Os 5 melhores candidatos são…"), barras horizontais do top 20 com o top 5 destacado, filtros de UF, região e porte, tabela com as notas por critério | P1, P2, P6 |
| Densidade × renda | Dispersão das cidades elegíveis (densidade × PIB per capita), cinza com o top 5 destacado e rótulo direto; quadrante "denso e rico" sombreado | P3 |
| Município | Seleção do município: população, densidade, PIB, PIB per capita contra a média da UF, crescimento, histórico da população | P4, P5 |
| Cenário econômico | Sinal do momento em uma frase e três gráficos pequenos lado a lado (Selic, IPCA 12m, dólar), um eixo cada | P7–P10 |
| Como o ranking funciona | Critérios, pesos, fórmula, limitações, fontes e data da última atualização | — |

- **Conexão:** `DATABASE_URL_APP`, a string **pooled** do Neon com o usuário `app_leitura`.
  Fica em `st.secrets` no Streamlit Cloud e no `.env` localmente.
- **Cache:** `st.cache_data(ttl=3600)`.
- **Usuário de leitura:**
  ```sql
  create role app_leitura login password '<definir fora do Git>';
  grant usage on schema gold to app_leitura;
  grant select on all tables in schema gold to app_leitura;
  alter default privileges in schema gold grant select on tables to app_leitura;
  ```
  Use uma senha longa e aleatória: o Neon recusa senha fraca em role criada por SQL.

## 8. Organização do código

```text
src/
├── config.py                 # lê .env e config/ranking.toml
├── db.py                     # engine SQLAlchemy
├── pipeline.py               # CLI: --modo completo|incremental --origem manual|n8n
├── exploracao/
│   └── explorar_apis.py      # Etapa 2 (pronto)
├── ingestao/
│   ├── tipos.py              # RespostaColetada (o que vira uma linha da bronze)
│   ├── http.py               # GET com timeout e retentativa
│   ├── ibge.py               # localidades + agregados em lotes
│   ├── bcb.py                # séries em janelas anuais
│   └── bronze.py             # grava resposta_api e lote_ingestao
├── transformacao/
│   ├── silver.py
│   └── gold.py
└── app/
    └── streamlit_app.py
tests/                        # pytest com as amostras de docs/exploracao/amostras
```

## 9. Stack e como rodar

| Peça | Escolha |
|---|---|
| Linguagem | Python 3.11+ |
| Ingestão | `requests` |
| Transformação | `pandas` + SQL |
| Banco | Neon (PostgreSQL serverless), banco `neondb`, schemas `bronze`, `silver`, `gold` |
| Acesso ao banco | SQLAlchemy 2 + `psycopg2-binary`. O SQLAlchemy 2.1 assume o driver `psycopg` (v3) para `postgresql://`, por isso o `src/db.py` troca o prefixo para `postgresql+psycopg2://` |
| Automação | n8n (Docker) |
| Dashboard | Streamlit + Plotly, publicado no Streamlit Cloud |
| Qualidade | Ruff, mypy `--strict`, pytest |

```bash
python -m venv .venv
.venv\Scripts\activate               # Windows  (Linux/Mac: source .venv/bin/activate)
pip install -r requirements-dev.txt
copy .env.example .env               # preencher DATABASE_URL e DATABASE_URL_APP (Linux/Mac: cp)

# Etapa 2: exploração (não precisa de banco)
python -m src.exploracao.explorar_apis

# Etapa 3: criar schemas e bronze (ou colar o arquivo no SQL Editor do Neon)
psql "%DATABASE_URL%" -f sql/01_schemas_bronze.sql

# Etapas 3 e 4: APIs -> bronze -> silver (--etapas escolhe quais rodar)
python -m src.pipeline --modo completo

# Etapa 4: criar a silver e processar a bronze que já existe, sem chamar as APIs
psql "%DATABASE_URL%" -f sql/02_silver.sql
python -m src.pipeline --modo completo --etapas silver

# Etapa 5: criar a gold e recalculá-la a partir da silver (cerca de 10 s)
psql "%DATABASE_URL%" -f sql/03_gold.sql
psql "%DATABASE_URL%" -f sql/04_gold_historico_populacao.sql  # view usada pelo Streamlit
python -m src.pipeline --modo completo --etapas gold

# Etapa 6: só o que é novo, de ponta a ponta (é o que o n8n chama)
python -m src.pipeline --modo incremental

# Etapa 7
streamlit run src/app/streamlit_app.py
```

### 9.1 Neon: conexões e branches

| Conexão | Para quê | Host (botão **Connect** do console) |
|---|---|---|
| **Direta** (`DATABASE_URL`) | Pipeline, DDL e n8n: transações longas e `INSERT` em lote | `ep-….<regiao>.aws.neon.tech` |
| **Pooled** (`DATABASE_URL_APP`) | Streamlit: muitas conexões curtas | `ep-…-pooler.<regiao>.aws.neon.tech` |

- As duas exigem `?sslmode=require` no fim da URL.
- O formato `postgresql://…` serve para o `psql` e para o SQLAlchemy. O `src/db.py` força o
  driver `psycopg2` (ver §9).
- **Branches:** a `production` (a branch *Default* do projeto) recebe a carga do n8n e
  alimenta o Streamlit. Para desenvolver e testar, use a branch `dev`, criada a partir da
  `production`: ela nasce com uma cópia do banco na hora. Estragou? *Reset from parent* e
  recomeça.
- **No `.env`, cada branch tem a sua variável** (`DATABASE_URL_DEV` e
  `DATABASE_URL_PRODUCTION`). O código lê só o `DATABASE_URL`, que aponta para a dev:
  `DATABASE_URL=${DATABASE_URL_DEV}`. Para a carga oficial, troque `DEV` por `PRODUCTION`
  e depois volte.
- **Confira a branch antes de gravar.** O nome do projeto (`withered-band-…`) aparece no
  console e engana. A branch certa se confirma pelo SQL:
  `show neon.branch_id;` (a `production` é `br-aged-frost-…` e a `dev` é
  `br-raspy-darkness-…`).
- **O compute dorme** depois de cerca de 5 minutos sem uso no plano gratuito. A primeira
  consulta depois disso demora um pouco mais, e o `st.cache_data` esconde isso de quem usa
  o dashboard.
- **Neon Auth** (a aba de autenticação do console) **não é usado**: o dashboard é público e
  só lê a gold.
- **Plano gratuito:** 0,5 GB de armazenamento por projeto. A bronze completa ocupa cerca de
  8 MB em disco por carga completa.

## 10. Testes e qualidade

- **Unitários (pytest)**, com as amostras de `docs/exploracao/amostras/`, sem chamar API nem
  banco: achatar JSON do IBGE, converter `...` para nulo, converter data do BCB, cálculo do
  crescimento anual, densidade, percentil e nota final.
- **Integração com o banco** (`tests/test_bronze.py`): só roda com `RODAR_INTEGRACAO=1` e
  usa a branch `dev` do Neon. Cada teste roda dentro de uma transação desfeita no fim, então
  nada fica gravado na bronze. O rollback não devolve os números da sequência, então os
  `id_resposta` pulam alguns valores depois dos testes.
- **Checagens de dados** (§4.1, item 9, e §4.2, item 10) rodam dentro do pipeline.
- **Conferência cruzada:** o `ipca_12m_pct` calculado deve bater com a variável 2265 do IBGE
  (IPCA acumulado em 12 meses) com tolerância de 0,01 p.p. O `tests/test_gold.py` já
  confere o IPCA de dezembro de 2020 a 2024 contra o número oficial do ano (4,52%, 10,06%,
  5,79%, 4,62% e 4,83%) usando a amostra da Etapa 2.
- Antes de abrir PR: `ruff check .`, `ruff format --check .`, `mypy src`, `pytest -q`.
