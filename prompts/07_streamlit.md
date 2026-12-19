# Etapa 7 — Dashboard Streamlit

## 1. Conexão do Streamlit com o Neon

- **Quem:** Guilherme Sobral Santos
- **Data:** 16/12/2026
- **Ferramenta:** ChatGPT (IA) e VS Code (Python, SQL e Git)
- **Contexto dado à IA:** enunciado da Etapa 7, repositório do Squad LegoDados, `prd.md`,
  `spec.md`, `config/ranking.toml`, as tabelas da gold entregues na Etapa 5 e o banco
  PostgreSQL hospedado no Neon.

### Prompt

> Preciso que me ajude a pegar os dados do Neon e colocar no Streamlit e fazer o dashboard,
> vamos fazer com calma, passo a passo, bem explicado.

O objetivo era transformar a camada gold em uma aplicação que permitisse ao diretor de
expansão de uma rede de academias identificar, em poucos segundos, os municípios
prioritários e entender os motivos da recomendação.

### O que a IA entregou

- Orientação para configurar uma role exclusiva de leitura, `app_leitura`, com acesso
  ao schema `gold` e permissão de `SELECT` nas estruturas necessárias ao dashboard.
- Configuração de `DATABASE_URL_APP` no `.env` local, usando a conexão *pooled* do Neon
  (host com `-pooler`) e SSL obrigatório (`sslmode=require`). A credencial fica fora do Git.
- Reaproveitamento de [src/db.py](../src/db.py) e [src/config.py](../src/config.py), com
  SQLAlchemy, psycopg2 e python-dotenv, evitando duplicar a lógica de conexão do pipeline.
- [src/app/dados.py](../src/app/dados.py): funções para executar consultas SQL e carregar
  os resultados em DataFrames do Pandas:
  - `gold.ranking_expansao`: ranking oficial dos 338 municípios elegíveis;
  - `gold.indicadores_municipio`: indicadores dos 5.571 municípios;
  - `gold.contexto_macro`: série mensal dos indicadores macroeconômicos (84 registros
    na carga oficial de 14/12).
- Cache da engine com `st.cache_resource` e cache das consultas com
  `st.cache_data(ttl=3600)`, evitando abrir uma nova conexão e consultar novamente o
  banco a cada interação com a interface.
- [src/app/streamlit_app.py](../src/app/streamlit_app.py): ponto de entrada da aplicação.
  As dependências de execução ficaram em [requirements.txt](../requirements.txt).

### O que precisamos ajustar

- **Separação de credenciais.** O dashboard usa `DATABASE_URL_APP`, e não a URL de escrita
  do pipeline ou do n8n. A aplicação pública não precisa alterar nem excluir dados.
- **Permissões no Neon.** Foi necessário configurar a role de leitura e verificar os
  privilégios nas tabelas e, posteriormente, na view de histórico populacional.
- **Conexão direta × pooled.** A aplicação utiliza a conexão com pooling para atender
  às consultas interativas; pipeline e n8n continuam com as conexões diretas previstas no spec.
- **Segurança.** Senhas e strings de conexão reais não foram incluídas neste documento nem
  devem ser enviadas ao GitHub. O `.env.example` mantém somente valores de exemplo.

## 2. Construção das páginas e regras de visualização

- **Quem:** Guilherme Sobral Santos
- **Data:** 16/12/2026
- **Ferramenta:** ChatGPT e VS Code
- **Contexto dado à IA:** aplicação conectada ao Neon, perguntas de negócio P1–P10 do PRD,
  regras e pesos oficiais da gold.

### Prompt

> Tudo certo, vamos para a próxima etapa.

O desenvolvimento foi conduzido de forma incremental: a cada entrega, a aplicação era
executada localmente, conferida pelo Guilherme e ajustada antes de avançar para a próxima
funcionalidade.

### O que a IA entregou

| Página | Funcionalidades | Perguntas do PRD |
|---|---|---|
| **Ranking de expansão** | KPIs de municípios analisados, elegíveis, UFs e taxa de elegibilidade; ranking oficial, destaque para os candidatos prioritários, filtros por região, UF e porte, Top N e concentração regional do Top 50 nacional. | P1, P2 e P6 |
| **Densidade × PIB per capita** | Gráfico de dispersão com quadrantes, destaque do Top 5 do recorte, identificação dos mercados acima da nota 50 em ambos os critérios e exportação em CSV. | P3 |
| **Perfil municipal** | População, PIB, PIB per capita, área, densidade, crescimento populacional e do PIB real; posições no Brasil, UF e região; notas por critério; comparação com a referência estadual e histórico populacional. | P4 e P5 |
| **Cenário econômico** | Sinal do momento econômico, resultado dos três testes e séries temporais de Selic, IPCA e câmbio, com seleção do período e exportação dos dados. | P7 a P10 |
| **Como o ranking funciona** | Elegibilidade, critérios, pesos, normalização, fórmula da nota final, fontes, linhagem, atualização, limitações e simulador de pesos. | Transparência do modelo |

