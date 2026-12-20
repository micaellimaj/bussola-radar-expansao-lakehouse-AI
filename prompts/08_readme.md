# Etapa 8 — GitHub, README e pitch

## Evolução do README executivo e técnico

- **Quem:** Micael Lima
- **Data:** 13/12/2026
- **Ferramenta:** Antigravity
- **Contexto dado à IA:** `README.md` anterior, `prd.md`, `spec.md`, `agents.md`, `config/ranking.toml`, `sql/` (`01_schemas_bronze.sql`, `02_silver.sql`, `03_gold.sql`), `docs/cronograma.md`, `docs/visuais/` e histórico real do Git/GitHub (`git log`, `git branch -a`, `gh pr list`).

### Prompt

> Atue como Tech Lead e Data Engineer sênior do Squad LegoDados. Evolua e enriqueça o `README.md` combinando o conteúdo técnico real já existente com a estrutura executiva e identidade visual do Projeto 1, na branch `Etapa-8-readme` (sem commitar, dar push ou mesclar). Preserve todo o conteúdo técnico existente, adicione capa e fotos da equipe de `docs/visuais/`, badges da stack, decisões técnicas, modelo de dados, seção de fluxo colaborativo com exemplos reais do `git log` e PRs, placeholders `[Em breve]` para a Etapa 7 e pitch, e tabela do Squad LegoDados.

### O que a IA entregou

- Criação da branch `Etapa-8-readme` a partir da `origin/main` atualizada (`afd77a9`), editando apenas o [README.md](../README.md) no working tree.
- Preservação integral dos dados técnicos, métricas de carga (`dev` e `production`), Top 5 municípios, comandos de execução, variáveis de ambiente, testes (`ruff`, `mypy`, `pytest`) e print do n8n ([docs/prints/n8n_execucao_sucesso.png](../docs/prints/n8n_execucao_sucesso.png)).
- Novas seções: capa e barra de badges da stack, critérios e pesos do [config/ranking.toml](../config/ranking.toml), decisões técnicas de engenharia, modelo de dados completo (Bronze/Silver/Gold) + mapeamento `P1–P10`, fluxo colaborativo no Git/GitHub com commits e PRs reais (#1 a #7), seção `[Em breve]` para Streamlit e Pitch, árvore de pastas atualizada e tabela do **Squad LegoDados**.
- Atualização dos status das Etapas 1, 4, 5 e 6 para refletir que os PRs #1 a #7 já haviam sido mesclados na `main` (restando apenas a carga/ativação na `production`).

### O que precisamos ajustar

- **Identidade visual e títulos:** adição manual de ícones animados (`.gif`) nos títulos das seções e ajuste do título principal para *"Radar de Expansão - Inteligência Geográfica & Expansão de Academias"*.
- **Diagrama da arquitetura:** substituição do bloco Mermaid pela imagem [docs/visuais/arquitetura.jpeg](../docs/visuais/arquitetura.jpeg).
- **Padronização das fotos do squad:** os arquivos em `docs/visuais/team/` foram padronizados para `.jpeg` (`Micael.jpeg`, `Guilherme.jpeg`, `Heitor.jpeg`, `Marlom.jpeg`) com atualização das referências no HTML da tabela da equipe.
- **Pendências para o fechamento final da Etapa 8:** substituir os marcadores `[Em breve]` quando a Etapa 7 (Streamlit Cloud + prints das 5 telas), a carga oficial na `production` e o Pitch Executivo (até 6 slides) forem concluídos.

## Fechamento do README contra o enunciado

- **Quem:** Marlon Vargas
- **Data:** 19/12/2026
- **Ferramenta:** Claude Code
- **Contexto dado à IA:** enunciado do Projeto Integrador 2, `README.md` da `main`, `prompts/01` a `08` e o estado das camadas na `production`.

### Prompt

> Confira se o projeto atende ao que foi pedido e se tudo está atualizado no GitHub. Depois, execute as alterações apontadas.

### O que a IA entregou

- Conferência item a item dos entregáveis: documentos, as três camadas populadas na `production`, workflow e prints do n8n, app publicado, prints do Streamlit, `.env.example`, `.gitignore` e ausência de segredo no histórico.
- Uma lacuna: a seção **"Como usamos IA neste projeto"**, exigida pelo enunciado, existia no README e saiu na reescrita da Etapa 8.
- A seção de volta, com um exemplo por etapa tirado dos arquivos de `prompts/`, e o status final do README (banner, Etapas 6 e 8, árvore de pastas).

### O que precisamos ajustar

- **Só o que está registrado.** Cada linha da tabela da seção de IA foi conferida contra o "O que precisamos ajustar" da etapa. Onde o registro não dizia que a IA errou (Etapa 7), a linha descreve o ponto de revisão, não um erro.
- **Etapa 6 sem exagero.** O agendamento do n8n segue na `dev`; a `production` recebeu o incremental pelo pipeline em 14/12. O README diz isso em vez de afirmar que a `production` já é atualizada pelo n8n.
