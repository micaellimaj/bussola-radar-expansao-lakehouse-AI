# prompts/ — Registro do processo com IA

O enunciado avalia o **uso de IA** pela pasta `prompts/` e pela seção "Como usamos IA" do
README: elas precisam mostrar um processo real. Por isso o registro inclui o que a IA errou
e o que nós corrigimos, não só os acertos.

## Um arquivo por etapa

| Arquivo | Etapa |
|---|---|
| `01_planejamento.md` | 1 — prd, spec, agents |
| `02_exploracao.md` | 2 — Exploração das APIs |
| `03_bronze.md` | 3 — Ingestão |
| `04_silver.md` | 4 — Silver |
| `05_gold.md` | 5 — Gold e ranking |
| `06_n8n.md` | 6 — Automação |
| `07_streamlit.md` | 7 — Dashboard |
| `08_readme.md` | 8 — README e pitch |

## Modelo de registro

Copie o bloco abaixo para cada prompt relevante. Prompt de "corrige essa vírgula" não
precisa entrar; registre os que mudaram o rumo do trabalho.

```markdown
## <título curto do que foi pedido>

- **Quem:** <nome>
- **Data:** dd/mm/aaaa
- **Ferramenta:** Claude Code | ChatGPT | Cursor | ...
- **Contexto dado à IA:** <ex.: agents.md + spec.md §2 + amostra ibge_populacao_2026.json>

### Prompt
<o texto do prompt, sem segredos>

### O que a IA entregou
<resumo, com link para o arquivo ou commit>

### O que precisamos ajustar
<o que estava errado, incompleto ou genérico e como corrigimos. Se não houve ajuste, diga
o que foi conferido para ter certeza.>
```

## Regras

- **Nunca** cole senha, connection string ou token num prompt, nem aqui.
- Se o prompt foi longo, resuma o meio, mas mantenha a instrução principal literal.
- O ajuste humano é a parte mais importante do registro. É ela que mostra que revisamos.
