# agents.md — Regras da casa para a IA

> Este arquivo é o manual de qualquer assistente de IA (Claude Code, ChatGPT, Cursor,
> Copilot…) que trabalhe neste repositório. Quem pedir algo à IA cola ou referencia este
> arquivo. O `CLAUDE.md` da raiz já o importa automaticamente.

## Contexto em uma frase

O **Radar de Expansão** puxa dados do IBGE e do Banco Central, organiza tudo em um
lakehouse bronze → silver → gold no Neon e entrega um ranking de municípios para uma
**rede de academias** decidir onde abrir as próximas 5 unidades, atualizado sozinho pelo n8n
e mostrado no Streamlit.

## Leitura obrigatória antes de qualquer tarefa

1. [prd.md](prd.md): o que o cliente quer, as perguntas P1–P10 e os critérios do ranking.
2. [spec.md](spec.md): arquitetura, endpoints, modelo das tabelas e regras de
   transformação.
3. [docs/exploracao_apis.md](docs/exploracao_apis.md): como as APIs se comportam de verdade.
4. Este arquivo.

Se o pedido contradiz o prd.md ou o spec.md, **pare e pergunte**. Não escolha sozinho qual
dos dois vale.

## Estrutura de pastas

| Pasta / arquivo | O que vai nela |
|---|---|
| `prd.md`, `spec.md`, `agents.md` | Planejamento. Fonte de verdade do projeto. |
| `config/ranking.toml` | Pesos e limites do ranking. Nenhum peso fica fixo no código. |
| `sql/` | DDL numerado por camada (`01_schemas_bronze.sql`, `02_silver.sql`, `03_gold.sql`) |
| `src/exploracao/` | Scripts da Etapa 2. Só leem a API, não gravam no banco. |
| `src/ingestao/` | Chamadas às APIs e gravação na bronze. Nenhuma transformação aqui. |
| `src/transformacao/` | Bronze → silver (`silver.py`) e silver → gold (`gold.py`) |
| `src/app/` | Streamlit. Lê **somente** a gold. |
| `src/pipeline.py` | Ponto de entrada único, chamado à mão ou pelo n8n |
| `n8n/` | Workflow exportado (`.json`) |
| `tests/` | pytest. Usa as amostras de `docs/exploracao/amostras/`, sem rede e sem banco. |
| `docs/` | Exploração, organização do squad (`cronograma.md`), prints e diagramas |
| `prompts/` | Registro dos prompts usados, por etapa |

## Convenções de nomes

O idioma é o **português, sem acento**, em tabelas, colunas, arquivos, funções e
variáveis. O desafio fixa nomes como `gold.indicadores_municipio`, e o squad lê melhor
assim. Palavras-chave e bibliotecas continuam em inglês, como são.

| Item | Padrão | Exemplo |
|---|---|---|
| Schema | camada | `bronze`, `silver`, `gold` |
| Tabela bronze | substantivo no singular | `bronze.resposta_api` |
| Dimensão / fato (silver) | `dim_<entidade>` / `fato_<assunto>` | `silver.dim_municipio`, `silver.fato_indicador_macro` |
| Tabela gold | nome do propósito | `gold.ranking_expansao` |
| Coluna-chave | `id_<entidade>` | `id_municipio`, `id_resposta_bronze` |
| Data / data e hora | `data_<o_que>` / `<verbo>_em` | `data_referencia`, `ingerido_em` |
| Booleano | `eh_<estado>` / `tem_<coisa>` | `eh_elegivel` |
| Percentual | sufixo `_pct`; em pontos percentuais, `_pp` | `ipca_12m_pct`, `var_selic_12m_pp` |
| Valor monetário | sufixo com a unidade | `pib_mil_reais`, `pib_per_capita_reais` |
| Arquivo Python | `snake_case.py` | `ibge.py` |
| Função | verbo + objeto | `extrair_populacao()`, `carregar_dim_municipio()` |
| Constante | `MAIUSCULA` | `TIMEOUT_S` |
| Branch | uma por etapa: `feature/Etapa-<n>-<Nome-da-Etapa>` | `feature/Etapa-3-Camada-Bronze` |

## O que a IA sempre deve fazer

- **Ler o prd.md e o spec.md** antes de propor código.
- **Mostrar o plano antes de escrever muito código.** Em tarefa grande, listar os arquivos
  que vai criar ou alterar e esperar o "ok".
- **Type hint em toda função**; código passa em `ruff check`, `ruff format` e `mypy --strict`.
- **Toda chamada HTTP com `timeout`** e com a retentativa de `src/ingestao/http.py`.
- **Logar os quatro fatos de cada etapa do pipeline:** origem, janela (períodos ou datas),
  linhas e duração. Usar `logging`, nunca `print` fora de script de exploração.
- **Deixar a falha aparecer.** Capturar a exceção específica e relançar com contexto
  (`raise … from err`). O pipeline sai com código diferente de zero quando algo falha.
- **Manter idempotência.** Rodar o pipeline duas vezes seguidas não pode duplicar nada na
  silver nem na gold.
- **Manter a linhagem.** Toda linha de fato da silver carrega `id_resposta_bronze`.
- **Ler pesos e limites do `config/ranking.toml`.**
- **Testar transformação com as amostras** de `docs/exploracao/amostras/` antes de rodar
  contra o banco.
