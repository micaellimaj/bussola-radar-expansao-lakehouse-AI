"""Matriz de densidade e PIB per capita (P3)."""

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.app.constantes import COR_DESTAQUE, COR_TEXTO_SECUNDARIO
from src.app.utils import formatar_numero


def calcular_corte_nacional(ranking: pd.DataFrame, coluna_valor: str, coluna_nota: str) -> float:
    """Localiza a fronteira da nota 50 nos valores originais da Gold."""
    baixos = ranking.loc[ranking[coluna_nota] <= 50, coluna_valor]
    altos = ranking.loc[ranking[coluna_nota] > 50, coluna_valor]
    if baixos.empty:
        return float(altos.min())
    if altos.empty:
        return float(baixos.max())
    # Ponto médio do intervalo entre as duas classes (não é uma nova nota).
    return (float(baixos.max()) + float(altos.min())) / 2


def classificar_quadrantes(ranking: pd.DataFrame) -> pd.DataFrame:
    """Classifica com as notas oficiais; não recalcula percentis após filtros."""
    matriz = ranking.copy()
    alta_densidade = matriz["nota_densidade"] > 50
    alto_pib = matriz["nota_poder_compra"] > 50
    matriz["quadrante"] = "Q3 — Ambos os critérios até 50"
    matriz.loc[~alta_densidade & alto_pib, "quadrante"] = "Q2 — Alto PIB per capita"
    matriz.loc[alta_densidade & ~alto_pib, "quadrante"] = "Q4 — Alta densidade"
    matriz.loc[alta_densidade & alto_pib, "quadrante"] = "Q1 — Denso e rico"
    matriz["municipio_uf"] = matriz["nome_municipio"] + " - " + matriz["sigla_uf"]
    return matriz.sort_values("posicao_brasil")


def criar_grafico_matriz(
    matriz: pd.DataFrame, corte_densidade: float, corte_pib: float
) -> go.Figure:
    """Dispersão em unidades reais, com corte nacional e Top 5 do recorte."""
    x = "densidade_hab_km2"
    y = "pib_per_capita_reais"
    # Inclui os cortes no eixo mesmo quando um filtro deixa só um quadrante.
    x_min = min(0.0, float(matriz[x].min()), corte_densidade)
    y_min = min(0.0, float(matriz[y].min()), corte_pib)
    x_max = max(float(matriz[x].max()), corte_densidade, x_min + 1)
    y_max = max(float(matriz[y].max()), corte_pib, y_min + 1)
    x_max += (x_max - x_min) * 0.18
    y_max += (y_max - y_min) * 0.15

    fig = go.Figure()
    fig.add_shape(
        type="rect",
        xref="x",
        yref="y",
        x0=corte_densidade,
        x1=x_max,
        y0=corte_pib,
        y1=y_max,
        fillcolor="rgba(0, 200, 83, 0.10)",
        line_width=0,
        layer="below",
    )
    fig.add_vline(x=corte_densidade, line_dash="dash", line_color=COR_TEXTO_SECUNDARIO)
    fig.add_hline(y=corte_pib, line_dash="dash", line_color=COR_TEXTO_SECUNDARIO)
    fig.add_annotation(
        x=x_max,
        y=y_max,
        xanchor="right",
        yanchor="top",
        text="Q1 · Denso e rico",
        showarrow=False,
        font=dict(color=COR_DESTAQUE, size=13),
        xshift=-8,
        yshift=-8,
    )

    campos_hover = [
        "municipio_uf",
        "posicao_brasil",
        "populacao",
        "nota_final",
        "nota_densidade",
        "nota_poder_compra",
        "quadrante",
    ]
    hover = (
        "<b>%{customdata[0]}</b><br>Ranking Brasil: %{customdata[1]}"
        "<br>População: %{customdata[2]:,.0f}"
        "<br>Densidade: %{x:,.2f} hab/km²"
        "<br>PIB per capita: R$ %{y:,.2f}"
        "<br>Score final: %{customdata[3]:.1f}"
        "<br>Nota de densidade: %{customdata[4]:.1f}"
        "<br>Nota de poder de compra: %{customdata[5]:.1f}"
        "<br>%{customdata[6]}<extra></extra>"
    )
    # Traces separados garantem que os pontos prioritários fiquem por cima.
    for grupo, destaque in [(matriz.iloc[5:], False), (matriz.head(5), True)]:
        if grupo.empty:
            continue
        fig.add_trace(
            go.Scatter(
                x=grupo[x],
                y=grupo[y],
                mode="markers+text" if destaque else "markers",
                name="Top 5 do recorte" if destaque else "Demais elegíveis",
                text=grupo["municipio_uf"] if destaque else None,
                textposition=[
                    "top center",
                    "bottom center",
                    "middle right",
                    "middle left",
                    "top center",
                ][: len(grupo)]
                if destaque
                else None,
                textfont=dict(size=11, color=COR_DESTAQUE),
                marker=dict(
                    color=COR_DESTAQUE if destaque else COR_TEXTO_SECUNDARIO,
                    size=12 if destaque else 7,
                    opacity=1 if destaque else 0.55,
                    line=dict(width=1, color="#FFFFFF") if destaque else dict(width=0),
                ),
                customdata=grupo[campos_hover].to_numpy(),
                hovertemplate=hover,
            )
        )
    fig.update_layout(
        height=580,
        separators=",.",
        margin=dict(l=10, r=20, t=25, b=20),
        legend=dict(orientation="h", yanchor="bottom", y=1.02),
        xaxis_title="Densidade demográfica (hab/km²)",
        yaxis_title="PIB per capita (R$)",
        hovermode="closest",
    )
    fig.update_xaxes(range=[x_min, x_max], showgrid=False, tickformat=",.0f")
    fig.update_yaxes(range=[y_min, y_max], showgrid=False, tickformat=",.0f")
    return fig


