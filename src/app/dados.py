
import pandas as pd
import streamlit as st

from sqlalchemy import Engine, text
from src.db import criar_engine


@st.cache_resource
def obter_engine() -> Engine:
    """Reutiliza a engine de conexão com o Neon."""

    return criar_engine("DATABASE_URL_APP")


@st.cache_data(ttl=3600)
def consultar_dados(query: str) -> pd.DataFrame:
    """Executa uma consulta SQL e retorna um DataFrame."""

    engine = obter_engine()

    with engine.connect() as conexao:
        df = pd.read_sql_query(
            text(query),
            conexao
        )

    return df


def carregar_ranking() -> pd.DataFrame:
    """Carrega o ranking de expansão municipal."""

    query = """
        SELECT *
        FROM gold.ranking_expansao
        ORDER BY posicao_brasil
    """

    return consultar_dados(query)


def carregar_indicadores() -> pd.DataFrame:
    """Carrega os indicadores municipais."""

    query = """
        SELECT *
        FROM gold.indicadores_municipio
        ORDER BY nome_municipio
    """

    return consultar_dados(query)


def carregar_macro() -> pd.DataFrame:
    """Carrega o contexto macroeconômico."""

    query = """
        SELECT *
        FROM gold.contexto_macro
        ORDER BY mes
    """

    return consultar_dados(query)
