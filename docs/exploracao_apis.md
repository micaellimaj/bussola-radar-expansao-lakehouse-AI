# Etapa 2 — Exploração das APIs

> Entender o terreno antes de construir. Tudo aqui saiu de **chamadas reais feitas em
> 24/11/2026**. O script que as reproduz é
> [src/exploracao/explorar_apis.py](../src/exploracao/explorar_apis.py), e o resultado
> completo está em [exploracao/resultados_exploracao.json](exploracao/resultados_exploracao.json).

## Como reproduzir

```bash
python -m src.exploracao.explorar_apis
```

São 23 chamadas, cerca de 45 segundos, sem banco e sem chave. O script grava:

- `docs/exploracao/resultados_exploracao.json`: cada chamada (URL, status, tempo, tamanho,
  erro) e os achados;
- `docs/exploracao/amostras/*.json`: um pedaço de cada resposta, **com a estrutura
  original**, para desenvolver e testar a silver sem chamar a API.

Quatro chamadas falham de propósito (`ibge_limite_*`, `bcb_sem_datas`,
`bcb_janela_maior_que_10_anos` e, às vezes, `bcb_janela_10_anos_exatos`). Elas testam os
limites.

---

## Os 11 achados que mudam o projeto

| # | Achado | Evidência | O que decidimos (spec.md) |
|---|---|---|---|
| 1 | **São 5.571 municípios, não 5.570.** Boa Esperança do Norte (MT, código 5101837) foi criado em 2025. | `/v1/localidades/municipios` devolve 5.571 | A dimensão aceita município novo via *upsert*; nada fica fixo em 5.570 |
| 2 | **O município novo vem com `microrregiao: null`.** | Único caso entre os 5.571 | A UF sai de `regiao-imediata → regiao-intermediaria → UF`, que nunca vem nula (§4.1 item 5) |
| 3 | **A população estimada não existe para 2007, 2010, 2022 e 2023.** | `/agregados/6579/periodos`: 2001–2026 com esses 4 buracos | O pipeline lê os períodos da API em vez de gerar `range(2001, 2027)` |
| 4 | **Há quebra de base na população.** O Brasil "perde" 734 mil pessoas de 2021 para 2024, efeito da revisão do Censo 2022. | Tabela abaixo | Crescimento só de 2024 em diante (§4.2 item 2) |
| 5 | **O PIB municipal vai de 2002 a 2023**, 3 anos atrás da população (2026), e tem 5.570 séries (o município novo não tem PIB). | `/agregados/5938/periodos` | PIB per capita = PIB 2023 ÷ população 2024, o ano mais próximo da mesma base (§4.2 item 3) |
| 6 | **Todo número chega como texto**: `"22724"`, `"13.75"`. | Todas as respostas | Conversão para `numeric` na silver |
| 7 | **`...` aparece no lugar de número** para município que ainda não existia no ano pedido. | MT: 26 valores na população; PA: 11 no PIB; MS: 12 na população | Vira `NULL` na silver, com a linha mantida (§4.1 item 3) |
| 8 | **O limite do IBGE aparece como HTTP 500 genérico**, sem dizer que é volume. | Todos os anos × `N6[all]` → `{"statusCode":500,"message":"Internal server error"}` em 0,98 s | Lote = 1 agregado + 1 ano + `N6[all]` (0,7 MB, 1–3 s). Se falhar, divide por UF (§2.3) |
| 9 | **Selic (432) é diária corrida e tem datas futuras**: 366 pontos em 12 meses, com fins de semana. `/ultimos/1` devolve **09/12/2026**, a próxima reunião do Copom. O dólar (10813) só tem dias úteis (250 pontos) e é a cotação de **compra**. | `bcb_selic_meta_*`, `bcb_cambio_dolar_*` | Silver descarta data posterior à ingestão; câmbio mensal = média dos dias com cotação |
| 10 | **BCB: 406 sem datas ou com janela > 10 anos; 502 intermitente com 10 anos exatos.** | 01/01/2016–31/12/2025 deu 502 duas vezes para a 432 e 200 para a 10813; na rodada das 19h28 a mesma janela deu 200 em 7 s | Janelas de 1 ano + retentativa (§2.3) |
| 11 | **A área territorial só existe no Censo 2022** (agregado 4714, variável 6318, período único), para 5.570 municípios. O município criado em 2025 não tem área. A densidade municipal engana onde a área é enorme: Altamira (PA) tem 159.533 km² e cerca de 1 hab/km². | `ibge_area_territorial_2022_todos_municipios`: 1 chamada, 2,2 s, nenhum valor ausente | Densidade = população recente ÷ área de 2022, com peso de só 15% no ranking e a limitação registrada no prd §7 |

