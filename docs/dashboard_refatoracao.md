# Radar de Expansão — refatoração do dashboard

## Instalação

O pacote contém somente arquivos da interface, um tema e testes. Extraia na raiz do repositório. Substitua `src/app/streamlit_app.py`; preserve `src/app/dados.py`, `src/db.py`, `src/config.py`, `config/ranking.toml`, `.env`, `requirements.txt` e scripts SQL. Caso já exista `.streamlit/config.toml`, mescle as configurações de tema em vez de apagar outras opções. Não inclua credenciais no Git.

A view `gold.historico_populacao` da etapa de perfil municipal deve continuar disponível no Neon; se não existir, a página mostra uma mensagem e preserva os demais indicadores.

## Execução (PowerShell, na raiz)

```powershell
.\.venv\Scripts\python.exe -m streamlit run src/app/streamlit_app.py
```

Após alterar o tema, reinicie o servidor. Os dados continuam sendo carregados e armazenados em cache por `dados.py`; apenas a página selecionada é renderizada. As páginas nacionais não são afetadas pelos filtros territoriais.

## Testes

Com as dependências de desenvolvimento do projeto instaladas:

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_dashboard.py -q
```

Os testes analíticos utilizam DataFrames sintéticos e não conectam ao Neon. A validação da interface e do banco deve ser feita localmente.

## Cobertura do desafio

| Pergunta | Página |
|---|---|
| P1/P2 | Ranking de expansão e filtros territoriais |
| P3 | Matriz densidade × PIB per capita |
| P4/P5 | Perfil municipal e comparativos |
| P6 | Ranking — concentração regional dos 50 primeiros do Brasil, independente do filtro |
| P7–P10 | Cenário econômico nacional |
| Transparência | Metodologia e simulador de pesos (sem alterar o ranking oficial) |
