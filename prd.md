# PRD — Radar de Expansão: Academias

> **Product Requirements Document.** O que o cliente quer, por que quer e como saber que
> entregamos. O *como* construir está no [spec.md](spec.md). As regras para a IA estão no
> [agents.md](agents.md).

| Campo | Valor |
|---|---|
| Produto | Radar de Expansão (Bússola Pública) |
| Vertical | Rede de academias |
| Versão | 0.1 — rascunho para revisão do squad |
| Data | 24/11/2026 |
| Prazo de entrega | 20/12/2026 |
| Squad | Marlon Vargas · Heitor Nogueira · Guilherme Santos · Micael Lima |

---

## 1. O cliente

Uma **rede de academias de médio porte** (cliente hipotético da Bússola Pública), no modelo
de **mensalidade acessível**: unidades grandes, muitos aparelhos de musculação e cardio,
horário estendido e plano mensal sem fidelidade longa. O negócio vive de **volume de alunos
ativos**: a unidade só se paga com milhares de matrículas morando ou trabalhando perto.

A rede já opera em alguns estados e quer **abrir 5 unidades no próximo ano**. A decisão é
do **diretor de expansão**, que hoje recebe indicações de corretores e de franqueados
interessados, cada uma defendida com um argumento diferente.

Cada unidade nova exige **investimento alto antes do primeiro aluno**: obra, climatização e
um parque de equipamentos em boa parte importado (esteiras, bicicletas, máquinas de
musculação). Por isso o momento econômico pesa tanto quanto a cidade.

## 2. O problema de hoje

- **A escolha da cidade é no feeling.** Valem argumentos como "é uma cidade universitária",
  "o shopping novo vai lotar", "o concorrente abriu e está cheio". Ninguém compara as
  candidatas com o mesmo critério.
- **Os dados existem, mas estão espalhados.** População, PIB e área territorial estão no
  IBGE; juros e câmbio no Banco Central. Cada fonte tem formato e periodicidade diferentes,
  e montar a comparação à mão leva dias.
- **Academia é gasto que se corta primeiro.** A mensalidade é discricionária: quando a
  inflação aperta a renda, o cancelamento sobe. A rede não acompanha esse risco de forma
  sistemática antes de abrir uma unidade.
- **O custo do equipamento oscila com o dólar** e o financiamento da obra oscila com a
  Selic. Hoje isso não entra na conversa sobre quando abrir.
- **Não há histórico.** Quando uma unidade vai mal, ninguém consegue reconstruir com que
  dados e critérios ela foi escolhida.

## 3. Perguntas de negócio que o projeto responde

Cada pergunta aponta para a tabela da camada gold que a responde e para a tela do Streamlit
onde a resposta aparece. **Se uma tabela da gold não responde nenhuma pergunta desta lista,
ela não deveria existir.**

| # | Pergunta | Tabela gold | Tela do Streamlit |
|---|---|---|---|
| P1 | **Se a rede abrir 5 academias no próximo ano, quais municípios são os melhores candidatos, e por quê?** | `gold.ranking_expansao` | Ranking |
| P2 | Quais são os 10 municípios de maior potencial em cada estado ou região? | `gold.ranking_expansao` | Ranking (filtro UF / região) |
| P3 | Quais cidades com mais de 100 mil habitantes combinam **alta densidade e alta renda**, com as duas notas acima de 50? | `gold.ranking_expansao` | Densidade × renda |
| P4 | Quais cidades com mais de 100 mil habitantes têm PIB per capita acima da média do próprio estado? | `gold.indicadores_municipio` | Município |
| P5 | Quais cidades com mais de 100 mil habitantes mais cresceram em população desde 2024? | `gold.indicadores_municipio` | Município |
| P6 | Qual região concentra mais municípios entre os 50 primeiros do ranking? | `gold.ranking_expansao` | Ranking |
| P7 | A Selic subiu ou caiu nos últimos 12 meses? Financiar obra e equipamentos está mais caro? | `gold.contexto_macro` | Cenário econômico |
| P8 | A inflação (IPCA em 12 meses) está acelerando? A renda do aluno está sendo apertada? | `gold.contexto_macro` | Cenário econômico |
| P9 | O dólar subiu nos últimos 12 meses? Montar uma unidade ficou mais caro? | `gold.contexto_macro` | Cenário econômico |
| P10 | **O momento econômico favorece expandir agora ou esperar?** | `gold.contexto_macro` | Cenário econômico |

