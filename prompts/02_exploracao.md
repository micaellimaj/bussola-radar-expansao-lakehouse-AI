# Etapa 2 — Exploração das APIs

## Script de exploração com testes de limite

- **Quem:** Marlon Vargas
- **Data:** 24/11/2026
- **Ferramenta:** Claude Code (VS Code)
- **Contexto dado à IA:** enunciado da Fase 2 (seção da Etapa 2, com os agregados e as
  séries obrigatórias).

### Prompt

> Já deixe prontas as 2 primeiras etapas para mim.

Na prática, a IA usou o pedido da Etapa 1 e derivou desta frase o objetivo da exploração:
"testar cada endpoint obrigatório, descobrir os limites reais e guardar amostras para a
silver".

### O que a IA entregou

- [src/exploracao/explorar_apis.py](../src/exploracao/explorar_apis.py): 23 chamadas reais
  (a 23ª, da área territorial do Censo 2022, entrou na versão de academias).
  Ele lista localidades, metadados e períodos dos agregados, busca um ano inteiro de
  população e PIB para todos os municípios, a série nacional de população e o IPCA, testa
  de propósito o limite do IBGE e as janelas do BCB, e grava o relatório em JSON e as
  amostras.
- [docs/exploracao_apis.md](../docs/exploracao_apis.md): os 10 achados, o formato de cada
  resposta e a primeira leitura do cenário econômico.

### O que precisamos ajustar

- **Bug no primeiro rascunho:** o script buscava a UF em `regiao-imediata → UF`, mas o
  caminho real é `regiao-imediata → regiao-intermediaria → UF`. Ele quebrou com
  `KeyError: 'UF'` e foi corrigido depois de ler a amostra.
- **O 502 do BCB** com 10 anos exatos parecia regra da API. Repetimos com outras datas e a
  outra série: era instabilidade. A decisão (janelas de 1 ano) ficou documentada como
  precaução, não como limite oficial.
- **Onde aparece `...`:** o primeiro teste (um ano recente) não encontrou nenhum valor
  ausente. Rodamos de novo pedindo todos os anos de MT, MS e PA e achamos os `...` em
  municípios que ainda não existiam no ano pedido.
- **Conferência:** o IPCA acumulado de 2023 calculado a partir da variação mensal deu
  4,62%, igual ao oficial. Isso valida a regra do `ipca_12m_pct` antes de escrever a gold.

## Área territorial para a densidade (versão academias)

- **Quem:** Marlon Vargas
- **Data:** 24/11/2026
- **Ferramenta:** Claude Code (VS Code)

### Prompt

> Faça o mesmo trabalho como se escolhêssemos trabalhar com rede de academias.

### O que a IA entregou

Antes de propor a densidade como critério, a IA consultou os metadados do agregado 4714
(Censo 2022: população, área e densidade), testou a chamada para todos os municípios
(2,2 s, nenhum valor ausente) e só então acrescentou `explorar_area_territorial()` ao
script.

### O que precisamos ajustar

- **Densidade pronta ou calculada?** O agregado já traz a densidade de 2022 (variável 614),
  mas ela usa a população do Censo e envelhece. Decidimos buscar só a área (6318) e
  calcular a densidade com a população mais recente.
- **Distorção na Amazônia:** os municípios menos densos entre os elegíveis são todos de
  área gigante (Altamira-PA com ~1 hab/km²). Ficou documentado como limitação, com peso
  baixo no ranking.
