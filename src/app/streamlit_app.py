"""Dashboard Radar de Expansão — consumo da camada Gold do Neon."""

import sys
from pathlib import Path

import plotly.express as px
import streamlit as st

# Garante a importação de src quando o Streamlit executa este arquivo diretamente.
RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.app.dados import carregar_indicadores, carregar_macro, carregar_ranking  # noqa: E402


COR_DESTAQUE = "#0F766E"
COR_COMPARACAO = "#CBD5E1"

ROTULOS_PORTE = {
    "ate_50_mil": "Até 50 mil habitantes",
    "50_a_100_mil": "De 50 a 100 mil habitantes",
    "100_a_500_mil": "De 100 a 500 mil habitantes",
    "acima_500_mil": "Acima de 500 mil habitantes",
}

COLUNAS_RANKING = {
    "posicao_brasil": "Ranking Brasil",
    "posicao_uf": "Ranking UF",
    "posicao_regiao": "Ranking Região",
    "nome_municipio": "Município",
    "sigla_uf": "UF",
    "nota_final": "Score final",
    "nota_poder_compra": "Poder de compra",
    "nota_mercado": "Mercado",
    "nota_densidade": "Densidade",
    "nota_crescimento": "Crescimento",
    "nota_dinamismo": "Dinamismo",
}


def formatar_numero(valor: int | float, casas: int = 0) -> str:
    """Formata números com separadores brasileiros."""
    return (
        f"{valor:,.{casas}f}"
        .replace(",", "X")
        .replace(".", ",")
        .replace("X", ".")
    )


def limpar_filtros() -> None:
    """Restaura os filtros antes da próxima execução do script."""
    st.session_state["filtro_regiao"] = []
    st.session_state["filtro_uf"] = []
    st.session_state["filtro_porte"] = []
    st.session_state["filtro_top_n"] = 20


# 1. CONFIGURAÇÃO DA PÁGINA
st.set_page_config(
    page_title="Bússola | Radar de Expansão",
    page_icon="🧭",
    layout="wide",
    initial_sidebar_state="expanded",
)

# 2. CABEÇALHO
st.title("Radar de Expansão")
st.subheader("Inteligência territorial e econômica")
st.write(
    "Identificação de municípios estratégicos "
    "para expansão de uma rede de academias."
)
st.divider()

# 3. CARREGAMENTO DOS DADOS
try:
    with st.spinner("Carregando dados do Neon..."):
        df_ranking = carregar_ranking()
        df_indicadores = carregar_indicadores()
        df_macro = carregar_macro()
except Exception:
    # Não expõe credenciais ou detalhes internos do banco na interface pública.
    st.error(
        "Não foi possível carregar os dados. "
        "Verifique a conexão e as permissões de leitura no banco."
    )
    st.stop()

# 4. FILTROS DINÂMICOS
st.sidebar.title("Filtros")
st.sidebar.caption("Seleção vazia equivale a todos os valores.")

regioes = sorted(df_indicadores["nome_regiao"].dropna().unique())
regioes_selecionadas = st.sidebar.multiselect(
    label="Região",
    options=regioes,
    key="filtro_regiao",
    placeholder="Todas as regiões",
)

df_indicadores_filtrado = df_indicadores.copy()
if regioes_selecionadas:
    df_indicadores_filtrado = df_indicadores_filtrado.loc[
        df_indicadores_filtrado["nome_regiao"].isin(regioes_selecionadas)
    ]

# O filtro de UF depende da região. Remove seleções que se tornaram inválidas.
estados = sorted(df_indicadores_filtrado["sigla_uf"].dropna().unique())
if "filtro_uf" in st.session_state:
    ufs_anteriores = st.session_state["filtro_uf"]
    ufs_validas = [uf for uf in ufs_anteriores if uf in estados]
    if ufs_validas != ufs_anteriores:
        st.session_state["filtro_uf"] = ufs_validas

estados_selecionados = st.sidebar.multiselect(
    label="Estado",
    options=estados,
    key="filtro_uf",
    placeholder="Todos os estados",
)
if estados_selecionados:
    df_indicadores_filtrado = df_indicadores_filtrado.loc[
        df_indicadores_filtrado["sigla_uf"].isin(estados_selecionados)
    ]

portes_selecionados = st.sidebar.multiselect(
    label="Porte populacional",
    options=list(ROTULOS_PORTE),
    format_func=lambda porte: ROTULOS_PORTE[porte],
    key="filtro_porte",
    placeholder="Todos os portes",
)
if portes_selecionados:
    df_indicadores_filtrado = df_indicadores_filtrado.loc[
        df_indicadores_filtrado["porte"].isin(portes_selecionados)
    ]

st.sidebar.divider()
st.sidebar.subheader("Configurações do ranking")
if "filtro_top_n" not in st.session_state:
    st.session_state["filtro_top_n"] = 20

top_n = st.sidebar.slider(
    label="Quantidade de municípios no gráfico",
    min_value=5,
    max_value=50,
    step=5,
    key="filtro_top_n",
)
st.sidebar.button("Limpar filtros", on_click=limpar_filtros)

# Propaga os filtros para a tabela do ranking por meio da chave municipal.
df_ranking_filtrado = df_ranking.loc[
    df_ranking["id_municipio"].isin(df_indicadores_filtrado["id_municipio"])
].sort_values("posicao_brasil").copy()