## 4. Critérios do ranking

### 4.1 Quem entra no ranking (filtro de elegibilidade)

Entram os municípios com **população estimada de 100.000 habitantes ou mais** no ano mais
recente, **sem limite superior**. Com a estimativa de 2026 são **338 municípios** (289
entre 100 e 500 mil e 49 acima de 500 mil) de um total de 5.571.

- **Abaixo de 100 mil:** o mercado comporta poucas unidades de rede, e a base de alunos
  potenciais num raio curto é pequena demais para o modelo de mensalidade acessível.
- **Sem teto:** ao contrário de outros varejos, uma capital comporta **várias** academias
  da mesma rede, cada uma atendendo um bairro. Cidade grande é oportunidade. O enunciado do
  desafio aponta o mesmo caminho: "uma academia talvez priorize cidades populosas com PIB
  per capita alto".

Se a rede já está nas capitais, o filtro de porte do dashboard mostra os melhores
candidatos só entre 100 e 500 mil habitantes.

### 4.2 Critérios e pesos

A nota de cada critério vai de 0 a 100 e é o **percentil do município entre os elegíveis**:
nota 90 quer dizer que ele supera 90% das cidades elegíveis naquele critério. Usamos
percentil, e não a escala do valor bruto, para que um valor fora da curva (um PIB per
capita inflado por indústria, por exemplo) não esmague a nota dos demais.

| Critério | Peso | Indicador | Por que importa para uma academia |
|---|---:|---|---|
| Poder de compra | **35%** | PIB per capita do ano mais recente | A mensalidade é gasto discricionário: é a primeira despesa cortada quando a renda aperta. Renda é o critério que mais pesa. |
| Tamanho de mercado | **25%** | População estimada do ano mais recente | Modelo de volume: quanto mais gente, mais unidades a cidade comporta. |
| Densidade | **15%** | Habitantes por km² (população recente ÷ área do Censo 2022) | O aluno treina perto de casa ou do trabalho. Cidade espalhada tem menos gente no raio de uma unidade. |
| Crescimento | **15%** | Crescimento anual da população de 2024 até o ano mais recente | Bairros novos e gente chegando trazem matrícula nova antes de a concorrência se instalar. |
| Dinamismo econômico | **10%** | Crescimento real do PIB por ano (2019 até o ano mais recente), descontado o IPCA | Economia crescendo acima da inflação sustenta emprego formal e reduz cancelamento. Este critério cruza IBGE municipal com inflação. |

**Nota final** = 0,35 × Poder de compra + 0,25 × Mercado + 0,15 × Densidade +
0,15 × Crescimento + 0,10 × Dinamismo. Em caso de empate, vence a cidade mais populosa.

Os pesos ficam em [config/ranking.toml](config/ranking.toml). Para mudar um peso é preciso
alterar **o arquivo e esta seção juntos**, no mesmo pull request.

### 4.3 O momento econômico (P10)

O cenário macro **não entra na nota do município**, porque ele é o mesmo para todas as
cidades. Ele responde a outra pergunta: abrir agora ou esperar. A cada mês a gold calcula
um sinal com três testes:

| Teste | Passa quando | Por que importa para uma academia |
|---|---|---|
| Juros | A meta da Selic caiu ou ficou estável em 12 meses | Obra e equipamentos são financiados: juros mais baixos baratearam a unidade |
| Inflação | IPCA acumulado em 12 meses ≤ 4,5% (teto da meta) | Inflação alta aperta a renda do aluno e aumenta o cancelamento |
| Câmbio | Dólar subiu no máximo 5% em 12 meses | Esteiras e máquinas importadas não ficam mais caras de repente |

