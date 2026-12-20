# <img src="https://media1.giphy.com/media/v1.Y2lkPTc5MGI3NjExdW5sMWh0ZnZrejdzbWRiZzJlYXd5MzFwNHhiM3MzejdzbXRoZXQxYiZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/mAoyF8LZzVGdjhBEel/giphy.gif" alt="dados_1" width="50" height="50" /> Radar de Expansão - Inteligência Geográfica & Expansão de Academias

**Onde abrir as próximas 5 academias?** Um lakehouse que cruza dados oficiais do IBGE e do Banco Central e entrega um ranking de municípios para uma rede de academias decidir com dado, e não com achismo.

Projeto Integrador 2 da pós-graduação em Engenharia de Dados e IA (Xperiun) — Squad **LegoDados**, dando continuidade ao cenário da consultoria **Bússola Pública** do Projeto 1.

> ✅ **Projeto entregue em 20/12/2026.** As oito etapas estão na `main`: lakehouse com bronze, silver e gold carregadas na `production`, atualização semanal pelo n8n e dashboard publicado em [busola-radar-academias.streamlit.app](https://busola-radar-academias.streamlit.app/). A apresentação executiva (6 slides) está em [Radar_de_Expansao_Pitch.pptx](docs/apresenta%C3%A7%C3%A3o/Radar_de_Expansao_Pitch.pptx).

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
| 1. Planejamento com IA | ✅ Feito e mesclado (PR #1) | [prd.md](prd.md) · [spec.md](spec.md) · [agents.md](agents.md) |
| 2. Exploração das APIs | ✅ Feita (24/11) | [docs/exploracao_apis.md](docs/exploracao_apis.md) |
| 3. Camada bronze | ✅ Carga completa na `production` (29/11: 71 chamadas, lote `sucesso`); a `dev` tem uma cópia. O modo incremental entrou na Etapa 6 e atualizou a `production` em 14/12 (20 chamadas). | [sql/01_schemas_bronze.sql](sql/01_schemas_bronze.sql) · [src/ingestao/](src/ingestao/) · [src/pipeline.py](src/pipeline.py) |
| 4. Camada silver | ✅ Mesclada (PR #5). Carregada na `dev` (30/11): 5.571 municípios, 250.672 fatos municipais e 4.958 macro, com as checagens passando. Carga na `production` em 14/12, com as mesmas contagens da `dev`. | [sql/02_silver.sql](sql/02_silver.sql) · [src/transformacao/silver.py](src/transformacao/silver.py) |
| 5. Camada gold | ✅ Mesclada (PR #6). Carregada na `dev` (07/12): 338 elegíveis, top 5 Itajaí-SC, Betim-MG, Osasco-SP, Sorocaba-SP e Barueri-SP, checagens passando. Carga na `production` em 14/12, com conteúdo idêntico ao da `dev`. | [sql/03_gold.sql](sql/03_gold.sql) · [src/transformacao/gold.py](src/transformacao/gold.py) · [config/ranking.toml](config/ranking.toml) |
| 6. Automação n8n | ✅ Mesclada (PR #7). Na `dev` (14/12): execução disparada pelo agendamento, pelo caminho completo, em horário de teste. A `production` recebeu o mesmo incremental em 14/12 (20 chamadas), rodado pelo pipeline. O agendamento do n8n segue na `dev`: apontar a credencial para a `production` é o primeiro dos próximos passos. | [n8n/](n8n/) · [src/ingestao/incremental.py](src/ingestao/incremental.py) |
| 7. Dashboard Streamlit | ✅ Mesclada (PR #11) e publicada no Streamlit Cloud: [busola-radar-academias.streamlit.app](https://busola-radar-academias.streamlit.app/). Tema escuro com a paleta e o logo do squad. Cinco páginas (ranking com filtros de região, estado e porte; densidade × PIB per capita; perfil municipal; cenário econômico; como o ranking funciona). Lê só a gold, com o usuário `app_leitura`. | [src/app/](src/app/) · [docs/dashboard_refatoracao.md](docs/dashboard_refatoracao.md) |
| 8. GitHub e README | ✅ README final, prints do n8n e do Streamlit, prompts das Etapas 1 a 8 e a seção [Como usamos IA](#como-usamos-ia-neste-projeto). [Apresentação executiva](docs/apresenta%C3%A7%C3%A3o/Radar_de_Expansao_Pitch.pptx) em 6 slides. | este arquivo · [prompts/](prompts/) · [pitch](docs/apresenta%C3%A7%C3%A3o/Radar_de_Expansao_Pitch.pptx) |

## <img src="https://media4.giphy.com/media/v1.Y2lkPTc5MGI3NjExbWNudXA2aXQ4czczYzh6bjF1MW9lemk1dWs3enVybHMyNXE3N24xMyZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/Jx3kkMqtQbfPlVbKVR/giphy.gif" alt="dados_8" width="30" height="30" /> Evidências de Execução

| Evidência | Descrição |
|---|---|
| ![Execução do workflow disparada pelo agendamento do n8n](docs/prints/n8n_execucao_agendada.png) | **Execução de 14/12/2026 (disparada pelo agendamento):** o workflow rodou sozinho pelo caminho completo: havia IPCA, Selic e dólar novos, o pipeline incremental rodou e o lote terminou com `sucesso`. Teste feito às 16:31, numa cópia temporária da `dev`; o agendamento do workflow segue às segundas, 06:00. |
| ![Execução bem-sucedida do workflow no n8n](docs/prints/n8n_execucao_sucesso.png) | **Execução de 07/12/2026 (disparada à mão):** o banco estava em dia e o workflow encerrou em *"Nada novo"* após comparar as 5 APIs com o Neon. |
| ![Branches do Neon e contagem das camadas na production](docs/prints/neon_production.png) | **Neon em 19/12/2026:** as branches `production` (padrão) e `Dev` pelo Neon CLI e a contagem de linhas na `production`: bronze com 91 respostas em 2 lotes, silver com 5.571 municípios e 250.672 fatos, gold com 5.571 indicadores, 338 municípios no ranking e 84 meses de contexto macro. |
| ![Ranking de expansão](docs/prints/dashboard_ranking.png) | **Ranking de expansão:** os cinco primeiros em destaque (Itajaí-SC, Betim-MG, Osasco-SP, Sorocaba-SP e Barueri-SP) e o score de 0 a 100 de cada município elegível. Filtros de região, estado e porte na lateral. |
| ![Densidade e PIB per capita](docs/prints/dashboard_densidade_pib.png) | **Densidade × PIB per capita:** dispersão dos 338 elegíveis, com o quadrante "denso e rico" sombreado e o top 5 destacado. |
| ![Perfil municipal](docs/prints/dashboard_perfil_municipal.png) | **Perfil municipal:** população, PIB, PIB per capita, crescimento e posição no ranking oficial, com a nota de cada critério. |
| ![PIB per capita frente à UF e evolução da população](docs/prints/dashboard_perfil_historico.png) | **PIB per capita frente à UF e evolução da população (2024 a 2026):** Itajaí tem PIB per capita 163% acima da média de Santa Catarina, e o histórico de população vem da view `gold.historico_populacao`. |
| ![Cenário econômico](docs/prints/dashboard_cenario_economico.png) | **Cenário econômico:** sinal do momento (hoje, *Cautela*, com 1 de 3 critérios atendidos) e os três testes de juros, inflação e câmbio. |
| ![Séries de Selic, IPCA e dólar](docs/prints/dashboard_series_macro.png) | **Selic, IPCA e dólar ao longo do tempo:** um gráfico por indicador, com o mês de referência do sinal e o histórico mensal. |
| ![Como o ranking funciona](docs/prints/dashboard_metodologia.png) | **Como o ranking funciona:** elegibilidade, os cinco critérios com seus pesos, a fórmula do score, as limitações e as fontes. |
| — | **Carga oficial Silver e Gold na `production` (14/12/2026):** checagens da silver (6) e da gold (6) passando, com as mesmas contagens da `dev`: 5.571 municípios, 250.672 fatos municipais e 4.985 registros macro na silver; 5.571 indicadores, 338 elegíveis no ranking e 84 meses de contexto macro na gold. As tabelas da gold têm conteúdo idêntico ao da `dev`. |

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

1. Crie as tabelas com [sql/03_gold.sql](sql/03_gold.sql) e a view do histórico de população, usada pelo Streamlit, com [sql/04_gold_historico_populacao.sql](sql/04_gold_historico_populacao.sql), pelo *SQL Editor* do Neon ou com o `psql`. Os dois scripts podem rodar mais de uma vez.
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

## Como usamos IA neste projeto

A IA foi parceira de desenvolvimento nas oito etapas, com uma regra fixa: ela trabalha sobre o que está escrito, e a revisão do squad decide o que entra.

**Regras antes do código.** O [prd.md](prd.md), o [spec.md](spec.md) e o [agents.md](agents.md) foram escritos antes da primeira linha de Python, com a IA rascunhando e o squad revisando. O `agents.md` diz o que a IA sempre faz (ler o prd e o spec antes de qualquer tarefa) e o que nunca faz (apagar dado da bronze, colocar chave de acesso no código, mudar o modelo sem atualizar o spec). O [CLAUDE.md](CLAUDE.md) importa esse arquivo, então toda sessão começa com as mesmas regras.

**Ferramentas.** Claude Code (VS Code) nas Etapas 1 a 6, ChatGPT na Etapa 7 e Antigravity na Etapa 8.

**Registro.** Cada etapa tem um arquivo em [prompts/](prompts/) com o prompt, o que a IA entregou e o que precisamos ajustar. O ajuste é a parte que importa: é ele que mostra a revisão humana. Alguns exemplos:

| Etapa | O que a revisão encontrou | O que o squad decidiu |
|---|---|---|
| 1. Planejamento | Ao testar a densidade, apareceu Altamira (PA) com cerca de 1 hab/km² por causa da área de floresta. | Densidade com peso baixo (15%) e a limitação registrada no prd §7, em vez de escondida. |
| 2. Exploração | O BCB devolveu 502 numa janela de 10 anos exatos, e parecia regra da API. | Repetimos com outras datas e outra série: era instabilidade. Janelas de 1 ano ficaram como precaução documentada, não como limite oficial. |
| 3. Bronze | O SQLAlchemy 2.1 usa o driver `psycopg` (v3) por padrão e quebrou o `create_engine`. | Driver fixado no `src/db.py` e no spec §9. A connection string nunca foi colada no chat. |
| 4. Silver | A checagem "PIB > 0" do spec falhou: Guamaré-RN tem PIB oficial negativo em 2012. | A IA parou e perguntou. Mantivemos o dado do IBGE, registrado como aviso, e o spec foi corrigido. |
| 5. Gold | Quando a gold ficou pronta, a máquina ainda não tinha acesso ao banco. | A IA rodou ingestão, silver e gold em memória com as APIs ao vivo. Depois, no banco, os números se repetiram: 338 elegíveis e o mesmo top 5. |
| 6. n8n | O BCB responde 404 quando a janela não tem dado, e o `/ultimos/1` da Selic devolve 304 sem corpo no `fetch` do Node. | O 404 virou "nada novo" no incremental, e o workflow pede os últimos 10 dias. Testado antes de ligar o agendamento. |
| 7. Streamlit | Filtrar por estado ou região não podia mexer na posição nacional nem nas notas da gold. | A posição e as notas oficiais vêm prontas da gold; o filtro só recorta. O app lê só a gold, com o usuário `app_leitura`. |
| 8. README | A versão reescrita pela IA trazia a arquitetura num bloco Mermaid. | Trocado pela imagem da arquitetura, com títulos e fotos do squad revisados à mão. |

**O que aprendemos.** A IA acelerou o que era repetitivo (DDL, testes, parsing do JSON do IBGE, páginas do dashboard) e errou onde o dado real contradizia a documentação. Por isso as checagens da silver e da gold desfazem a carga inteira quando algo não bate: é o que transforma um erro silencioso da IA numa pergunta para o squad.

---

## <img src="https://media3.giphy.com/media/v1.Y2lkPTc5MGI3NjExNW42MXE1YmRyMW1kM283cDVzaDgwYXNqNWNnZXZ2Y3k1cm5jbXBuMSZlcD12MV9pbnRlcm5hbF9naWZfYnlfaWQmY3Q9cw/GZOpWWBRQNijCnZ40W/giphy.gif" alt="dados_10" width="30" height="30" /> Estrutura de Pastas do Repositório

```text
bussola-radar-expansao-lakehouse-AI/
├── config/
│   └── ranking.toml                 # Pesos, corte de população e janelas do ranking
├── docs/
│   ├── apresentação/                # Pitch executivo (Radar_de_Expansao_Pitch.pptx)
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
├── prompts/                         # Registro do processo com IA (Etapas 1 a 8)
├── sql/
│   ├── 01_schemas_bronze.sql        # Schemas e tabelas append-only da bronze
│   ├── 02_silver.sql                # Modelo estrela + controle_carga
│   ├── 03_gold.sql                  # Tabelas analíticas + grant app_leitura
│   └── 04_gold_historico_populacao.sql  # View do histórico de população (Streamlit)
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