### População do Brasil por ano (agregado 6579, `N1[all]`)

| Ano | População | | Ano | População |
|---:|---:|---|---:|---:|
| 2012 | 193.904.015 | | 2020 | 211.755.692 |
| 2013 | 201.032.714 | | 2021 | **213.317.639** |
| 2017 | 207.660.929 | | 2024 | **212.583.750** |
| 2018 | 208.494.900 | | 2025 | 213.421.037 |
| 2019 | 210.147.125 | | 2026 | 214.211.951 |

Há dois saltos de base: 2012 → 2013 (+7,1 mi, revisão pós-Censo 2010) e 2021 → 2024
(−0,7 mi, revisão pós-Censo 2022). Comparar anos dos dois lados de um salto mede a revisão,
não o crescimento.

---

## Formato das respostas

### IBGE — Localidades (`/v1/localidades/municipios`)

```json
{
  "id": 1100015,
  "nome": "Alta Floresta D'Oeste",
  "microrregiao": { "id": 11006, "nome": "Cacoal", "mesorregiao": { "...": "..." } },
  "regiao-imediata": {
    "id": 110005, "nome": "Cacoal",
    "regiao-intermediaria": {
      "id": 1102, "nome": "Ji-Paraná",
      "UF": { "id": 11, "sigla": "RO", "nome": "Rondônia",
              "regiao": { "id": 1, "sigla": "N", "nome": "Norte" } }
    }
  }
}
```

O `id` do município vem como **número** aqui e como **texto** nos agregados (`"1100015"`).
Converter os dois para `integer` antes de juntar.

### IBGE — Agregados (`/v3/agregados/6579/periodos/2026/variaveis/9324?localidades=N6[all]`)

```json
[{
  "id": "9324",
  "variavel": "População residente estimada",
  "unidade": "Pessoas",
  "resultados": [{
    "classificacoes": [],
    "series": [
      { "localidade": { "id": "1100015", "nivel": { "id": "N6", "nome": "Município" },
                        "nome": "Alta Floresta D'Oeste - RO" },
        "serie": { "2026": "22724" } }
    ]
  }]
}]
```

Achatar é percorrer `[variável] → resultados → series → serie`. Cada chave de `serie` é um
período. O nome da localidade vem com " - UF" no fim; o nome limpo vem da dimensão.

No IPCA (7060), `classificacoes` traz `315 → 7169: "Índice geral"`. Sem filtro de
classificação, a API já devolve só o índice geral.

### Banco Central — SGS

```json
[{ "data": "24/11/2026", "valor": "13.75" }]
```

Erro de limite (HTTP 406):

```json
{ "error": "O sistema aceita uma janela de consulta de, no máximo, 10 anos em séries de periodicidade diária",
  "message": "Para acessar uma série de periodicidade diária, é necessário informar a dataInicial ..." }
```

---

## Indicadores e variáveis

