# Etapa 4 — Camada silver

> Rascunho escrito pela IA no fim da sessão. **Heitor: revisar e completar a seção "O que
> precisamos ajustar" com a sua leitura** antes do PR.

> ⚠️ **O PIB municipal pode vir negativo.** O IBGE publica PIB a preços correntes menor que
> zero quando o consumo intermediário de um município supera a sua produção no ano. O caso
> encontrado é **Guamaré-RN em 2012: −19.046 mil R$**, num polo de petróleo e gás. Nos anos
> vizinhos o valor foi 266.331 mil R$ em 2011 e 4.199 mil R$ em 2013. É dado oficial, não
> erro de conversão.
>
> - **Na silver:** o valor fica como veio. A checagem de qualidade não bloqueia PIB ≤ 0 e
>   registra um aviso no log com os casos (spec §4.1, item 9).
> - **Na gold (Etapa 5):** quem calcular o PIB per capita ou o crescimento real do PIB
>   precisa considerar que o PIB pode ser zero ou negativo. Exemplo: a raiz de uma razão
>   negativa no crescimento anual não existe. Hoje isso não afeta o ranking, porque a gold
>   usa o PIB de 2019 e o de 2023, e Guamaré tem bem menos de 100 mil habitantes. Mas a
>   regra precisa estar no código, e não depender de sorte.

## Silver em modelo estrela a partir da bronze

- **Quem:** Heitor Nogueira
- **Data:** 30/11/2026
- **Ferramenta:** Claude Code (VS Code)
- **Contexto dado à IA:** spec.md §3.2, §4.1 e §5; agents.md; as amostras de
  docs/exploracao/amostras/; a bronze já carregada (71 respostas).

### Prompt

> Vamos direto para a Etapa 4, eu irei fazer.

> Pode seguir com o plano e testar somente no banco Dev.

Antes de escrever código, a IA apresentou um plano com os arquivos, as decisões
(achatamento em Python, gravação com `COPY` mais `INSERT … ON CONFLICT`) e as checagens.
O código só foi escrito depois do "ok".

### O que a IA entregou

- [sql/02_silver.sql](../sql/02_silver.sql): as 7 tabelas do spec §3.2, com as chaves
  primárias e estrangeiras.
- [src/transformacao/silver.py](../src/transformacao/silver.py):
  - funções puras de conversão: valor, data do BCB e período do IBGE;
  - achatamento de cada tipo de resposta;
  - geração do calendário e deduplicação pela resposta mais nova;
  - carga com a resposta vigente, `COPY` para uma tabela temporária, upsert e marca
    d'água;
  - as checagens de qualidade.
- `--etapas` no [src/pipeline.py](../src/pipeline.py), para rodar só a silver sem chamar
  as APIs.
- 40 testes novos com as amostras em [tests/test_silver.py](../tests/test_silver.py),
  somando 85 testes unitários.
- A carga na `dev` levou cerca de 8 s: 5.571 municípios, 250.672 fatos municipais, 4.958
  fatos macro e 10.957 dias de calendário. Antes de cada ação no banco, a IA conferia o
  `neon.branch_id`.

### O que precisamos ajustar

- **PIB negativo oficial.** Na primeira execução, a checagem "PIB > 0" do spec falhou e a
  transação desfez tudo, como deveria. A IA investigou direto na bronze e achou Guamaré-RN,
  PIB 2012 = −19.046 mil R$. O dado é do IBGE (polo de petróleo), não um erro de conversão.
  Como o dado contradizia o spec, a IA **parou e perguntou**. A decisão foi manter o valor,
  passar a exigir só população e área > 0, registrar o PIB ≤ 0 como aviso no log e
  atualizar o spec §4.1, item 9.
- **Precisão da área.** A amostra mostrou a área com 3 casas decimais (`7067.127`), e o
  spec previa `numeric(20,2)`. A coluna `valor` virou `numeric(20,3)` e o spec foi
  atualizado.
- **Bug na consulta de investigação:** `valor ~ regex and valor::numeric <= 0` quebrou com
  `"..."`, porque o Postgres não garante a ordem de avaliação do `and`. A consulta foi
  trocada por um `case`. Isso só afetou a investigação, não o código do projeto.
- **Conferências feitas:**
  - População do Brasil em 2026 = 214.211.951, igual ao IBGE.
  - 338 municípios elegíveis.
  - IPCA de 2023 recalculado a partir da silver = 4,62%, igual ao oficial.
  - Boa Esperança do Norte (MT), com `microrregiao` nula, entrou com a UF certa.
  - Rodar o incremental sem nada novo grava 0 linhas, e repetir o completo não duplica
    nada.
- *(Heitor: acrescentar aqui o que você conferiu ou mudou na revisão.)*