A aplicação utilizou **Streamlit, Pandas e Plotly** para construir a navegação, os cartões
de indicadores, tabelas interativas e gráficos. Os filtros são propagados pela chave do
município e os resultados podem ser exportados em CSV nas análises aplicáveis.

#### Explicação do ranking

São elegíveis os municípios com pelo menos 100 mil habitantes e dados disponíveis para
os cinco critérios. Cada indicador recebe uma nota de 0 a 100 por percentil nacional
entre os elegíveis. A nota final é a soma ponderada dessas notas, conforme
[config/ranking.toml](../config/ranking.toml):

| Critério | Peso |
|---|---:|
| Poder de compra (PIB per capita) | 35% |
| Tamanho do mercado (população) | 25% |
| Densidade demográfica | 15% |
| Crescimento populacional | 15% |
| Dinamismo econômico (crescimento real do PIB) | 10% |

A nota oficial é calculada na gold, não na interface. O simulador permite testar outros
pesos, normalizados para somar 100%, sem alterar o banco nem substituir o ranking oficial.

#### Contexto macroeconômico

A classificação considera três testes definidos pelo projeto: Selic em queda ou estável
em 12 meses, IPCA acumulado em 12 meses de até 4,5% e variação do dólar em 12 meses de até
5%. Três critérios atendidos resultam em **favorável**; dois, **neutro**; zero ou um,
**cautela**. O contexto é nacional e permanece separado da nota municipal.

### O que precisamos ajustar

- **Ranking oficial × ranking filtrado.** Filtrar por estado ou região não pode
  recalcular a posição nacional nem alterar as notas da gold. O Top 50 nacional e o
  cenário econômico não sofrem efeito dos filtros territoriais.
- **Matriz de atratividade.** A classificação dos quadrantes usa as notas oficiais de
  densidade e poder de compra, com corte acima de 50 para os dois critérios. Os cortes
  de referência são nacionais, mesmo quando se seleciona um único estado.
- **Histórico populacional.** A tabela de indicadores traz o retrato consolidado do
  município, não toda a série anual. Foi criado o
  [sql/04_gold_historico_populacao.sql](../sql/04_gold_historico_populacao.sql), que publica
  a view `gold.historico_populacao` a partir da silver, com registros de população desde
  2024 e acesso de leitura para `app_leitura`. Assim, a interface segue consultando apenas
  o schema gold e não mistura estimativas anteriores à quebra de base do IBGE.
- **Unidades e dados ausentes.** O PIB armazenado em milhares de reais é convertido
  corretamente para exibição. Gráficos preservam lacunas sem interpolar valores
  inexistentes. Recortes sem municípios elegíveis recebem mensagens em vez de erros.
- **Mês de referência macro.** As séries têm periodicidades distintas e um mês parcial
  pode não ter os três testes. O dashboard usa o último mês com sinal válido, informa
  a referência e não inventa uma classificação para períodos sem dados.
- **Simulador de pesos.** As notas disponíveis na gold já estão arredondadas; por isso,
  o cenário hipotético pode diferir ligeiramente do score oficial, que é calculado antes
  do arredondamento. A limitação é informada na interface.
- **Limites do modelo.** PIB per capita não é renda disponível das famílias; densidade
  municipal não representa necessariamente a área de influência de uma academia.
  A recomendação serve como triagem para estudos de mercado e viabilidade.

## 3. Refatoração, qualidade e preparação para publicação

- **Quem:** Guilherme Sobral Santos
- **Data:** 16 e 17/12/2026
- **Ferramenta:** ChatGPT, VS Code, Git e GitHub
- **Contexto dado à IA:** código desenvolvido nas etapas anteriores, funcionando
  localmente, e necessidade de tornar a aplicação mais organizada e fácil de manter.

### Prompt

> Antes de realizar o commit intermediário ajuste o código para mim, por favor.

### O que a IA entregou

- Refatoração de [src/app/](../src/app/) em módulos com responsabilidades separadas:
  - `streamlit_app.py`: navegação, carregamento dos dados e seleção da página;
  - `dados.py`: conexão, consultas e cache;
  - `filtros.py`: filtros territoriais e estado da sessão;
  - `componentes.py`, `constantes.py` e `utils.py`: componentes reutilizáveis, paleta
    de cores e formatação de indicadores;
  - `views/`: arquivos independentes para ranking, matriz, perfil municipal,
    macroeconomia e metodologia.
- Identidade visual em tema escuro, paleta do squad, navegação lateral, cabeçalho,
  logo e cartões de indicadores. Somente a página selecionada é renderizada.
