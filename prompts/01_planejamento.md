# Etapa 1 — Planejamento com IA

## 1. Rascunho de prd.md, spec.md, agents.md e cronograma

- **Quem:** Marlon Vargas
- **Data:** 24/11/2026
- **Ferramenta:** Claude Code (VS Code)
- **Contexto dado à IA:** o enunciado completo da Fase 2, salvo como texto na pasta do
  projeto.

### Prompt

> Vamos começar a fase 2? Tenho uma reunião agora à noite com meu squad para alinharmos e
> começar a montar o trabalho. [...] Referente ao GitHub, você criará um novo repositório
> para a fase 2 ou incluirá tudo no mesmo repositório do Data Challenges? [...] Para essa
> reunião, estipule o que cada um pode fazer, porém aqui para mim, já deixe o máximo pronto
> das primeiras etapas. Para isso calcule o número de dias e semanas que temos até o prazo
> final de entrega e através disso deixe pronto um cronograma organizado por essas etapas.
> [...] E já deixe prontas as 2 primeiras etapas para mim, por favor.

Antes de escrever, a IA perguntou o que não estava no enunciado: a data de entrega
(**20/12/2026**), o cliente e quem está no squad. A primeira versão foi feita para uma
**rede de farmácias**.

### O que a IA entregou

Repositório novo (`radar-expansao`), prd, spec, agents, cronograma, `config/ranking.toml`
e o SQL da bronze, todos voltados para farmácias.

## 2. A mesma entrega para uma rede de academias

- **Quem:** Marlon Vargas
- **Data:** 24/11/2026
- **Ferramenta:** Claude Code (VS Code)
- **Contexto dado à IA:** a versão de farmácias completa, mais o enunciado.

### Prompt

> Faça o mesmo trabalho como se escolhêssemos trabalhar com rede de academias.

### O que a IA entregou

Uma segunda versão completa, para academias, para o squad comparar com a de farmácias
antes de decidir o cliente. Foi a escolhida, e é a que está neste repositório:

- [prd.md](../prd.md) reescrito: modelo de mensalidade acessível, 10 perguntas de negócio,
  5 critérios com pesos próprios, elegibilidade a partir de 100 mil habitantes sem teto
  (338 municípios).
- [spec.md](../spec.md) com um agregado a mais (área territorial, 4714/6318), a densidade na
  gold, a nota de densidade no ranking e uma página "Densidade × renda" no Streamlit.
- [config/ranking.toml](../config/ranking.toml) com os pesos de academia.
- O script de exploração ganhou o teste da área territorial.

### O que precisamos ajustar

A IA **não trocou só a palavra "farmácia" por "academia"**. Ela revisou o que muda no
negócio e testou na API antes de escrever:

| Na versão de farmácias | Por que não serve para academia | O que mudou |
|---|---|---|
| Faixa de 50 a 500 mil habitantes | Uma capital comporta várias academias da mesma rede; o enunciado sugere "cidades populosas" | 100 mil ou mais, sem teto |
| Poder de compra com 30% | Mensalidade é gasto discricionário, o primeiro a ser cortado | 35%, o maior peso |
| Sem critério de densidade | O aluno treina perto de casa ou do trabalho | Densidade (população ÷ área do Censo 2022) com 15% |
| Câmbio justificado pelo custo de medicamentos | O que é importado na academia são esteiras e máquinas | Justificativas do sinal macro reescritas |

Ao testar a densidade, a IA achou um problema: Altamira (PA) aparece com cerca de
1 hab/km² por causa da área de floresta. Por isso a densidade ficou com peso baixo e a
limitação foi registrada no prd §7, em vez de esconder o problema.

**Revisão do squad (reunião de 24/11):**

- [x] Cliente escolhido: **academias**. A versão de farmácias foi descartada.
- [ ] Pesos aprovados ou alterados? (revisão até sáb 28/11, decisão na reunião de 30/11)
- [ ] O corte em 100 mil habitantes faz sentido? (revisão até sáb 28/11, decisão na reunião
  de 30/11)

## 3. Troca do Supabase pelo Neon e subida para o repositório do squad

