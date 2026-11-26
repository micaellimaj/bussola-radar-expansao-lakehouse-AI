# Radar de Expansão

**Onde abrir as próximas 5 academias?** Um lakehouse que cruza dados oficiais do IBGE e do
Banco Central e entrega um ranking de municípios para uma rede de academias decidir com
dado, e não com achismo.

Projeto Integrador 2 da pós-graduação em Engenharia de Dados e IA. Continua o cenário da
**Bússola Pública** do Projeto 1.

> 🚧 **Em construção.** Entrega em 20/12/2026. O andamento está na tabela abaixo.

## O problema

Redes de varejo escolhem a próxima cidade no feeling: "parece que está crescendo", "o
concorrente abriu lá". Os dados para decidir melhor são públicos e gratuitos, mas estão
espalhados em APIs com formatos e periodicidades diferentes. Falta engenharia de dados.

## O cliente

Uma **rede de academias de mensalidade acessível** (hipotética) que quer abrir 5 unidades
no próximo ano em **cidades com 100 mil habitantes ou mais**. O ranking pesa o poder de
compra, o tamanho do mercado, a densidade, o crescimento da população e o dinamismo
econômico. O cenário
macro (Selic, IPCA e dólar) diz se é hora de expandir ou de esperar. Detalhes no
[prd.md](prd.md).

## Arquitetura

```mermaid
flowchart LR
    IBGE["API IBGE"] --> B[("bronze<br/>JSON bruto")]
    BCB["API Banco Central"] --> B
    B --> S[("silver<br/>modelo estrela")]
    S --> G[("gold<br/>ranking + indicadores + macro")]
    G --> APP["Streamlit"]
    N8N["n8n<br/>semanal"] -. dispara .-> B
```

Neon (PostgreSQL serverless) com os schemas `bronze`, `silver` e `gold`.
Detalhes no
[spec.md](spec.md).

## Andamento

| Etapa | Status | Onde |
|---|---|---|
| 1. Planejamento com IA | 🟡 Rascunho pronto, em revisão pelo squad | [prd.md](prd.md) · [spec.md](spec.md) · [agents.md](agents.md) |
| 2. Exploração das APIs | ✅ Feita (24/11) | [docs/exploracao_apis.md](docs/exploracao_apis.md) |
| 3. Camada bronze | ⏳ Pendente | branch `feature/Etapa-3-Camada-Bronze` |
| 4. Camada silver | ⏳ Pendente | — |
| 5. Camada gold | ⏳ Pendente | [config/ranking.toml](config/ranking.toml) |
| 6. Automação n8n | ⏳ Pendente | — |
| 7. Dashboard Streamlit | ⏳ Pendente | — |
| 8. GitHub e README | 🔁 Contínua | este arquivo |

O squad se organiza numa reunião toda segunda às 21h. Prazo, pendências da semana, decisões e
riscos: [docs/cronograma.md](docs/cronograma.md).

## Como rodar (até a Etapa 2)

```bash
python -m venv .venv
.venv\Scripts\activate               # Linux/Mac: source .venv/bin/activate
pip install -r requirements-dev.txt

python -m src.exploracao.explorar_apis
```

A exploração não precisa de banco nem de chave. As instruções completas (Neon,
pipeline e Streamlit) entram aqui conforme as etapas ficam prontas; a versão técnica está
no [spec.md §9](spec.md#9-stack-e-como-rodar).

## Como usamos IA neste projeto

Planejamos com IA antes de escrever código e registramos o processo:

- **[agents.md](agents.md):** as regras que qualquer IA segue neste repositório.
- **[prompts/](prompts/):** os prompts principais de cada etapa, o que a IA entregou e o que
  nós corrigimos.

*(Esta seção ganha o balanço final na Etapa 8.)*

## Squad

- Marlon Santana da Silva Vargas
- Heitor Graciani Nogueira
- Guilherme Sobral Santos
- Micael José de Lima
