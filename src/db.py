"""Engine SQLAlchemy para o Neon."""

from sqlalchemy import Engine, create_engine

from src.config import obter_variavel


def _usar_psycopg2(url: str) -> str:
    # O SQLAlchemy 2.1 assume o driver psycopg (v3) para "postgresql://".
    # O projeto usa psycopg2, entao o driver e escolhido aqui.
    return url.replace("postgresql://", "postgresql+psycopg2://", 1)


def criar_engine(variavel: str = "DATABASE_URL") -> Engine:
    """Cria a engine. `DATABASE_URL` e a conexao direta; `DATABASE_URL_APP`, a pooled."""
    return create_engine(_usar_psycopg2(obter_variavel(variavel)), pool_pre_ping=True)
