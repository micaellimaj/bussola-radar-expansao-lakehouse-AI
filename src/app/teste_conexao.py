import pandas as pd

from src.db import criar_engine


engine = criar_engine("DATABASE_URL_APP")

query = """
    SELECT *
    FROM gold.ranking_expansao
    ORDER BY posicao_brasil
    LIMIT 10
"""

with engine.connect() as conexao:

    df_ranking = pd.read_sql_query(
        query,
        conexao
    )

print(df_ranking)

print("\nDimensão do DataFrame:")
print(df_ranking.shape)

print("\nColunas disponíveis:")
print(df_ranking.columns.tolist())