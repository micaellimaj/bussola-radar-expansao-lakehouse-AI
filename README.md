# Radar de Expansão

**Onde abrir as próximas 5 academias?** Um lakehouse que cruza dados oficiais do IBGE e do
Banco Central e entrega um ranking de municípios para uma rede de academias decidir com
dado, e não com achismo.

Projeto Integrador 2 da pós-graduação em Engenharia de Dados e IA. Continua o cenário da
**Bússola Pública** do Projeto 1.

> 🚧 **Em construção.** Entrega em 20/12/2026. O andamento está na tabela abaixo.

## O problema

Redes de varejo escolhem a próxima cidade no feeling: "parece que está crescendo", "o
concorrente abriu lá". Os dados para decidir melhor são públicos e gratuitos, mas estão
espalhados em APIs com formatos e periodicidades diferentes. Falta engenharia de dados.

## O cliente

Uma **rede de academias de mensalidade acessível** (hipotética) que quer abrir 5 unidades
no próximo ano em **cidades com 100 mil habitantes ou mais**. O ranking pesa o poder de
compra, o tamanho do mercado, a densidade, o crescimento da população e o dinamismo
econômico. O cenário
macro (Selic, IPCA e dólar) diz se é hora de expandir ou de esperar. Detalhes no
[prd.md](prd.md).

## Arquitetura

```mermaid
flowchart LR
    IBGE["API IBGE"] --> B[("bronze<br/>JSON bruto")]
    BCB["API Banco Central"] --> B
    B --> S[("silver<br/>modelo estrela")]
    S --> G[("gold<br/>ranking + indicadores + macro")]
    G --> APP["Streamlit"]
    N8N["n8n<br/>semanal"] -. dispara .-> B
```

Neon (PostgreSQL serverless) com os schemas `bronze`, `silver` e `gold`.
Detalhes no
[spec.md](spec.md).

## Andamento

