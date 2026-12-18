"""Metodologia oficial e simulação de cenários."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.app.constantes import COR_DESTAQUE
from src.app.utils import formatar_numero

REPO = "https://github.com/micaellimaj/bussola-radar-expansao-lakehouse-AI/blob/main"

CRITERIOS_METODO = {
    "poder_compra": (
        "Poder de compra",
        "PIB per capita",
        "Potencial econômico local; não é renda familiar.",
    ),
    "mercado": ("Tamanho de mercado", "População estimada", "Dimensão do mercado potencial."),
    "densidade": (
        "Densidade demográfica",
        "Habitantes por km²",
        "Concentração territorial dos consumidores.",
    ),
    "crescimento": (
        "Crescimento populacional",
        "Crescimento anualizado da população",
        "Expansão potencial da base de consumidores.",
    ),
    "dinamismo": (
        "Dinamismo econômico",
        "Crescimento real anualizado do PIB",
        "Dinamismo da economia local, descontada a inflação.",
    ),
}


def simular_ranking(ranking: pd.DataFrame, pesos: dict[str, int]) -> pd.DataFrame:
    """Cenário hipotético nacional, usando as notas publicadas (já arredondadas)."""
    if set(pesos) != set(CRITERIOS_METODO) or any(v < 0 for v in pesos.values()):
        raise ValueError("Informe pesos não negativos para os cinco critérios.")
    soma = sum(pesos.values())
    if soma <= 0:
        raise ValueError("A soma dos pesos deve ser positiva.")
    resultado = ranking.copy()
    # A Gold publica notas com uma casa decimal. Usa inteiros em décimos
    # para reproduzir o arredondamento meio para cima do cenário sem erro binário.
    notas = resultado[[f"nota_{c}" for c in pesos]].apply(pd.to_numeric, errors="raise")
    if notas.isna().any().any() or not notas.ge(0).all().all() or not notas.le(100).all().all():
        raise ValueError("Notas ausentes ou fora do intervalo de 0 a 100.")
    decimos = (notas * 10).round().astype("int64")
    ponderado = sum(decimos[f"nota_{c}"] * peso for c, peso in pesos.items())
    resultado["score_simulado"] = ((2 * ponderado + soma) // (2 * soma)) / 10
    resultado = resultado.sort_values(
        ["score_simulado", "populacao", "id_municipio"], ascending=[False, False, True]
    ).reset_index(drop=True)
    resultado["posicao_simulada"] = resultado.index + 1
    resultado["variacao_posicao"] = resultado["posicao_brasil"] - resultado["posicao_simulada"]
    return resultado


def restaurar_pesos_metodo(pesos: dict[str, int]) -> None:
    for criterio, peso in pesos.items():
        st.session_state[f"metodo_peso_{criterio}"] = peso


def exibir_simulador_metodo(ranking: pd.DataFrame, pesos_oficiais: dict[str, float]) -> None:
    st.subheader("Simule outros critérios de prioridade")
    st.caption(
        "Cenário hipotético nacional, independente dos filtros territoriais. "
        "Não altera a Gold, os pesos oficiais ou qualquer outra página."
    )
    if ranking.empty:
        st.info("Não há municípios elegíveis para simular.")
        return
    # Controles inteiros de 0 a 100; os pesos são normalizados pela soma.
    iniciais = {c: round(p * 100) for c, p in pesos_oficiais.items()}
    st.button(
        "Restaurar pesos oficiais",
        key="metodo_reset",
        on_click=restaurar_pesos_metodo,
        args=(iniciais,),
    )
    colunas = st.columns(2)
    pesos = {}
    for i, (criterio, (nome, _, _)) in enumerate(CRITERIOS_METODO.items()):
        key = f"metodo_peso_{criterio}"
        if key not in st.session_state:
            st.session_state[key] = iniciais[criterio]
        pesos[criterio] = colunas[i % 2].slider(nome, 0, 100, key=key)
    soma = sum(pesos.values())
    if not soma:
        st.warning("Aumente pelo menos um peso para calcular o cenário.")
        return
    st.caption(
        f"Soma informada: {soma}. Os pesos são convertidos proporcionalmente para totalizar 100%."
    )
    tabela_pesos = pd.DataFrame(
        [
            {
                "Critério": CRITERIOS_METODO[c][0],
                "Peso oficial (%)": pesos_oficiais[c] * 100,
                "Peso efetivo simulado (%)": p / soma * 100,
            }
            for c, p in pesos.items()
        ]
    )
    st.dataframe(
        tabela_pesos,
        hide_index=True,
        column_config={
            "Peso oficial (%)": st.column_config.NumberColumn(format="%.2f"),
            "Peso efetivo simulado (%)": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    try:
        simulado = simular_ranking(ranking, pesos)
    except ValueError:
        st.warning("Não foi possível simular: verifique as notas publicadas na Gold.")
        return
    ids_oficiais = set(ranking.nsmallest(5, "posicao_brasil")["id_municipio"])
    ids_simulados = set(simulado.head(5)["id_municipio"])
    col1, col2 = st.columns(2)
    lider = simulado.iloc[0]
    col1.metric("Líder do cenário simulado", f"{lider['nome_municipio']} - {lider['sigla_uf']}")
    col2.metric(
        "Candidatos mantidos no Top 5",
        f"{len(ids_oficiais & ids_simulados)} de {len(ids_oficiais)}",
    )
    st.caption(
        "A simulação usa notas já arredondadas da Gold; mesmo com os pesos oficiais, "
        "pequenas diferenças de score e posição podem ocorrer. O ranking oficial é soberano."
    )
    st.markdown("**Top 5 do cenário hipotético**")
    campos = {
        "posicao_simulada": "Posição simulada",
        "posicao_brasil": "Posição oficial",
        "nome_municipio": "Município",
        "sigla_uf": "UF",
        "nota_final": "Score oficial",
        "score_simulado": "Score simulado",
        "variacao_posicao": "Posições ganhas (+) / perdidas (-)",
    }
    st.dataframe(
        simulado.head(5)[list(campos)].rename(columns=campos),
        hide_index=True,
        column_config={
            nome: st.column_config.NumberColumn(format="%.1f")
            for nome in ("Score oficial", "Score simulado")
        },
    )
    opcoes = simulado.sort_values(["nome_municipio", "sigla_uf"])
    rotulos = opcoes["nome_municipio"] + " - " + opcoes["sigla_uf"]
    nomes = dict(zip(opcoes["id_municipio"], rotulos, strict=True))
    ids = opcoes["id_municipio"].tolist()
    municipio = st.selectbox(
        "Comparar um município elegível",
        ids,
        index=ids.index(lider["id_municipio"]),
        format_func=lambda id_: nomes[id_],
        key="metodo_municipio",
    )
    linha = simulado.loc[simulado["id_municipio"].eq(municipio)].iloc[0]
    col1, col2, col3 = st.columns(3)
    col1.metric("Score oficial", formatar_numero(float(linha["nota_final"]), 1))
    col2.metric("Score simulado", formatar_numero(float(linha["score_simulado"]), 1))
    col3.metric(
        "Posição simulada",
        f"{int(linha['posicao_simulada'])}º",
        delta=f"{int(linha['variacao_posicao']):+d} posições",
    )
    detalhes = pd.DataFrame(
        [
            {
                "Critério": CRITERIOS_METODO[c][0],
                "Nota publicada": float(linha[f"nota_{c}"]),
                "Peso simulado (%)": p / soma * 100,
                "Contribuição simulada (pontos)": float(linha[f"nota_{c}"]) * p / soma,
            }
            for c, p in pesos.items()
        ]
    )
    st.dataframe(
        detalhes,
        hide_index=True,
        column_config={
            "Peso simulado (%)": st.column_config.NumberColumn(format="%.2f"),
            "Contribuição simulada (pontos)": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    st.download_button(
        "Baixar cenário simulado (CSV)",
        simulado[list(campos)]
        .rename(columns=campos)
        .to_csv(index=False, sep=";", decimal=",")
        .encode("utf-8-sig"),
        file_name="ranking_cenario_hipotetico.csv",
        mime="text/csv",
        key="metodo_csv",
    )


def exibir_metodologia(
    ranking: pd.DataFrame, indicadores: pd.DataFrame, macro: pd.DataFrame
) -> None:
    """Documenta a metodologia oficial sem alterar os dados da Gold."""
    from src.config import carregar_ranking as carregar_config_ranking

    config = carregar_config_ranking()
    pesos = config["pesos"]
    janelas = config["janelas"]
    pop_min = config["elegibilidade"]["populacao_min"]
    versao = config["versao_criterios"]
    st.subheader("Como identificamos os municípios prioritários?")
    st.write(
        "A análise combina cinco indicadores municipais em um score de 0 a 100, "
        "para apoiar a triagem de mercados de uma rede de academias de mensalidade acessível."
    )
    st.caption(
        "Metodologia nacional: os filtros territoriais não alteram "
        "os percentis nem os pesos oficiais."
    )
    col1, col2, col3 = st.columns(3)
    col1.metric("Universo municipal", formatar_numero(len(indicadores)))
    col2.metric("Municípios elegíveis", formatar_numero(len(ranking)))
    col3.metric("Versão da configuração", versao)
    versoes_gold = (
        set(ranking["versao_criterios"].dropna().astype(str)) if not ranking.empty else set()
    )
    divergencia = bool(versoes_gold and versoes_gold != {versao})
    if divergencia:
        st.warning(
            "A versão dos critérios na Gold difere da configuração local. "
            "Confirme a configuração usada na carga antes de interpretar os pesos abaixo."
        )
    st.caption(
        "Versões registradas na Gold: " + (", ".join(sorted(versoes_gold)) or "Não disponível")
    )
    st.markdown("### 1. Elegibilidade")
    st.write(
        f"População estimada de pelo menos {formatar_numero(pop_min)} habitantes, "
        "sem limite superior, e disponibilidade dos cinco indicadores usados no score. "
        "Municípios sem os dados necessários permanecem consultáveis no perfil municipal, "
        "mas ficam fora do ranking."
    )
    st.markdown("### 2. Critérios e pesos da configuração")
    criterios = pd.DataFrame(
        [
            {
                "Critério": nome,
                "Peso (%)": pesos[c] * 100,
                "Indicador": indicador,
                "Justificativa": motivo,
            }
            for c, (nome, indicador, motivo) in CRITERIOS_METODO.items()
        ]
    )
    fig = go.Figure(
        go.Bar(
            x=criterios["Peso (%)"],
            y=criterios["Critério"],
            orientation="h",
            marker_color=COR_DESTAQUE,
            text=[f"{formatar_numero(v, 1)}%" for v in criterios["Peso (%)"]],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{x:.1f}%<extra></extra>",
        )
    )
    fig.update_layout(
        height=300,
        showlegend=False,
        separators=",.",
        margin=dict(l=10, r=40, t=10, b=15),
        xaxis_title="Peso no score (%)",
    )
    fig.update_xaxes(range=[0, max(10, float(criterios["Peso (%)"].max()) * 1.2)], showgrid=False)
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, key="metodo_pesos_grafico")
    st.dataframe(
        criterios,
        hide_index=True,
        column_config={"Peso (%)": st.column_config.NumberColumn(format="%.1f")},
    )
    st.markdown("### 3. Normalização e score")
    st.write(
        "A nota é o percentil de cada indicador entre todos os municípios elegíveis do Brasil. "
        "A ordenação é crescente e empates recebem a menor posição do grupo."
    )
    st.latex(r"n_{ij}=100\,\frac{r_{ij}-1}{N-1}\quad (N>1)")
    st.caption(
        "N: número de elegíveis; r: posição crescente do indicador. Se N = 1, a nota é zero."
    )
    st.latex(r"S_i=\sum_{j=1}^{5} w_j n_{ij},\qquad \sum_{j=1}^{5}w_j=1")
    formula = " + ".join(
        f"{pesos[c]:.6g} \\cdot n_{{{i}}}" for i, c in enumerate(CRITERIOS_METODO, 1)
    )
    st.latex("S_i=" + formula)
    st.write(
        "O pipeline pondera as notas antes de arredondá-las. O score final é arredondado "
        "para uma casa decimal (meio para cima). Desempates: maior população e, depois, "
        "menor código IBGE. As posições nacionais, estaduais e regionais são oficiais da Gold."
    )
    with st.expander("Regras de cálculo dos indicadores"):
        st.markdown(
            "- **PIB per capita:** PIB em reais dividido pela população do mesmo ano; "
            "se indisponível, usa-se a estimativa disponível mais próxima e posterior.\n"
            "- **Densidade:** população recente dividida pela área territorial de "
            f"{janelas['ano_area_territorial']}.\n"
            "- **Crescimento populacional:** taxa anualizada desde "
            f"{janelas['ano_base_crescimento_populacao']}.\n"
            "- **Dinamismo:** crescimento real anualizado do PIB desde "
            f"{janelas['ano_base_crescimento_pib']}, descontando a inflação acumulada pelo IPCA."
        )
        st.latex(r"g=100\left[\left(\frac{V_f}{V_0}\right)^{1/t}-1\right]")
        st.caption(
            "No crescimento real do PIB, a razão V_f/V_0 é dividida pelo fator de inflação "
            "acumulado antes da anualização."
        )
    st.divider()
    if divergencia:
        st.info("Simulador indisponível até conciliar a versão dos critérios.")
    else:
        exibir_simulador_metodo(ranking, pesos)
    st.divider()
    st.markdown("### 4. Fontes de dados e linhagem")
    st.markdown(
        "- [IBGE — SIDRA](https://sidra.ibge.gov.br/): população, PIB, área territorial e IPCA.\n"
        "- [IBGE — API de Localidades]"
        "(https://servicodados.ibge.gov.br/api/docs/localidades): municípios, UFs e regiões.\n"
        "- [Banco Central — SGS]"
        "(https://www.bcb.gov.br/estabilidadefinanceira/seriestemporais): Selic e câmbio."
    )
    st.code("APIs → Bronze (JSON) → Silver (dados tratados) → Gold → Streamlit", language=None)
    st.caption(
        "A Gold registra referências de origem e timestamps; a rastreabilidade detalhada "
        "permanece no banco. O dashboard consulta somente a camada Gold."
    )
    datas = []
    for nome, df, campo in [
        ("Ranking", ranking, "calculado_em"),
        ("Indicadores municipais", indicadores, "atualizado_em"),
        ("Contexto macroeconômico", macro, "atualizado_em"),
    ]:
        data = pd.to_datetime(df[campo], errors="coerce", utc=True).max() if campo in df else pd.NaT
        rotulo = (
            data.tz_convert("America/Sao_Paulo").strftime("%d/%m/%Y %H:%M")
            if pd.notna(data)
            else "Não disponível"
        )
        datas.append({"Conjunto": nome, "Última atualização (Brasília)": rotulo})
    st.dataframe(pd.DataFrame(datas), hide_index=True)
    st.caption(
        "Atualização semanal prevista via n8n. "
        "As datas acima refletem a carga efetivamente registrada. "
        "Resultados em cache por até uma hora, conforme a especificação."
    )
    st.markdown("### 5. Limitações e uso responsável")
    st.markdown(
        "- PIB per capita não equivale à renda disponível das famílias; "
        "indústria, mineração e royalties podem distorcê-lo.\n"
        "- Densidade municipal mistura áreas urbanas e rurais e não mede o raio de "
        "atendimento de uma academia.\n"
        "- PIB municipal tem defasagem; os anos de referência dos indicadores podem ser "
        "diferentes.\n"
        f"- Estimativas populacionais anteriores a {janelas['ano_base_crescimento_populacao']} "
        "têm quebra de base; não são usadas no crescimento.\n"
        "- O modelo não inclui concorrência, faixa etária, aluguel, localização "
        "intramunicipal, previsão de matrículas ou retorno financeiro.\n"
        "- O contexto macroeconômico é nacional e separado da nota municipal.\n"
        "- Os critérios foram definidos para um cliente hipotético e precisam ser validados "
        "com um cliente real."
    )
    st.info(
        "Use o ranking como triagem para estudos de mercado e viabilidade, "
        "não como decisão automática de investimento."
    )
    st.markdown(
        f"Documentação: [PRD]({REPO}/prd.md) · "
        f"[Especificação técnica]({REPO}/spec.md) · "
        f"[Configuração dos pesos]({REPO}/config/ranking.toml)"
    )
