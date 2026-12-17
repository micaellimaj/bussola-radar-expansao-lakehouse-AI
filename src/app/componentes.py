"""Componentes comuns da interface."""

import pandas as pd
import streamlit as st

from src.app.utils import formatar_numero


def exibir_kpis(df_indicadores_filtrado: pd.DataFrame, df_ranking_filtrado: pd.DataFrame) -> None:
    """Indicadores do recorte territorial."""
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


def exibir_cabecalho() -> None:
    st.caption("BÚSSOLA PÚBLICA  /  INTELIGÊNCIA TERRITORIAL E ECONÔMICA")
    st.title("Radar de Expansão")
    st.write("Mercados prioritários para uma rede de academias de mensalidade acessível.")
    st.divider()


def exibir_rodape() -> None:
    st.divider()
    st.caption("Bússola Pública | Squad LegoDados | Fontes: IBGE e Banco Central do Brasil.")
