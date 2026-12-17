from sqlalchemy import Engine, create_engine

from src.config import obter_variavel


def _usar_psycopg2(url: str) -> str:
    return url.replace("postgresql://", "postgresql+psycopg2://", 1)


def criar_engine(variavel: str = "DATABASE_URL") -> Engine:
    return create_engine(_usar_psycopg2(obter_variavel(variavel)), pool_pre_ping=True)
