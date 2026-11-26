# Organização do squad

O squad **não segue um cronograma fixo**. Toda **segunda-feira, às 21h**, a reunião fecha a
semana anterior e define o que cada um faz na seguinte. Este arquivo guarda o que vale entre
uma reunião e outra.

| | |
|---|---|
| **Entrega final** | domingo, 20/12/2026 |
| **Reunião** | toda segunda-feira, às 21h |
| **Próxima reunião** | segunda, 30/11/2026: fecha as Etapas 1 e 2 e abre a bronze e a silver |

## Esta semana (até a reunião de seg 30/11)

Se possível, todos até **sábado, 28/11**:

1. Ler o prd.md, o spec.md e o agents.md no PR #1 e comentar lá mesmo.
2. Revisar os 4 pontos da descrição do PR #1: pesos do ranking, corte de 100 mil
   habitantes, divisão das frentes e regras do agents.md.
3. Rodar o script de exploração na própria máquina
   (`python -m src.exploracao.explorar_apis`; não precisa de banco).
4. Registrar pelo menos 1 prompt próprio na pasta `prompts/`.

**Revisão e merge:**

- Alguém além do autor aprova o PR #1. O PR #2 só entra depois do #1.
- Merge sempre com *Create a merge commit*, nunca squash: a avaliação olha o histórico.
- A branch da etapa não é apagada depois do merge. Ela fica como registro.

## Frentes sugeridas (a decidir na reunião de segunda)

Ser dono de uma frente quer dizer responder por ela, não fazer tudo sozinho.

| Pessoa | Frente | Etapas |
|---|---|---|
| **Marlon Vargas** | Planejamento, gold e entrega | 1, 2, 5, 8 + pitch |
| **Heitor Nogueira** | Ingestão e banco (Neon) | 3 + carga incremental |
| **Guilherme Santos** | Silver e qualidade | 4 + testes |
| **Micael Lima** | Automação e app | 6, 7 |

## Combinados

- **Nada direto na `main`:** tudo por PR, com revisão de outra pessoa.
- **Uma branch por etapa:** `feature/Etapa-<n>-<Nome>` (lista no
  [agents.md](../agents.md#fluxo-de-trabalho-no-git)).
- **Commits no padrão do agents.md:** `feat(ingestao): …`, `docs(spec): …`.
- **Senha e string de conexão só no privado**, nunca no grupo nem no Git.
- **Mudou regra?** Muda o spec ou o prd no mesmo PR.

## Decisões registradas

| Data | Decisão | Detalhe |
|---|---|---|
| 24/11 | **Cliente** | Rede de academias de mensalidade acessível ([prd.md](../prd.md)) |
| 24/11 | **Banco** | **Neon** no lugar do Supabase: projeto do squad, criado pelo Micael na conta dele, banco `neondb`, branch `production`. Todas as etapas rodam só nele. |
| 24/11 | **Repositório** | `micaellimaj/bussola-radar-expansao-lakehouse-AI` (privado), criado pelo Micael. É o entregável do squad. |
| 25/11 | **Git** | Uma branch por etapa, padrão proposto pelo Micael |
| 25/11 | **Organização** | Sem cronograma fixo: a reunião de segunda às 21h define a semana |

**Em aberto para a reunião de 30/11:** os pesos do ranking (prd §4.2), o corte de 100 mil
habitantes e a divisão das frentes.

## Riscos técnicos e o que fazer

| Risco | Sinal | Resposta |
|---|---|---|
| *Execute Command* desabilitado no n8n 2.x | O nó não aparece | `NODES_EXCLUDE=[]` no Docker; plano B no spec §6. Testar cedo: o enunciado lista "deixar o n8n para a última semana" como erro comum. |
| API do IBGE ou do BCB instável | HTTP 500 / 502 | Retentativa + divisão do lote; a bronze guarda tudo, então não é preciso chamar de novo |
| Compute do Neon gratuito dorme após ~5 min sem uso | Primeira consulta mais lenta | Normal; o cache do Streamlit esconde |
| Um teste estraga a base oficial | Dados estranhos na `production` | Desenvolver só na branch `dev`; *Reset from parent* se estragar |
| Divergência sobre critérios do ranking | A discussão volta toda semana | Decidir na reunião de segunda; depois, só por PR no prd e no toml |
| Alguém fica sem tempo numa semana | A tarefa da semana não fecha | Avisar no grupo assim que perceber; a reunião de segunda redistribui |

> 📌 O IBGE costuma publicar o PIB dos Municípios em meados de dezembro. Se o PIB 2024 sair
> antes da entrega, é a prova ao vivo de que o n8n pega o dado novo sozinho.