- [tests/test_dashboard.py](../tests/test_dashboard.py): sete testes analíticos com
  DataFrames sintéticos, sem depender do banco nem das APIs, cobrindo concentração
  regional, recorte vazio, quadrantes, benchmark e formatação, lacunas populacionais,
  mês de referência macro e simulação de pesos com desempate.
- [docs/dashboard_refatoracao.md](../docs/dashboard_refatoracao.md): guia de execução,
  testes e cobertura das perguntas de negócio.
- Script auxiliar de auditoria pré-deploy para conferir os dados e permissões do banco.

Para executar o dashboard localmente, a partir da raiz do repositório:

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/app/streamlit_app.py
```

Para rodar os testes analíticos do dashboard:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_dashboard.py -q
```

### O que precisamos ajustar

- **Manutenibilidade.** O código inicialmente concentrado em um arquivo foi separado
  por páginas, permitindo alterar uma análise sem mexer na lógica das demais.
- **Experiência de navegação.** Filtros, seleção de município e controles da metodologia
  foram organizados para manter o contexto. Ações de limpar filtros e tratamento de
  falhas de conexão reduziram a chance de uma tela ficar sem resposta.
- **Validação.** O Guilherme confirmou o avanço das etapas no ambiente local. Os sete
  testes estão versionados no repositório; este registro não atribui um resultado
  de execução do pytest sem o respectivo log.

## 4. GitHub e deploy no Streamlit Community Cloud

- **Quem:** Guilherme Sobral Santos (desenvolvimento e PR); administração do repositório
  e publicação pelo squad.
- **Data:** 17/12/2026 (PR); publicação registrada no README na versão consultada em
  19/12/2026.
- **Ferramenta:** Git, GitHub e Streamlit Community Cloud.

### Prompt

> Eu não sou admin do GitHub, aí não consigo fazer o deploy no Streamlit. Me ajude
> a subir tudo que fiz no GitHub para o admin fazer o deploy.

### O que a IA entregou

- Orientação para revisar `git status`, verificar o `.gitignore` e garantir que
  `.env` e `.streamlit/secrets.toml` não fossem versionados.
- Organização da entrega na branch `feature/dashboard-streamlit`, com commits
  intermediários e preparação do Pull Request para a `main`.
- Instruções de publicação: selecionar o repositório do squad e a branch `main`,
  utilizar `src/app/streamlit_app.py` como arquivo principal, manter as dependências
  em `requirements.txt` e configurar `DATABASE_URL_APP` nos Secrets do Streamlit
  com a credencial de leitura da branch `production` do Neon.
- Orientação para conferir a existência e o acesso à view `gold.historico_populacao`
  no banco de produção antes da publicação.

### O que precisamos ajustar

- **Permissão administrativa no GitHub.** O Guilherme conseguia trabalhar e abrir PRs,
  mas encontrou uma restrição ao autorizar a integração com o Streamlit Cloud.
  A solução foi encaminhar a entrega ao administrador do repositório, mantendo o fluxo
  de revisão colaborativa em vez de contornar as permissões.
- **Handoff para a produção.** A credencial do dashboard deve continuar exclusiva de
  leitura. A atualização dos dados depende da carga do pipeline/n8n, não do Streamlit;
  o cache pode manter o resultado anterior por até uma hora.

### Resultado final e evidências

- **GitHub:** [PR #11 — Feature/dashboard streamlit](https://github.com/micaellimaj/bussola-radar-expansao-lakehouse-AI/pull/11),
  aberto por `Sobral-git` e mesclado na `main` em 17/12/2026.
- **Dashboard público:** [Radar de Expansão — Academias](https://busola-radar-academias.streamlit.app/),
  identificado como publicado no [README.md](../README.md) atual do projeto.
- **Evidências registradas no README:** [ranking](../docs/prints/dashboard_ranking.png),
  [matriz](../docs/prints/dashboard_densidade_pib.png),
  [perfil municipal](../docs/prints/dashboard_perfil_municipal.png),
  [histórico e benchmarking](../docs/prints/dashboard_perfil_historico.png),
  [cenário econômico](../docs/prints/dashboard_cenario_economico.png),
  [séries macroeconômicas](../docs/prints/dashboard_series_macro.png) e
  [metodologia](../docs/prints/dashboard_metodologia.png).

A Etapa 7 foi integrada e publicada, conforme o README e o histórico do GitHub.
Na carga oficial documentada, o ranking analisou 5.571 municípios e selecionou 338
elegíveis. Os cinco primeiros foram Itajaí-SC, Betim-MG, Osasco-SP, Sorocaba-SP e
Barueri-SP, permitindo que o diretor de expansão identifique rapidamente os mercados
prioritários, compreenda os critérios e aprofunde a análise de cada município.

O funcionamento atual do link público não foi retestado durante a elaboração deste
registro. A ativação do agendamento do n8n na `production` permanece uma responsabilidade
da Etapa 6, independente da publicação da interface.