| Etapa | Status | Onde |
|---|---|---|
| 1. Planejamento com IA | ✅ Feito e mesclado (PR #1) | [prd.md](prd.md) · [spec.md](spec.md) · [agents.md](agents.md) |
| 2. Exploração das APIs | ✅ Feita (24/11) | [docs/exploracao_apis.md](docs/exploracao_apis.md) |
| 3. Camada bronze | ✅ Carga completa na `production` (29/11: 71 chamadas, lote `sucesso`); a `dev` tem uma cópia. O modo incremental entrou na Etapa 6 e atualizou a `production` em 14/12 (20 chamadas). | [sql/01_schemas_bronze.sql](sql/01_schemas_bronze.sql) · [src/ingestao/](src/ingestao/) · [src/pipeline.py](src/pipeline.py) |
| 4. Camada silver | ✅ Mesclada (PR #5). Carregada na `dev` (30/11): 5.571 municípios, 250.672 fatos municipais e 4.958 macro, com as checagens passando. Carga na `production` em 14/12, com as mesmas contagens da `dev`. | [sql/02_silver.sql](sql/02_silver.sql) · [src/transformacao/silver.py](src/transformacao/silver.py) |
| 5. Camada gold | ✅ Mesclada (PR #6). Carregada na `dev` (07/12): 338 elegíveis, top 5 Itajaí-SC, Betim-MG, Osasco-SP, Sorocaba-SP e Barueri-SP, checagens passando. Carga na `production` em 14/12, com conteúdo idêntico ao da `dev`. | [sql/03_gold.sql](sql/03_gold.sql) · [src/transformacao/gold.py](src/transformacao/gold.py) · [config/ranking.toml](config/ranking.toml) |
| 6. Automação n8n | ✅ Mesclada (PR #7). Na `dev` (14/12): execução disparada pelo agendamento, pelo caminho completo, em horário de teste. Falta ligar na `production`. | [n8n/](n8n/) · [src/ingestao/incremental.py](src/ingestao/incremental.py) |
| 7. Dashboard Streamlit | ⏳ Pendente | — |
| 8. GitHub e README | 🔁 Contínua | este arquivo |

O squad se organiza numa reunião toda segunda às 21h. Prazo, pendências da semana, decisões e
riscos: [docs/cronograma.md](docs/cronograma.md).

## Como rodar (até a Etapa 6)

### 1. Ambiente

```bash
python -m venv .venv
.venv\Scripts\activate               # Linux/Mac: source .venv/bin/activate
pip install -r requirements-dev.txt
```

### 2. Exploração das APIs (Etapa 2)

Não precisa de banco nem de chave.

```bash
python -m src.exploracao.explorar_apis
```

### 3. Banco e bronze (Etapa 3)

1. Copie o `.env.example` para `.env` (`copy` no Windows, `cp` no Linux/Mac).
2. Preencha `DATABASE_URL_DEV` e `DATABASE_URL_PRODUCTION` com as connection strings
   **diretas** (host sem `-pooler`) de cada branch. Elas ficam no botão *Connect* do
   console. Deixe `DATABASE_URL=${DATABASE_URL_DEV}`: o pipeline e os testes rodam na
   **`dev`**. O `.env` nunca vai para o Git.
3. As tabelas da bronze já existem nas duas branches. Num projeto Neon novo, crie-as com
   [sql/01_schemas_bronze.sql](sql/01_schemas_bronze.sql) pelo *SQL Editor* ou com o `psql`.
   O script pode rodar mais de uma vez.
4. Para testar a carga completa, das APIs até a gold (71 chamadas e cerca de 1 minuto):

   ```bash
   python -m src.pipeline --modo completo
   ```

5. Confira o resultado no Neon:

   ```sql
   select status, qtd_chamadas, finalizado_em - iniciado_em as duracao
   from bronze.lote_ingestao order by iniciado_em desc limit 1;
   ```

A bronze guarda o JSON de cada resposta exatamente como veio e não aceita `UPDATE`,
`DELETE` nem `TRUNCATE`. A versão técnica está no
[spec.md §9](spec.md#9-stack-e-como-rodar).

### 4. Silver (Etapa 4)

A silver transforma o JSON da bronze em modelo estrela: dimensões de região, UF, município
e calendário, e fatos municipais (população, PIB e área) e macro (Selic, dólar e IPCA).

1. Crie as tabelas com [sql/02_silver.sql](sql/02_silver.sql), pelo *SQL Editor* do Neon ou
   com o `psql`. O script pode rodar mais de uma vez.
2. Processe a bronze que já existe, sem chamar as APIs (leva cerca de 10 segundos):

   ```bash
   python -m src.pipeline --modo completo --etapas silver
   ```

   Com `--modo incremental`, só as respostas novas da bronze são lidas. A marca d'água
   fica em `silver.controle_carga`.

A carga roda numa transação só. Se uma checagem de qualidade falha (municípios faltando,
fato sem município, população ≤ 0, chave duplicada), nada da silver muda.

### 5. Gold (Etapa 5)

A gold tem as três tabelas que o dashboard lê, cada uma respondendo perguntas do
[prd.md](prd.md#3-perguntas-de-negócio-que-o-projeto-responde):

| Tabela | Linhas | Perguntas |
|---|---|---|
| `gold.indicadores_municipio` | 5.571, uma por município | P4, P5 |
| `gold.ranking_expansao` | os elegíveis (338 hoje), com a nota de cada critério | P1, P2, P3, P6 |
| `gold.contexto_macro` | um mês por linha, de jan/2020 até hoje | P7 a P10 |

1. Crie as tabelas com [sql/03_gold.sql](sql/03_gold.sql), pelo *SQL Editor* do Neon ou
   com o `psql`. O script pode rodar mais de uma vez.
2. Recalcule a gold a partir da silver, sem chamar as APIs:

   ```bash
   python -m src.pipeline --modo completo --etapas gold
   ```

3. Veja o top 5:

   ```sql
   select posicao_brasil, nome_municipio, sigla_uf, nota_final
   from gold.ranking_expansao order by posicao_brasil limit 5;
   ```

Pesos, corte de população e anos-base vêm do [config/ranking.toml](config/ranking.toml).
A gold é recalculada inteira numa transação: se uma checagem falha, a versão anterior
continua valendo.

### 6. Automação (Etapa 6)

Toda segunda às 06:00, o n8n compara o último período de cada API com o que está no banco
e, se houver novidade, roda o pipeline **incremental**: só o que é novo entra na bronze, e a
silver e a gold são atualizadas em seguida.

Para rodar o incremental à mão:

```bash
python -m src.pipeline --modo incremental
```

Para subir o n8n (no Docker ou no Windows sem Docker, com `.\n8n\iniciar_windows.ps1`),
importar o workflow e ligar o agendamento, siga o [n8n/README.md](n8n/README.md).

![Execução do workflow disparada pelo agendamento do n8n](docs/prints/n8n_execucao_agendada.png)

*Execução de 14/12/2026, disparada pelo agendamento em horário de teste (16:31, no lugar das
06:00), numa cópia temporária da `dev`: havia IPCA, Selic e dólar novos, o pipeline
incremental rodou e o lote terminou com `sucesso`.*

### 7. Testes e qualidade

```bash
ruff check .
ruff format --check .
mypy src
pytest -q
```

O `pytest -q` usa as amostras de `docs/exploracao/amostras/` e não acessa rede nem banco.
Os testes de gravação na bronze usam a branch `dev` e só rodam se você pedir:

```bash
$env:RODAR_INTEGRACAO="1"; pytest -q     # Windows (PowerShell)
RODAR_INTEGRACAO=1 pytest -q             # Linux/Mac
```

Esses testes rodam dentro de uma transação desfeita no fim, então nada fica gravado.

## Como usamos IA neste projeto

Planejamos com IA antes de escrever código e registramos o processo:

- **[agents.md](agents.md):** as regras que qualquer IA segue neste repositório.
- **[prompts/](prompts/):** os prompts principais de cada etapa, o que a IA entregou e o que
  nós corrigimos.

*(Esta seção ganha o balanço final na Etapa 8.)*

## Squad

- Marlon Santana da Silva Vargas
- Heitor Graciani Nogueira
- Guilherme Sobral Santos
- Micael José de Lima
