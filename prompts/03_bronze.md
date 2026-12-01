# Etapa 3 — Camada bronze

> Rascunho escrito pela IA no fim da sessão. **Heitor: revisar e completar a seção "O que
> precisamos ajustar" com a sua leitura** antes do PR.

## Validar as APIs e conectar no Neon

- **Quem:** Heitor Nogueira
- **Data:** 29/11/2026
- **Ferramenta:** Claude Code (VS Code)
- **Contexto dado à IA:** o repositório inteiro (agents.md, prd.md, spec.md,
  docs/exploracao_apis.md e as amostras).

### Prompt

> Quero validar toda API, ver os dados que estão trazendo e conectar no banco de dados Neon.

### O que a IA entregou

- Um script de validação, que não foi para o repositório, chamando cada endpoint do spec §2.
  Tudo bateu com a exploração de 24/11:
  - 5.571 municípios;
  - 338 elegíveis com 100 mil habitantes ou mais;
  - PIB até 2023;
  - população sem 2007, 2010, 2022 e 2023;
  - 406 do BCB quando falta a data.
- O teste de conexão com o Neon mostrou que os schemas já existiam, mas sem tabelas.

### O que precisamos ajustar

- **O `.env` estava com o host `-pooler`** no `DATABASE_URL`. O spec manda usar a conexão
  direta no pipeline, por isso trocamos.
- **O SQLAlchemy 2.1 usa o driver `psycopg` (v3) por padrão** e quebrou o `create_engine`,
  porque o projeto instala `psycopg2`. A correção ficou no `src/db.py` e no spec §9.
- **O BCB estava lento** (cerca de 21 s por chamada, contra 0,9 s na exploração), e o
  `/ultimos/1` devolveu **304 sem corpo**. Colocamos `Cache-Control: no-cache` no cliente
  HTTP e um teste para o 304. O spec §6 (n8n) usa esse endpoint, então o Micael precisa
  saber disso.
- **A connection string nunca foi colada no chat.** A IA leu o `.env` só com a senha
  mascarada.

## DDL da bronze, ingestão e testes com as amostras

- **Quem:** Heitor Nogueira
- **Data:** 29/11/2026
- **Ferramenta:** Claude Code (VS Code)
- **Contexto dado à IA:** spec.md §2, §3.1 e §8; agents.md; docs/exploracao/amostras/.

### Prompt

> Vi que tem alguns exemplos de resposta em .json dentro de exploracao/amostras. Com esse
> próximo passo podemos testar todos esses retornos?

> Pode seguir nessa ordem (http.py + testes → ibge.py, bcb.py, bronze.py → carga real na dev).

### O que a IA entregou

- [sql/01_schemas_bronze.sql](../sql/01_schemas_bronze.sql): cria as tabelas
  `lote_ingestao` e `resposta_api` e os triggers que bloqueiam `UPDATE`, `DELETE` e
  `TRUNCATE`. O arquivo pode rodar mais de uma vez.
- [src/ingestao/](../src/ingestao/): `http.py`, `ibge.py`, `bcb.py`, `bronze.py` e
  `tipos.py`, além de [src/config.py](../src/config.py), [src/db.py](../src/db.py) e
  [src/pipeline.py](../src/pipeline.py) (`--modo completo`).
- 59 testes:
  - 45 sem rede e sem banco, usando as amostras como resposta da API falsa;
  - 14 de integração na `dev`, que gravam cada amostra e conferem que o `payload` volta
    igual. Eles rodam dentro de uma transação desfeita no fim.
- A primeira carga completa na `dev` fez 71 chamadas em 51 s, com 32 MB de JSON e 8 MB em
  disco, terminou com o lote em `sucesso` e não precisou de nenhuma retentativa.

### O que precisamos ajustar

- **Até onde as amostras chegam.** A resposta inicial deixou claro que elas testam o
  formato e a gravação intacta, mas não o volume nem o limite de 500 do IBGE, porque são
  recortes de 1 a 5 itens. As regras de valor (`...` virando nulo, datas) ficam para os
  testes da silver.
- **Teste de banco contra o agents.md.** A regra diz "testes sem rede e sem banco". Os
  testes de integração ficaram marcados e só rodam com `RODAR_INTEGRACAO=1`.
- **Bug no primeiro `apply` do DDL:** o `%` do `raise exception` era interpretado como
  parâmetro pelo psycopg2. A IA passou a executar o arquivo pelo cursor cru, sem parâmetros.
- **Bug no teste do trigger:** a ordem `begin_nested()` / `pytest.raises` deixava o
  savepoint num estado abortado. A ordem foi invertida.
- **O volume do spec estava superestimado** (40 MB). O spec foi corrigido com o número
  medido.
- **Os `id_resposta` começam em 16**, porque os testes com rollback consumiram números da
  sequência. Não afeta a linhagem e ficou registrado no spec §10.
- *(Heitor: acrescentar aqui o que você conferiu ou mudou na revisão.)*