# 5. INDICADORES DINÂMICOS
total_municipios = len(df_indicadores_filtrado)
total_elegiveis = len(df_ranking_filtrado)
total_estados = df_ranking_filtrado["sigla_uf"].nunique()
taxa_elegibilidade = (
    total_elegiveis / total_municipios * 100 if total_municipios else 0.0
)

col1, col2, col3, col4 = st.columns(4)
col1.metric("Municípios analisados", formatar_numero(total_municipios))
col2.metric("Municípios elegíveis", formatar_numero(total_elegiveis))
col3.metric("UFs no ranking", formatar_numero(total_estados))
col4.metric(
    "Taxa de elegibilidade",
    f"{formatar_numero(taxa_elegibilidade, 2)}%" if total_municipios else "—",
)
st.caption("Indicadores calculados conforme os filtros selecionados.")
st.divider()

# 6. ABAS
aba1, aba2, aba3 = st.tabs([
    "Ranking de expansão",
    "Indicadores municipais",
    "Contexto macroeconômico",
])

# 6.1. RANKING DE EXPANSÃO
with aba1:
    st.subheader("Ranking de expansão municipal")

    if df_ranking_filtrado.empty:
        st.warning("Nenhum município elegível encontrado para os filtros selecionados.")
    else:
        df_top = df_ranking_filtrado.head(top_n).copy()
        df_top["municipio_uf"] = (
            df_top["nome_municipio"] + " - " + df_top["sigla_uf"]
        )

        # Narrativa executiva: até cinco candidatos do recorte.
        nomes_top_5 = df_top["municipio_uf"].head(5).tolist()
        frase_top_5 = ", ".join(nomes_top_5)
        st.markdown(f"**Prioridades para análise de expansão:** {frase_top_5}.")
        st.caption(
            "Seleção baseada no score oficial e nos filtros aplicados. "
            "O ranking é uma triagem inicial, não uma decisão final de investimento."
        )

        # Gráfico: todas as configurações são aplicadas antes da renderização.
        cores = [
            COR_DESTAQUE if i < 5 else COR_COMPARACAO
            for i in range(len(df_top))
        ]
        fig_ranking = px.bar(
            df_top,
            x="nota_final",
            y="municipio_uf",
            orientation="h",
            text_auto=".1f",
            hover_data={
                "posicao_brasil": True,
                "populacao": True,
                "pib_per_capita_reais": ":,.2f",
                "densidade_hab_km2": ":,.2f",
            },
            labels={
                "nota_final": "Score de expansão",
                "municipio_uf": "Município",
                "posicao_brasil": "Ranking Brasil",
                "populacao": "População",
                "pib_per_capita_reais": "PIB per capita (R$)",
                "densidade_hab_km2": "Densidade (hab/km²)",
            },
        )
        fig_ranking.update_traces(
            marker_color=cores,
            textposition="outside",
            cliponaxis=False,
        )
        fig_ranking.update_layout(
            xaxis_title="Score de expansão (0 a 100)",
            yaxis_title=None,
            height=max(350, len(df_top) * 30 + 100),
            showlegend=False,
            margin=dict(l=10, r=40, t=20, b=20),
            separators=",.",
        )
        fig_ranking.update_xaxes(
            range=[0, 108],
            tickvals=[0, 20, 40, 60, 80, 100],
            showgrid=False,
        )
        fig_ranking.update_yaxes(
            categoryorder="array",
            categoryarray=df_top["municipio_uf"].tolist(),
            autorange="reversed",
            showgrid=False,
        )
        st.plotly_chart(fig_ranking)
        st.caption(
            f"Exibindo {len(df_top)} de {total_elegiveis} municípios elegíveis. "
            "Em verde: até cinco melhores candidatos do recorte."
        )
        st.divider()

        # Tabela completa do recorte, sem limitar ao Top N do gráfico.
        st.subheader("Detalhamento do ranking")
        df_tabela = df_ranking_filtrado.loc[:, list(COLUNAS_RANKING)].rename(
            columns=COLUNAS_RANKING
        )
        st.dataframe(
            df_tabela,
            hide_index=True,
            column_config={
                "Score final": st.column_config.ProgressColumn(
                    "Score final",
                    min_value=0,
                    max_value=100,
                    format="%.1f",
                ),
            },
        )
        st.caption("As posições Brasil, UF e Região são as oficiais da camada Gold.")

        csv = df_tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig")
        st.download_button(
            label="Baixar ranking em CSV",
            data=csv,
            file_name="ranking_expansao.csv",
            mime="text/csv",
        )

# 6.2. INDICADORES MUNICIPAIS
with aba2:
    st.subheader("Indicadores municipais")
    if df_indicadores_filtrado.empty:
        st.info("Nenhum município encontrado para os filtros selecionados.")
    else:
        st.dataframe(df_indicadores_filtrado, hide_index=True)

# 6.3. CONTEXTO MACROECONÔMICO
with aba3:
    st.subheader("Contexto macroeconômico")
    st.caption("Indicadores nacionais — não são afetados pelos filtros municipais.")
    if df_macro.empty:
        st.info("Nenhum indicador macroeconômico disponível.")
    else:
        st.dataframe(df_macro, hide_index=True)

# 7. RODAPÉ
st.divider()
st.caption("Bússola Pública | Squad LegoDados | Fontes: IBGE e Banco Central do Brasil.")