def exibir_matriz(ranking_nacional: pd.DataFrame, ranking_filtrado: pd.DataFrame) -> None:
    """Exibe a análise P3 do projeto, respeitando o recorte geográfico."""
    st.subheader("Onde densidade e potencial econômico se encontram?")
    st.caption(
        "Municípios elegíveis. O PIB per capita é uma proxy econômica, "
        "não uma medida direta da renda das famílias."
    )
    if ranking_filtrado.empty:
        st.info("Nenhum município elegível encontrado para os filtros selecionados.")
        return

    corte_densidade = calcular_corte_nacional(
        ranking_nacional, "densidade_hab_km2", "nota_densidade"
    )
    corte_pib = calcular_corte_nacional(
        ranking_nacional, "pib_per_capita_reais", "nota_poder_compra"
    )
    matriz = classificar_quadrantes(ranking_filtrado)
    q1 = matriz.loc[matriz["quadrante"] == "Q1 — Denso e rico"]
    percentual_q1 = len(q1) / len(matriz) * 100
    top5_q1 = int(matriz.head(5)["quadrante"].eq("Q1 — Denso e rico").sum())

    c1, c2, c3 = st.columns(3)
    c1.metric("Municípios no Q1", formatar_numero(len(q1)))
    c2.metric("Participação do Q1 no recorte", f"{formatar_numero(percentual_q1, 2)}%")
    c3.metric("Top 5 do recorte no Q1", f"{top5_q1} de {min(5, len(matriz))}")
    st.markdown(
        f"**{formatar_numero(len(q1))} de {formatar_numero(len(matriz))} "
        "municípios elegíveis** apresentam as duas notas acima de 50."
    )
    fig = criar_grafico_matriz(matriz, corte_densidade, corte_pib)
    st.plotly_chart(fig, key="grafico_matriz_atratividade")
    st.caption(
        "Área sombreada: Q1. Linhas tracejadas representam a transição nacional "
        "da nota 50 nos valores originais; a classificação oficial usa as notas "
        "da Gold. Pontos verdes: até cinco melhores no score geral do recorte, "
        "independentemente do quadrante."
    )
    st.caption(
        f"Cortes gráficos nacionais: {formatar_numero(corte_densidade, 2)} hab/km² "
        f"e R$ {formatar_numero(corte_pib, 2)} por habitante."
    )

    with st.expander("Como interpretar os quadrantes?"):
        st.markdown(
            "**Q1:** ambas as notas acima de 50.  \n"
            "**Q2:** apenas poder de compra acima de 50.  \n"
            "**Q3:** ambas as notas iguais ou inferiores a 50.  \n"
            "**Q4:** apenas densidade acima de 50."
        )
        st.write(
            "As notas são percentis nacionais entre os elegíveis. "
            "Os filtros não alteram os cortes nem a classificação."
        )
        contagem = (
            matriz["quadrante"]
            .value_counts()
            .reindex(
                [
                    "Q1 — Denso e rico",
                    "Q2 — Alto PIB per capita",
                    "Q3 — Ambos os critérios até 50",
                    "Q4 — Alta densidade",
                ],
                fill_value=0,
            )
        )
        st.dataframe(
            contagem.rename("Municípios").rename_axis("Quadrante").reset_index(),
            hide_index=True,
        )

    st.divider()
    st.subheader("Municípios que combinam alta densidade e alto PIB per capita")
    if q1.empty:
        st.info("Nenhum município atende simultaneamente aos dois critérios neste recorte.")
        return
    colunas = {
        "posicao_brasil": "Ranking Brasil",
        "nome_municipio": "Município",
        "sigla_uf": "UF",
        "populacao": "População",
        "densidade_hab_km2": "Densidade (hab/km²)",
        "pib_per_capita_reais": "PIB per capita (R$)",
        "nota_densidade": "Nota de densidade",
        "nota_poder_compra": "Nota de poder de compra",
        "nota_final": "Score final",
    }
    tabela = q1.loc[:, list(colunas)].rename(columns=colunas)
    st.dataframe(
        tabela,
        hide_index=True,
        column_config={
            "Score final": st.column_config.ProgressColumn(
                "Score final", min_value=0, max_value=100, format="%.1f"
            ),
            "PIB per capita (R$)": st.column_config.NumberColumn(format="%.2f"),
            "Densidade (hab/km²)": st.column_config.NumberColumn(format="%.2f"),
        },
    )
    st.download_button(
        "Baixar municípios do Q1 em CSV",
        data=tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name="municipios_q1.csv",
        mime="text/csv",
        key="download_q1",
    )
