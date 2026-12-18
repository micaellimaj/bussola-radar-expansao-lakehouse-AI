"""Ranking territorial (P1, P2) e concentração regional (P6)."""

import pandas as pd
import plotly.express as px
import streamlit as st

from src.app.constantes import (
    COLUNAS_RANKING,
    COR_COMPARACAO,
    COR_DESTAQUE,
    COR_OURO,
)
from src.app.utils import formatar_numero


def calcular_concentracao_regional(ranking: pd.DataFrame) -> pd.DataFrame:
    """Conta a representação regional entre as 50 primeiras posições nacionais."""
    top = ranking.sort_values("posicao_brasil").head(50)
    regioes = ["Norte", "Nordeste", "Centro-Oeste", "Sudeste", "Sul"]
    observadas = top["nome_regiao"].fillna("Não informada").value_counts()
    regioes += sorted(set(observadas.index) - set(regioes))
    contagem = observadas.reindex(regioes, fill_value=0)
    resultado = contagem.rename("municipios").rename_axis("regiao").reset_index()
    resultado["participacao_pct"] = resultado["municipios"] / len(top) * 100 if len(top) else 0.0
    return resultado.sort_values(["municipios", "regiao"], ascending=[False, True]).reset_index(
        drop=True
    )


def exibir_concentracao_regional(ranking: pd.DataFrame) -> None:
    """P6: concentração regional nacional, independente dos filtros."""
    st.divider()
    st.subheader("Onde se concentram os melhores candidatos do Brasil?")
    st.caption("P6 · Top 50 nacional oficial, independente dos filtros territoriais e do Top N.")
    if ranking.empty:
        st.info("Não há municípios no ranking nacional.")
        return
    dados = calcular_concentracao_regional(ranking)
    total = int(dados["municipios"].sum())
    maior = int(dados["municipios"].max())
    lideres = dados.loc[dados["municipios"].eq(maior), "regiao"].tolist()
    st.markdown(
        f"**{', '.join(lideres)}** {'lidera' if len(lideres) == 1 else 'empatam na liderança'}: "
        f"{maior} de {total} municípios por região líder "
        f"({formatar_numero(maior / total * 100, 1)}%)."
    )
    fig = px.bar(
        dados,
        x="municipios",
        y="regiao",
        orientation="h",
        labels={
            "municipios": "Municípios",
            "regiao": "Região",
            "participacao_pct": "Participação (%)",
        },
        text="municipios",
        hover_data={"participacao_pct": ":.1f"},
    )
    fig.update_traces(
        marker_color=[COR_DESTAQUE if n == maior else COR_COMPARACAO for n in dados["municipios"]],
        textposition="outside",
        cliponaxis=False,
    )
    fig.update_layout(
        height=300,
        showlegend=False,
        separators=",.",
        margin=dict(l=10, r=25, t=10, b=15),
        yaxis_title=None,
    )
    fig.update_xaxes(range=[0, max(1, maior * 1.2)], dtick=1 if maior < 5 else None, showgrid=False)
    fig.update_yaxes(
        categoryorder="array", categoryarray=dados["regiao"].tolist(), autorange="reversed"
    )
    st.plotly_chart(fig, key="ranking_p6")
    st.dataframe(
        dados.rename(
            columns={
                "regiao": "Região",
                "municipios": "Municípios",
                "participacao_pct": "Participação (%)",
            }
        ),
        hide_index=True,
        column_config={"Participação (%)": st.column_config.NumberColumn(format="%.1f")},
    )
    st.caption(
        "Participação = municípios da região no Top 50 ÷ total de municípios no Top 50 nacional."
    )


def exibir_ranking(
    df_ranking_filtrado: pd.DataFrame, ranking_nacional: pd.DataFrame, top_n: int
) -> None:
    """Ranking oficial filtrado e análise nacional de concentração."""
    st.subheader("Ranking de expansão municipal")

    if df_ranking_filtrado.empty:
        st.warning("Nenhum município elegível encontrado para os filtros selecionados.")
    else:
        df_top = df_ranking_filtrado.head(top_n).copy()
        df_top["municipio_uf"] = df_top["nome_municipio"] + " - " + df_top["sigla_uf"]

        # Narrativa executiva: até cinco candidatos do recorte.
        nomes_top_5 = df_top["municipio_uf"].head(5).tolist()
        frase_top_5 = ", ".join(nomes_top_5)
        st.markdown(f"**Prioridades para análise de expansão:** {frase_top_5}.")
        st.caption(
            "Seleção baseada no score oficial e nos filtros aplicados. "
            "O ranking é uma triagem inicial, não uma decisão final de investimento."
        )

        # Gráfico: todas as configurações são aplicadas antes da renderização.
        # Ouro para o 1º do recorte, verde vivo para os demais do top 5.
        cores = [
            COR_OURO if i == 0 else COR_DESTAQUE if i < 5 else COR_COMPARACAO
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
        st.plotly_chart(fig_ranking, key="ranking_top_n")
        st.caption(
            f"Exibindo {len(df_top)} de {len(df_ranking_filtrado)} municípios elegíveis. "
            "Em dourado e verde vivo: até cinco melhores candidatos do recorte, "
            "com o 1º em dourado."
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
    exibir_concentracao_regional(ranking_nacional)