- **Atualizar o spec.md** no mesmo PR que mudar tabela, coluna, endpoint ou regra.
- **Lembrar quem pediu de registrar o prompt** em `prompts/` (modelo em
  [prompts/README.md](prompts/README.md)).

## O que a IA nunca deve fazer

- **Alterar ou apagar a bronze.** Nada de `UPDATE`, `DELETE`, `TRUNCATE` ou `DROP` em
  `bronze.*`. A bronze só recebe `INSERT` (um trigger bloqueia o resto). Precisou
  corrigir algo? Corrija na silver.
- **Transformar dado na ingestão.** `src/ingestao/` grava o JSON exatamente como veio.
- **Colocar segredo no código, em prompt salvo ou em commit:** connection string, senha,
  token. Tudo vem do `.env` (local) ou do `st.secrets` (Streamlit Cloud). Credencial que
  falta deve **falhar na inicialização**, nunca ter valor padrão.
- **Commitar `.env`**, dado bruto exportado (`.csv`, `.xlsx`, dump) ou a pasta `.venv/`.
- **Desenvolver ou testar na branch `production` do Neon.** Teste vai na branch `dev`. A
  `production` só recebe a carga oficial (n8n ou execução combinada pelo squad).
- **Pedir ao IBGE todos os anos × todos os municípios** numa chamada só (a API devolve 500).
  O lote é um agregado + um ano.
- **Chamar série diária do BCB sem as duas datas** ou com janela maior que 1 ano.
- **Mudar tabela, coluna ou regra sem atualizar o spec.md.**
- **Mudar peso ou critério do ranking** sem alterar o prd.md §4 e o `config/ranking.toml`
  juntos.
- **Criar tabela na gold** que não responda a uma pergunta P1–P10 do prd.md.
- **Inventar endpoint, código de agregado, variável ou série.** Se não está no spec.md,
  testar na API primeiro e documentar.
- **Fazer o Streamlit ler a silver ou a bronze.**
- **Usar gráfico de pizza, medidor, 3D ou eixo secundário** no dashboard.
- **Dar push direto na `main`** ou fazer merge sem revisão de outra pessoa do squad.

## Padrão de commits

[Conventional Commits](https://www.conventionalcommits.org/pt-br/), mensagem **em
português**, no imperativo, até cerca de 72 caracteres.

```text
<tipo>(<escopo>): <o que muda>
```

| Tipo | Quando |
|---|---|
| `feat` | Funcionalidade nova |
| `fix` | Correção de bug |
| `docs` | Só documentação (prd, spec, README, prompts) |
| `refactor` | Muda o código sem mudar o comportamento |
| `test` | Testes |
| `chore` | Configuração, dependências, estrutura |
| `ci` | Automação de verificação |

**Escopos:** `exploracao`, `ingestao`, `silver`, `gold`, `pipeline`, `app`, `n8n`, `sql`,
`docs`, `prompts`.

Exemplos:

```text
feat(ingestao): grava populacao do IBGE em lotes anuais na bronze
fix(silver): trata "..." do IBGE como nulo
docs(spec): documenta regra do denominador do PIB per capita
```

**Commits pequenos e frequentes.** A avaliação olha o histórico: um commit "projeto
final" com tudo junto não vale.

## Fluxo de trabalho no Git

**Uma branch por etapa** (padrão definido pelo Micael), sempre criada a partir da `main`:

| Etapa | Branch |
|---|---|
| 1. Planejamento com IA | `feature/Etapa-1-Planejamento-com-IA` |
| 2. Exploração das APIs | `feature/Etapa-2-Exploracao-das-APIs` |
| 3. Camada Bronze | `feature/Etapa-3-Camada-Bronze` |
| 4. Camada Silver | `feature/Etapa-4-Camada-Silver` |
| 5. Camada Gold | `feature/Etapa-5-Camada-Gold` |
| 6. Automação com n8n | `feature/Etapa-6-Automacao-n8n` |
| 7. Dashboard no Streamlit | `feature/Etapa-7-Dashboard-Streamlit` |
| 8. GitHub e README | `feature/Etapa-8-GitHub-e-README` |

1. `git switch main && git pull`
2. `git switch feature/Etapa-3-Camada-Bronze` (ou `git switch -c …` se ela ainda não existir)
3. Commits pequenos enquanto trabalha. Se duas pessoas mexem na mesma etapa, cada uma
   puxa antes de começar (`git pull`) para não conflitar.
4. Antes do PR: `ruff check .`, `ruff format --check .`, `mypy src`, `pytest -q`.
5. Abrir PR da branch da etapa para a `main`, descrever o que mudou e qual etapa e
   pergunta atende, e pedir revisão de **uma pessoa do squad**.
6. Merge com **merge commit**, não squash: o squash junta os commits em um só, e a
   avaliação olha o histórico. A branch da etapa fica no repositório como registro.

## Quando a tarefa está pronta

- [ ] Atende o que o prd.md e o spec.md descrevem.
- [ ] Ruff, mypy e pytest passam.
- [ ] Nenhum segredo no diff.
- [ ] spec.md atualizado se o modelo ou uma regra mudou.
- [ ] Prompt principal registrado em `prompts/`.
- [ ] PR revisado por outra pessoa do squad.