| Indicador | Agregado / série | Variável | Unidade | Periodicidade | Disponível |
|---|---|---|---|---|---|
| População residente estimada | 6579 | 9324 | Pessoas | Anual | 2001–2026 (sem 2007, 2010, 2022, 2023) |
| PIB a preços correntes | 5938 | 37 | Mil reais | Anual | 2002–2023 |
| IPCA variação mensal | 7060 | 63 | % | Mensal | 01/2020–10/2026 |
| IPCA acumulado 12 meses (conferência) | 7060 | 2265 | % | Mensal | 01/2020–10/2026 |
| Área territorial (Censo 2022) | 4714 | 6318 | km² | Período único | 2022 (5.570 municípios) |
| Meta Selic (Copom) | SGS 432 | — | % a.a. | Diária corrida | Com datas futuras até a próxima reunião |
| Dólar comercial, compra | SGS 10813 | — | R$/US$ | Dias úteis | Até o último dia útil |

O agregado 5938 tem outras 30 variáveis (participações, impostos, valor adicionado por
setor). Nenhuma é PIB per capita, por isso o calculamos.

### Símbolos do IBGE no lugar de número

| Símbolo | Significado oficial | Na silver |
|---|---|---|
| `...` | Dado não disponível | `NULL` |
| `..` | Não se aplica | `NULL` |
| `-` | Zero absoluto (não resulta de arredondamento) | `NULL`, conforme o enunciado; nunca apareceu em população ou PIB |
| `X` | Omitido por sigilo | `NULL` |

---

## Desempenho e volume

| Chamada | Status | Tempo | Tamanho |
|---|---:|---:|---:|
| População 2026, todos os municípios | 200 | 3,3 s | 689 KB |
| PIB 2023, todos os municípios | 200 | 1,2 s | 698 KB |
| Área 2022, todos os municípios | 200 | 2,2 s | ~0,7 MB |
| População todos os anos, só MG (853 municípios) | 200 | 3,7 s | 365 KB |
| População todos os anos, todos os municípios | **500** | 1,0 s | — |
| Selic 12 meses | 200 | 0,9 s | — |
| Selic 10 anos exatos | **502** | 7,6 s | — |

Carga completa estimada: cerca de 71 chamadas, 2 a 3 minutos, cerca de 40 MB na bronze.
Cabe com folga no plano gratuito do Neon (0,5 GB por projeto).

---

## Primeira leitura do cenário (prévia da pergunta P10)

Dados de 24/11/2026, calculados à mão a partir das amostras. A gold vai calcular isso
mensalmente.

| Teste | Valor | Resultado |
|---|---|---|
| Juros: Selic caiu ou ficou estável em 12 meses? | 15,00% → 13,75% (−1,25 p.p.) | ✅ passa |
| Inflação: IPCA 12 meses ≤ 4,5%? | 4,63% até out/2026 (4,68% um ano antes) | ❌ falha por pouco, mas desacelerando |
| Câmbio: dólar subiu no máximo 5% em 12 meses? | R$ 5,39 → R$ 5,86 (+8,6%) | ❌ falha |

**Sinal preliminar: cautela.** Os juros caindo barateiam o financiamento da obra, mas o
dólar 8,6% mais caro encarece esteiras e máquinas importadas, e a inflação ainda acima do
teto aperta a renda do aluno. Conferência: o IPCA acumulado de 2023 calculado a partir da
variação mensal dá 4,62%, igual ao número oficial.

---

## Densidade para a vertical academias

### Densidade das cidades elegíveis (≥ 100 mil hab., população 2026 ÷ área 2022)

| Medida | Valor |
|---|---:|
| Municípios elegíveis | 338 |
| Menor densidade | ~1 hab/km² (Altamira-PA) |
| Mediana | ~376 hab/km² |
| Maior densidade | ~14.038 hab/km² |

Os menos densos são todos municípios de área gigante na Amazônia Legal e no Matopiba
(Altamira, Itaituba, Paragominas, Balsas, Vilhena). É por isso que o percentil e o peso
baixo da densidade importam.

---

## Próximo passo (Etapa 3)

Com isso, a ingestão já tem tudo o que precisa: endpoints, lotes, limites, retentativa e o
formato do que vai para a bronze. Está no [spec.md §2 e §3.1](../spec.md), e o DDL está em
[sql/01_schemas_bronze.sql](../sql/01_schemas_bronze.sql).
