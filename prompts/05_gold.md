# Etapa 5 — Camada gold

## Gold e ranking a partir da silver

- **Quem:** Marlon Vargas
- **Data:** 01/12/2026
- **Ferramenta:** Claude Code (VS Code)
- **Contexto dado à IA:** prd.md §3 e §4, spec.md §3.3 e §4.2, `config/ranking.toml`,
  agents.md, a silver do Heitor (PR #5) e as amostras de
  `docs/exploracao/amostras/`.

### Prompt

> Revise o que o Heitor fez e deixe prontas as etapas 5 e 6, porém não faça commit de nada
> ainda. Farei os commits na semana que vem.

### O que a IA entregou

- [sql/03_gold.sql](../sql/03_gold.sql): as 3 tabelas do spec §3.3, com o número de casas
  de cada coluna e o `grant` para o `app_leitura`, que só roda se o usuário já existir.
- [src/transformacao/gold.py](../src/transformacao/gold.py), no mesmo formato da silver:
  - **funções puras** para crescimento composto, fator do IPCA, denominador do PIB per
    capita, porte, percentil igual ao `percent_rank()` do Postgres, notas e sinal do
    momento;
  - **carga** que lê a silver, recalcula as 3 tabelas, grava com `COPY` e roda 6
    checagens, tudo numa transação.
- `gold` como terceira opção de `--etapas` no [src/pipeline.py](../src/pipeline.py).
- 39 testes em [tests/test_gold.py](../tests/test_gold.py), somando 124 testes
  unitários. O teste do IPCA confere o acumulado de 2020 a 2024 da amostra contra o número
  oficial de cada ano.
- spec §3.3, §4.2 (itens 6 a 10), §9 e §10 e README atualizados.

### O que precisamos ajustar

- **Primeiro em memória, depois num banco de teste.** Em 01/12 a máquina não tinha `.env`,
  então a IA rodou ingestão, silver e gold em memória com as APIs ao vivo. Os números
  fecharam com o prd:
  - 5.571 municípios e **338 elegíveis** (289 entre 100 e 500 mil e 49 acima de 500 mil);
  - nenhum dos 338 ficou de fora por indicador nulo;
  - top 5: **Itajaí-SC (86,8), Betim-MG (84,6), Osasco-SP (83,6), Sorocaba-SP (81,9) e
    Barueri-SP (81,7)**;
  - top 50 por região: Sudeste 29, Sul 15, Centro-Oeste 5 e Norte 1 (P6).

  **07/12/2026, banco de teste.** Rodou de ponta a ponta numa branch `dev` de um banco de
  teste com a mesma estrutura, e não no Neon do squad:
  - os 3 arquivos de `sql/` e depois `--modo completo` (bronze, silver e gold), em 2 min 17 s;
  - os mesmos números da simulação: 338 elegíveis, o mesmo top 5, o mesmo top 50 por
    região e as 6 checagens da gold passando;
  - `--etapas gold` rodado de novo deu as mesmas 5.571 / 338 / 84 linhas (idempotente);
  - `RODAR_INTEGRACAO=1 pytest`: 145 testes passaram.

  **07/12/2026, `Dev` do Neon do squad.** Com a bronze e a silver do Heitor (carga de
  29/11), a IA rodou `sql/03_gold.sql` e `--modo completo --etapas gold`: 5.571 / 338 / 84
  linhas, o mesmo top 5 e as 6 checagens passando, em 8 s. `RODAR_INTEGRACAO=1 pytest`
  passou nos 145 testes também na `Dev` do squad. Falta só a carga na `production`,
  combinada com o squad.
- **Conferência do top 20 (cronograma: "algum município estranho?").** Barueri-SP,
  Araucária-PR (refinaria) e Betim-MG (refinaria e montadora) entram com PIB per capita
  acima de R$ 120 mil. É a limitação que o prd §7 já registra: PIB per capita não é renda
  das famílias. O percentil limita o efeito, mas ainda decide posições. **A decidir com o
  squad:** manter como está e explicar no dashboard, ou reduzir o peso do poder de compra
  (mudança no prd §4.2 e no toml, juntos).
- **Decisões que o spec não detalhava** e que a IA tomou e registrou no spec §4.2. O
  squad precisa validar:
  - a nota final soma as notas sem arredondar e só depois arredonda;
  - o desempate é pela nota arredondada, depois pela população e depois pelo código do
    município;
  - com PIB zero ou negativo, o crescimento real fica nulo e o município não é elegível
    (aviso do Heitor no prompts/04);
  - o sinal do momento fica nulo quando falta um teste. Como o IPCA sai por volta do dia
    10, o mês corrente e o anterior ficam sem sinal, e o Streamlit precisa mostrar o
    último mês preenchido. Na simulação, o último sinal foi **"neutro" em out/2026**:
    a Selic caiu 1,25 p.p. e o dólar caiu 4,8%, mas o IPCA em 12 meses estava em 4,63%,
    acima do teto de 4,5%.
- *(Marlon: acrescentar aqui o que você conferiu na revisão.)*

## Carga da silver e da gold na `production`

- **Quem:** Marlon Vargas
- **Data:** 14/12/2026
- **Ferramenta:** Claude Code

### Prompt

> pode carregar na production

### O que a IA entregou

- Tabelas criadas com `sql/02_silver.sql` e `sql/03_gold.sql`.
- Bronze atualizada com `--modo incremental --etapas bronze`: 20 chamadas, lote `sucesso`.
- Silver e gold com `--modo completo --etapas silver gold`, checagens passando.
- Contagens da silver e da gold iguais às da `dev`; conteúdo das três tabelas da gold
  idêntico.

### O que precisamos ajustar

- A silver avisa 1 PIB municipal menor ou igual a zero (município 2404507, 2012), mantido
  como veio do IBGE.
- O n8n continua apontando para a `dev`.