**3 testes aprovados = favorável · 2 = neutro · 0 ou 1 = cautela.**

## 5. Escopo

### Dentro

- Todos os 5.571 municípios do Brasil no modelo. O ranking cobre os 338 elegíveis.
- Duas fontes oficiais, sempre por API: IBGE (localidades, população, PIB, área
  territorial, IPCA) e Banco Central (meta da Selic e dólar).
- Lakehouse em três camadas (bronze, silver e gold) no Neon (PostgreSQL serverless).
- Atualização automática semanal pelo n8n.
- Dashboard público no Streamlit Cloud.
- Registro do processo com IA na pasta [prompts/](prompts/).

### Fora (próximos passos, não neste projeto)

- **Faixa etária:** a população de 15 a 39 anos, que concentra o público de academia, sai
  do Censo 2022 por município e seria o próximo critério a entrar.
- **Concorrência:** contar academias por município (CNPJ ativos com CNAE 9313-1/00) exige
  outra fonte e outro volume de dados.
- **Densidade urbana de verdade.** A densidade municipal mistura área urbana e rural (ver
  §7). O certo seria usar a malha de setores censitários.
- Localização dentro da cidade (bairro, ponto comercial, estacionamento) e preço de
  aluguel.
- Previsão de matrículas, cancelamento ou retorno do investimento.

## 6. Como saber que deu certo

| Critério de sucesso | Como medimos |
|---|---|
| O diretor entende a recomendação em **30 segundos** | Uma pessoa de fora do squad abre o link e diz quais 5 cidades priorizar e por quê, sem ajuda |
| Todo número é rastreável | De qualquer linha da gold chegamos ao `id_resposta` da bronze que a originou |
| O pipeline roda do início ao fim | Uma execução completa (bronze → silver → gold) termina sem erro com as duas APIs |
| Roda sozinho | O n8n executa no agendamento e só busca o que é novo (print da execução no repositório) |
| Os dados estão completos | 5.571 municípios na dimensão; nenhum fato sem município válido; nenhum valor `...` ou `-` passando como número |
| O ranking é justificável | Para cada cidade do top 5, o dashboard mostra a nota de cada critério e o valor que a gerou |

## 7. Premissas e limitações conhecidas

- **A densidade municipal engana em município de área gigante.** Altamira (PA) tem cerca
  de 1 hab/km² porque seus 159 mil km² são quase todos floresta, embora a cidade em si seja
  adensada. O peso da densidade é baixo (15%) por isso, e o problema está registrado como
  próximo passo.
- **A população tem quebra de base.** As estimativas anteriores a 2022 vêm de uma projeção
  antiga. A série nacional cai de 213,3 milhões (2021) para 212,6 milhões (2024) só por
  causa da revisão do Censo 2022. Por isso o crescimento usa **apenas 2024 em diante**.
- **O PIB municipal sai com cerca de dois anos de atraso** (hoje o mais recente é 2023), e
  não há estimativa de população para 2023. O PIB per capita usa a população do ano
  disponível mais próximo e da mesma base, que é 2024. A regra está no spec.md.
- **PIB per capita não é renda das famílias.** Cidades com indústria pesada, mineração ou
  royalties aparecem "ricas" sem que a população gaste mais. Como poder de compra é o
  critério de maior peso (35%), esta é a limitação mais importante do ranking. O percentil
  reduz o efeito, mas não elimina.
- **A área territorial só existe para 2022** (Censo). O município criado em 2025 não tem
  área e fica fora do ranking, o que não muda nada na prática: ele tem bem menos de 100 mil
  habitantes.
- O cliente é hipotético. Os critérios refletem uma rede típica de academias de
  mensalidade acessível e devem ser validados com um cliente real antes de virar produto.
