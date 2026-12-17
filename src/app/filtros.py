"""Filtros territoriais e propagação por chave municipal."""

import pandas as pd
import streamlit as st

from src.app.constantes import ROTULOS_PORTE


def limpar_filtros() -> None:
    """Restaura os filtros antes da próxima execução do script."""
    st.session_state["filtro_regiao"] = []
    st.session_state["filtro_uf"] = []
    st.session_state["filtro_porte"] = []
    st.session_state["filtro_top_n"] = 20
    st.session_state.pop("perfil_municipio", None)


def exibir_filtros(
    df_indicadores: pd.DataFrame, df_ranking: pd.DataFrame
) -> tuple[pd.DataFrame, pd.DataFrame, int]:
    """Renderiza os controles e devolve os recortes sem alterar a Gold."""
    st.sidebar.subheader("Filtros territoriais")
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
    df_ranking_filtrado = (
        df_ranking.loc[df_ranking["id_municipio"].isin(df_indicadores_filtrado["id_municipio"])]
        .sort_values("posicao_brasil")
        .copy()
    )
    return df_indicadores_filtrado, df_ranking_filtrado, top_n