- **Quem:** Marlon Vargas
- **Data:** 25/11/2026
- **Ferramenta:** Claude Code (VS Code)
- **Contexto dado à IA:** a versão de academias, prints do console do Neon e do
  repositório criado pelo Micael.

### Prompt

> Preciso que você crie todas as regras das etapas 1 e 2 para uma rede de academias. Esse é
> o link da Neon, que para essa Fase 2 do projeto estaremos substituindo o Supabase. [...]
> Prepare os commits [...] para eu commitar no repositório do nosso Squad que foi criado
> pelo Micael.

### O que a IA entregou

- Os documentos das Etapas 1 e 2 levados para o repositório do squad, com o Supabase
  trocado pelo Neon em spec, agents, prd, README, SQL, `.env.example` e cronograma.
- Uma seção nova no spec (§9.1) com o que muda no Neon: conexão direta para pipeline e n8n,
  conexão *pooled* para o Streamlit, SSL obrigatório, branch `dev` para desenvolver e
  `production` só para a carga oficial.
- Uma regra nova no agents.md: a IA nunca desenvolve nem testa na branch `production`.
- Os commits separados por assunto e por etapa, uma branch por etapa, prontos para PR.

### O que precisamos ajustar

- **Os prints estavam traduzidos pelo navegador.** "Produção" no Neon é a branch
  `production`, e "principal" no GitHub é a `main`. A IA usou os nomes reais.
- **O `.gitignore` do Micael foi mantido** (é o modelo Python do GitHub). As regras do
  projeto entraram no fim dele, em vez de substituir o arquivo.
- **Uma única variável de conexão não bastava.** O Neon separa conexão direta e *pooled*, e o
  Streamlit deve usar um usuário só de leitura. O `.env.example` passou a ter
  `DATABASE_URL` (direta) e `DATABASE_URL_APP` (*pooled*, leitura).
- **Nenhum identificador real do projeto Neon** (endpoint, ID do projeto) foi para o
  repositório. O `.env.example` só tem marcadores.
- **Correção do Marlon antes do push:** o banco do projeto é o Neon criado pelo Micael, na
  conta do squad, e todas as etapas rodam só nele. Spec, agents, `.env.example` e
  cronograma foram ajustados.
- **Uma branch por etapa (pedido do Micael):** os commits foram separados em
  `feature/Etapa-1-Planejamento-com-IA` e `feature/Etapa-2-Exploracao-das-APIs`, e o
  agents.md passou a documentar o padrão. O SQL da bronze é código, e o enunciado diz que
  a Etapa 1 vem "antes de qualquer código". Por isso ele foi para
  `feature/Etapa-3-Camada-Bronze`.

## 4. Organização semanal no lugar do cronograma

- **Quem:** Marlon Vargas
- **Data:** 25/11/2026
- **Ferramenta:** Claude Code (VS Code)
- **Contexto dado à IA:** a mensagem que o Marlon mandou ao squad depois de abrir os PRs.

### Prompt

> Deixei a mensagem assim, pois não vamos seguir o cronograma criado. Vamos nos organizando
> semanalmente em reunião nas segundas-feiras, às 21:00. [...] Atualize o que foi feito nas
> branches.

### O que a IA entregou

- `docs/cronograma.md` reescrito como **organização do squad**: prazo final, reunião de
  segunda às 21h, pendências da semana, frentes como sugestão, combinados, decisões e riscos.
- Referências ao cronograma antigo tiradas do spec, do agents.md e do README (que marcava cada
  etapa com uma semana).

### O que precisamos ajustar

- **O cronograma de 4 semanas foi descartado pelo squad.** A IA tinha proposto 2 etapas por
  semana com marcos de domingo. O squad preferiu planejar semana a semana, na reunião de
  segunda. Ficou o que continua útil: o prazo final, os riscos técnicos e as decisões já
  tomadas.
- **As frentes por pessoa viraram sugestão** para a reunião de 30/11, em vez de tarefa
  com data.
- **Os commits entraram em cima das branches já enviadas**, sem reescrever o histórico,
  porque os PRs já estavam abertos.
