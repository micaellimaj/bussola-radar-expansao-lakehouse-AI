"""Dashboard Radar de Expansão — consumo da camada Gold do Neon."""

import sys
from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# Garante a importação de src quando o Streamlit executa este arquivo diretamente.
RAIZ = Path(__file__).resolve().parents[2]
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from src.app.dados import (  # noqa: E402
    carregar_indicadores, carregar_macro, carregar_ranking, consultar_dados,
)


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
    st.session_state.pop("perfil_municipio", None)



def calcular_corte_nacional(
    ranking: pd.DataFrame, coluna_valor: str, coluna_nota: str
) -> float:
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
        type="rect", xref="x", yref="y",
        x0=corte_densidade, x1=x_max, y0=corte_pib, y1=y_max,
        fillcolor="rgba(15, 118, 110, 0.10)", line_width=0, layer="below",
    )
    fig.add_vline(x=corte_densidade, line_dash="dash", line_color="#94A3B8")
    fig.add_hline(y=corte_pib, line_dash="dash", line_color="#94A3B8")
    fig.add_annotation(
        x=x_max, y=y_max, xanchor="right", yanchor="top",
        text="Q1 · Denso e rico", showarrow=False,
        font=dict(color=COR_DESTAQUE, size=13), xshift=-8, yshift=-8,
    )

    campos_hover = [
        "municipio_uf", "posicao_brasil", "populacao", "nota_final",
        "nota_densidade", "nota_poder_compra", "quadrante",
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
        fig.add_trace(go.Scatter(
            x=grupo[x], y=grupo[y],
            mode="markers+text" if destaque else "markers",
            name="Top 5 do recorte" if destaque else "Demais elegíveis",
            text=grupo["municipio_uf"] if destaque else None,
            textposition=["top center", "bottom center", "middle right",
                          "middle left", "top center"][:len(grupo)] if destaque else None,
            textfont=dict(size=11, color=COR_DESTAQUE),
            marker=dict(
                color=COR_DESTAQUE if destaque else "#94A3B8",
                size=12 if destaque else 7,
                opacity=1 if destaque else 0.55,
                line=dict(width=1, color="#FFFFFF") if destaque else dict(width=0),
            ),
            customdata=grupo[campos_hover].to_numpy(),
            hovertemplate=hover,
        ))
    fig.update_layout(
        height=580, separators=",.",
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
        contagem = matriz["quadrante"].value_counts().reindex([
            "Q1 — Denso e rico", "Q2 — Alto PIB per capita",
            "Q3 — Ambos os critérios até 50", "Q4 — Alta densidade",
        ], fill_value=0)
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
        "posicao_brasil": "Ranking Brasil", "nome_municipio": "Município",
        "sigla_uf": "UF", "populacao": "População",
        "densidade_hab_km2": "Densidade (hab/km²)",
        "pib_per_capita_reais": "PIB per capita (R$)",
        "nota_densidade": "Nota de densidade", "nota_poder_compra": "Nota de poder de compra",
        "nota_final": "Score final",
    }
    tabela = q1.loc[:, list(colunas)].rename(columns=colunas)
    st.dataframe(
        tabela, hide_index=True,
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
        file_name="municipios_q1.csv", mime="text/csv", key="download_q1",
    )



# 3. PERFIL MUNICIPAL — funções de apresentação e análise.
NOTAS_PERFIL = {
    "nota_poder_compra": "Poder de compra",
    "nota_mercado": "Mercado",
    "nota_densidade": "Densidade",
    "nota_crescimento": "Crescimento",
    "nota_dinamismo": "Dinamismo",
}


def formatar_indicador(valor, casas=0, prefixo="", sufixo="") -> str:
    """Trata valores ausentes sem convertê-los em zero."""
    if pd.isna(valor):
        return "—"
    return f"{prefixo}{formatar_numero(float(valor), casas)}{sufixo}"


def diferenca_pib_per_capita(municipal, estadual) -> float | None:
    """Diferença percentual em relação à referência estadual da Gold."""
    if pd.isna(municipal) or pd.isna(estadual) or float(estadual) <= 0:
        return None
    return (float(municipal) / float(estadual) - 1) * 100


def criar_benchmark_pib(municipal, estadual) -> go.Figure:
    fig = go.Figure(go.Bar(
        x=[float(municipal), float(estadual)],
        y=["Município", "Média da UF"],
        orientation="h",
        marker_color=[COR_DESTAQUE, COR_COMPARACAO],
        text=[formatar_indicador(v, 2, "R$ ") for v in (municipal, estadual)],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: R$ %{x:,.2f}<extra></extra>",
    ))
    fig.update_layout(height=240, separators=",.", showlegend=False,
                      margin=dict(l=10, r=20, t=15, b=20), xaxis_title="R$ por habitante")
    minimo = min(0, float(municipal), float(estadual))
    maximo = max(0, float(municipal), float(estadual))
    folga = max(maximo - minimo, 1) * 0.30
    fig.update_xaxes(range=[minimo - folga if minimo < 0 else 0, maximo + folga],
                     showgrid=False, tickformat=",.0f")
    fig.update_yaxes(autorange="reversed")
    return fig


def criar_grafico_notas(linha: pd.Series) -> go.Figure:
    notas = [float(linha[c]) for c in NOTAS_PERFIL]
    fig = go.Figure(go.Bar(
        x=notas, y=list(NOTAS_PERFIL.values()), orientation="h",
        marker_color=COR_DESTAQUE, text=[formatar_numero(n, 1) for n in notas],
        textposition="outside", cliponaxis=False,
        hovertemplate="%{y}: %{x:.1f}<extra></extra>",
    ))
    fig.update_layout(height=300, separators=",.", showlegend=False,
                      margin=dict(l=10, r=20, t=15, b=20), xaxis_title="Nota (0–100)")
    fig.update_xaxes(range=[0, 110], tickvals=[0, 25, 50, 75, 100], showgrid=False)
    fig.update_yaxes(autorange="reversed")
    return fig


def criar_grafico_populacao(historico: pd.DataFrame) -> go.Figure:
    historico = historico.sort_values("ano")
    # Eixo categórico inclui anos ausentes, sem inventar valores intermediários.
    anos = list(range(int(historico["ano"].min()), int(historico["ano"].max()) + 1))
    serie = historico.set_index("ano")["populacao"].reindex(anos)
    fig = go.Figure(go.Scatter(
        x=anos, y=serie, mode="lines+markers", connectgaps=False,
        line=dict(color=COR_DESTAQUE, width=3), marker=dict(size=8),
        hovertemplate="%{x}: %{y:,.0f} habitantes<extra></extra>",
    ))
    fig.update_layout(height=290, separators=",.", margin=dict(l=10, r=15, t=15, b=20),
                      xaxis_title="Ano", yaxis_title="Habitantes")
    fig.update_xaxes(tickmode="array", tickvals=anos, showgrid=False)
    fig.update_yaxes(tickformat=",.0f", rangemode="tozero")
    return fig


def exibir_comparativos_municipais(indicadores: pd.DataFrame) -> None:
    """P4 e P5: universo populacional do projeto, sem exigir score completo."""
    st.divider()
    st.subheader("Quais municípios se destacam no recorte?")
    base = indicadores.loc[indicadores["populacao"].ge(100_000)].copy()
    st.caption("Municípios com pelo menos 100 mil habitantes, conforme o limite do projeto. "
               "Os comparativos não exigem elegibilidade completa para o ranking.")
    if base.empty:
        st.info("Nenhum município com pelo menos 100 mil habitantes neste recorte.")
        return
    p4 = base.loc[base["pib_per_capita_acima_media_uf"].eq(True)].copy()  # noqa: E712
    p4["diferenca_pct"] = [diferenca_pib_per_capita(m, u) for m, u in zip(
        p4["pib_per_capita_reais"], p4["pib_per_capita_media_uf_reais"], strict=True)]
    p4 = p4.sort_values(["diferenca_pct", "id_municipio"], ascending=[False, True],
                        na_position="last")
    p5 = base.dropna(subset=["crescimento_pop_aa_pct"]).sort_values(
        ["crescimento_pop_aa_pct", "id_municipio"], ascending=[False, True])
    c1, c2 = st.columns(2)
    c1.metric("Acima da média estadual (P4)", formatar_numero(len(p4)))
    c2.metric("Com crescimento populacional calculado (P5)", formatar_numero(len(p5)))
    t4, t5 = st.tabs(["PIB per capita acima da UF", "Crescimento populacional desde 2024"])
    with t4:
        if p4.empty:
            st.info("Nenhum município com PIB per capita acima da referência estadual.")
        else:
            colunas = {"nome_municipio": "Município", "sigla_uf": "UF",
                       "pib_per_capita_reais": "PIB per capita (R$)",
                       "pib_per_capita_media_uf_reais": "Referência UF (R$)",
                       "diferenca_pct": "Diferença (%)"}
            tabela = p4[list(colunas)].rename(columns=colunas)
            st.dataframe(tabela, hide_index=True, column_config={
                "PIB per capita (R$)": st.column_config.NumberColumn(format="%.2f"),
                "Referência UF (R$)": st.column_config.NumberColumn(format="%.2f"),
                "Diferença (%)": st.column_config.NumberColumn(format="%.2f%%"),
            })
            st.download_button("Baixar comparativo P4", tabela.to_csv(index=False, sep=";",
                decimal=",").encode("utf-8-sig"), "comparativo_pib_per_capita.csv",
                "text/csv", key="download_p4")
    with t5:
        if p5.empty:
            st.info("Nenhum município com crescimento populacional calculado.")
        else:
            colunas = {"nome_municipio": "Município", "sigla_uf": "UF",
                       "ano_populacao": "Ano da população", "populacao": "População",
                       "crescimento_pop_aa_pct": "Crescimento anual (%)"}
            tabela = p5[list(colunas)].rename(columns=colunas)
            st.caption("Ordenação pela taxa anualizada desde 2024, não pela variação acumulada.")
            st.dataframe(tabela, hide_index=True, column_config={
                "Crescimento anual (%)": st.column_config.NumberColumn(format="%.2f%%"),
            })
            st.download_button("Baixar comparativo P5", tabela.to_csv(index=False, sep=";",
                decimal=",").encode("utf-8-sig"), "comparativo_crescimento.csv",
                "text/csv", key="download_p5")


def exibir_perfil_municipal(indicadores: pd.DataFrame, ranking: pd.DataFrame) -> None:
    """Perfil municipal, benchmarking estadual e perguntas P4/P5."""
    st.subheader("Conheça o mercado de cada município")
    if indicadores.empty:
        st.info("Nenhum município encontrado para os filtros selecionados.")
        return
    base = indicadores.sort_values(["nome_municipio", "sigla_uf", "id_municipio"]).set_index(
        "id_municipio", drop=False)
    rotulos = (base["nome_municipio"] + " — " + base["sigla_uf"]).to_dict()
    # Preferir o líder do ranking quando não houver seleção anterior válida.
    ids = list(base.index)
    candidatos = ranking.loc[ranking["id_municipio"].isin(ids)].sort_values("posicao_brasil")
    padrao = candidatos.iloc[0]["id_municipio"] if not candidatos.empty else ids[0]
    if st.session_state.get("perfil_municipio") not in ids:
        st.session_state["perfil_municipio"] = padrao
    id_municipio = st.selectbox("Selecione o município", ids, format_func=rotulos.__getitem__,
                                key="perfil_municipio")
    linha = base.loc[id_municipio]
    linha_rank = ranking.loc[ranking["id_municipio"].eq(id_municipio)]
    st.markdown(f"### {linha['nome_municipio']} — {linha['nome_uf']}")
    porte = ROTULOS_PORTE.get(linha["porte"], "Porte não informado")
    st.caption(f"Região {linha['nome_regiao']} | {porte}")

    c1, c2, c3 = st.columns(3)
    c1.metric("População", formatar_indicador(linha["populacao"]))
    # A origem registra PIB em milhares de reais, não reais.
    c2.metric("PIB total (R$)", formatar_indicador(
        float(linha["pib_mil_reais"]) * 1000 if pd.notna(linha["pib_mil_reais"]) else None, 0, "R$ "))
    c3.metric("PIB per capita", formatar_indicador(linha["pib_per_capita_reais"], 2, "R$ "))
    st.caption(f"População: {formatar_indicador(linha['ano_populacao'])} | "
               f"PIB: {formatar_indicador(linha['ano_pib'])} | "
               f"Ano da população usada no PIB per capita: "
               f"{formatar_indicador(linha['ano_populacao_per_capita'])}.")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Densidade (hab/km²)", formatar_indicador(linha["densidade_hab_km2"], 2))
    c2.metric("Área (km²)", formatar_indicador(linha["area_km2"], 2))
    c3.metric("Cresc. população a.a.", formatar_indicador(linha["crescimento_pop_aa_pct"], 2, sufixo="%"))
    c4.metric("Cresc. real do PIB a.a.", formatar_indicador(linha["crescimento_pib_real_aa_pct"], 2, sufixo="%"))
    st.caption("Taxas anualizadas: população desde 2024; PIB real desde 2019.")

    st.divider()
    st.subheader("Posicionamento no ranking oficial")
    if linha_rank.empty:
        st.info("O município não possui posição no ranking oficial da Gold. "
                "A elegibilidade exige população mínima e os cinco critérios disponíveis.")
    else:
        r = linha_rank.iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Ranking Brasil", formatar_indicador(r["posicao_brasil"], sufixo="º"))
        c2.metric("Ranking UF", formatar_indicador(r["posicao_uf"], sufixo="º"))
        c3.metric("Ranking Região", formatar_indicador(r["posicao_regiao"], sufixo="º"))
        c4.metric("Score final", formatar_indicador(r["nota_final"], 1, sufixo=" / 100"))
        st.plotly_chart(criar_grafico_notas(r), key="perfil_notas")
        st.caption("Notas por percentil nacional; o score final é ponderado. As notas não são pesos.")

    st.divider()
    benchmark, evolucao = st.columns(2)
    with benchmark:
        st.subheader("PIB per capita frente à UF")
        municipal = linha["pib_per_capita_reais"]
        estadual = linha["pib_per_capita_media_uf_reais"]
        diferenca = diferenca_pib_per_capita(municipal, estadual)
        if pd.isna(municipal) or pd.isna(estadual):
            st.info("Referência econômica indisponível para este município.")
        else:
            if diferenca is not None:
                st.metric("Diferença em relação à UF", formatar_indicador(diferenca, 2, sufixo="%"))
            else:
                st.caption("Diferença percentual não calculável para referência estadual não positiva.")
            st.plotly_chart(criar_benchmark_pib(municipal, estadual), key="perfil_benchmark")
            flag = linha["pib_per_capita_acima_media_uf"]
            if not pd.isna(flag):
                st.write("O município está acima da média da UF." if bool(flag)
                         else "O município não supera a média da UF.")
        st.caption("Referência estadual da Gold: soma do PIB dividida pela soma da população "
                   "correspondente. Não é renda domiciliar nem média simples das cidades.")
    with evolucao:
        st.subheader("Evolução da população")
        try:
            historico = consultar_dados(
                "SELECT id_municipio, ano, populacao FROM gold.historico_populacao ORDER BY ano"
            )
        except Exception:
            st.info("Histórico indisponível. Verifique se a view gold.historico_populacao "
                    "foi criada e se app_leitura possui acesso. Os demais indicadores continuam disponíveis.")
        else:
            serie = historico.loc[historico["id_municipio"].eq(id_municipio)].dropna(
                subset=["ano", "populacao"])
            if serie.empty:
                st.info("Nenhuma estimativa histórica disponível para este município.")
            else:
                st.plotly_chart(criar_grafico_populacao(serie), key="perfil_historico")
                st.caption("Estimativas disponíveis desde 2024. Anos ausentes não são interpolados.")
    exibir_comparativos_municipais(indicadores)


# 4. CENÁRIO MACROECONÔMICO — consumo dos resultados oficiais da Gold.
SINAIS_MACRO = {
    "favoravel": ("Favorável", "Os três critérios do modelo foram atendidos. "
                  "O cenário permite aprofundar os estudos de expansão."),
    "neutro": ("Neutro", "Dois critérios foram atendidos. "
               "Avalie o risco do critério não atendido."),
    "cautela": ("Cautela", "No máximo um critério foi atendido. "
                "Reavalie os riscos e as premissas do plano de expansão."),
}

COLUNAS_MACRO = {
    "mes": "Mês de referência",
    "selic_meta_fim_mes_pct": "Selic (% a.a.)",
    "var_selic_12m_pp": "Variação Selic 12m (p.p.)",
    "ipca_mensal_pct": "IPCA mensal (%)",
    "ipca_12m_pct": "IPCA 12m (%)",
    "cambio_medio_mes": "Dólar médio (R$/US$)",
    "cambio_fim_mes": "Dólar fim do mês (R$/US$)",
    "var_cambio_12m_pct": "Variação dólar 12m (%)",
    "teste_juros_ok": "Teste de juros",
    "teste_inflacao_ok": "Teste de inflação",
    "teste_cambio_ok": "Teste de câmbio",
    "sinal_momento": "Sinal econômico",
    "eh_mes_completo": "Mês completo",
}


def preparar_macro(dados: pd.DataFrame) -> pd.DataFrame:
    """Normaliza tipos para visualização, preservando os resultados oficiais."""
    macro = dados.copy()
    macro["mes"] = pd.to_datetime(macro["mes"], errors="coerce").dt.to_period("M").dt.to_timestamp()
    numericas = [
        "selic_meta_fim_mes_pct", "var_selic_12m_pp", "ipca_mensal_pct",
        "ipca_12m_pct", "cambio_medio_mes", "cambio_fim_mes", "var_cambio_12m_pct",
    ]
    for coluna in numericas:
        macro[coluna] = pd.to_numeric(macro[coluna], errors="coerce")
    return macro.dropna(subset=["mes"]).sort_values("mes").reset_index(drop=True)


def obter_referencia_macro(macro: pd.DataFrame) -> pd.Series | None:
    """Último mês com sinal válido, conforme spec; não inventa sinal ausente."""
    validos = macro.loc[macro["sinal_momento"].isin(SINAIS_MACRO)]
    return None if validos.empty else validos.sort_values("mes").iloc[-1]


def variacao_ipca_mes_anterior(macro: pd.DataFrame, referencia: pd.Series) -> float | None:
    """Diferença do IPCA 12m contra o mês imediatamente anterior, em p.p."""
    anterior = referencia["mes"] - pd.DateOffset(months=1)
    valores = macro.loc[macro["mes"].eq(anterior), "ipca_12m_pct"]
    atual = referencia["ipca_12m_pct"]
    if valores.empty or pd.isna(valores.iloc[0]) or pd.isna(atual):
        return None
    return float(atual) - float(valores.iloc[0])


def formatar_variacao(valor, unidade: str) -> str:
    if pd.isna(valor):
        return "Sem comparação disponível"
    sinal = "+" if float(valor) > 0 else ""
    return f"{sinal}{formatar_numero(float(valor), 2)} {unidade}"


def resultado_teste_macro(valor) -> str:
    if pd.isna(valor):
        return "Sem dados"
    return "Aprovado" if bool(valor) else "Não aprovado"


def criar_grafico_macro(
    serie: pd.DataFrame,
    coluna: str,
    unidade: str,
    referencia: pd.Timestamp | None = None,
    limite: float | None = None,
) -> go.Figure:
    """Um indicador por gráfico; meses incompletos com marcador distinto."""
    # Reindexa meses ausentes sem interpolar, para não unir lacunas da série.
    eixo = pd.date_range(serie["mes"].min(), serie["mes"].max(), freq="MS")
    dados = serie.set_index("mes").reindex(eixo).rename_axis("mes").reset_index()
    fig = go.Figure(go.Scatter(
        x=dados["mes"], y=dados[coluna], mode="lines+markers",
        line=dict(color=COR_DESTAQUE, width=2.5), marker=dict(size=4),
        connectgaps=False, name="Série mensal",
        hovertemplate=f"%{{x|%m/%Y}}<br>%{{y:,.2f}} {unidade}<extra></extra>",
    ))
    parciais = dados.loc[dados["eh_mes_completo"].eq(False) & dados[coluna].notna()]
    if not parciais.empty:
        fig.add_trace(go.Scatter(
            x=parciais["mes"], y=parciais[coluna], mode="markers",
            name="Mês incompleto", marker=dict(symbol="diamond-open", size=11,
                color=COR_DESTAQUE, line=dict(width=2)),
            hovertemplate=f"%{{x|%m/%Y}} (parcial)<br>%{{y:,.2f}} {unidade}<extra></extra>",
        ))
    if referencia is not None:
        ponto = dados.loc[dados["mes"].eq(referencia) & dados[coluna].notna()]
        if not ponto.empty:
            fig.add_trace(go.Scatter(
                x=ponto["mes"], y=ponto[coluna], mode="markers",
                name="Referência do sinal", marker=dict(size=10, color=COR_DESTAQUE,
                    line=dict(width=1.5, color="white")),
                hovertemplate=f"Referência do sinal: %{{x|%m/%Y}}<br>%{{y:,.2f}} {unidade}<extra></extra>",
            ))
    if limite is not None:
        fig.add_hline(y=limite, line_dash="dash", line_color="#94A3B8",
                      annotation_text=f"Limite: {formatar_numero(limite, 1)}%",
                      annotation_position="top left")
    fig.update_layout(height=320, showlegend=False, separators=",.",
                      margin=dict(l=8, r=12, t=30, b=12), yaxis_title=unidade)
    fig.update_xaxes(tickformat="%m/%Y", nticks=5, showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor="rgba(148,163,184,0.18)")
    return fig


def exibir_cenario_macro(dados: pd.DataFrame) -> None:
    """Apresenta P7–P10 usando a Gold, sem recalcular o sinal econômico."""
    st.subheader("O cenário econômico favorece a expansão?")
    st.caption("Brasil • Indicadores nacionais, independentes dos filtros territoriais.")
    if dados.empty:
        st.info("Nenhum indicador macroeconômico disponível.")
        return
    macro = preparar_macro(dados)
    if macro.empty:
        st.info("Nenhuma referência mensal válida disponível.")
        return

    referencia = obter_referencia_macro(macro)
    # Lê os limites do mesmo arquivo de configuração utilizado pelo pipeline.
    from src.config import carregar_ranking as carregar_config_ranking
    limites = carregar_config_ranking()["momento"]
    teto_ipca = float(limites["ipca_12m_teto_pct"])
    teto_cambio = float(limites["cambio_var_12m_max_pct"])

    if referencia is None:
        st.info("Ainda não há mês com sinal econômico calculado na Gold. "
                "As séries disponíveis continuam acessíveis abaixo.")
    else:
        sinal = referencia["sinal_momento"]
        titulo, mensagem = SINAIS_MACRO[sinal]
        mes_ref = referencia["mes"].strftime("%m/%Y")
        st.markdown(f"### Sinal do momento: {titulo}")
        st.write(mensagem)
        st.caption(f"Referência do sinal: {mes_ref} — último mês com classificação disponível.")
        if pd.notna(referencia["eh_mes_completo"]) and not bool(referencia["eh_mes_completo"]):
            st.warning("A referência corresponde a um mês incompleto; os resultados podem mudar.")
        if macro["mes"].max() > referencia["mes"]:
            st.caption("Há meses posteriores na série, mas ainda sem sinal econômico calculado.")

        testes = [referencia[c] for c in ("teste_juros_ok", "teste_inflacao_ok", "teste_cambio_ok")]
        if all(pd.notna(v) for v in testes):
            st.metric("Critérios atendidos", f"{sum(bool(v) for v in testes)} de 3")
        else:
            st.caption("Há resultados individuais de testes ausentes na referência.")

        col1, col2, col3 = st.columns(3)
        col1.metric("Selic no fim do mês", formatar_indicador(
            referencia["selic_meta_fim_mes_pct"], 2, sufixo="% a.a."))
        col1.caption("12 meses: " + formatar_variacao(referencia["var_selic_12m_pp"], "p.p."))
        col2.metric("IPCA acumulado em 12 meses", formatar_indicador(
            referencia["ipca_12m_pct"], 2, sufixo="%"))
        delta_ipca = variacao_ipca_mes_anterior(macro, referencia)
        col2.caption("Frente ao mês anterior: " + formatar_variacao(delta_ipca, "p.p."))
        col3.metric("Dólar médio mensal", formatar_indicador(
            referencia["cambio_medio_mes"], 2, prefixo="R$ "))
        col3.caption("12 meses: " + formatar_variacao(referencia["var_cambio_12m_pct"], "%"))

        st.subheader("O que sustenta o sinal econômico?")
        colunas = st.columns(3)
        regras = [
            ("Juros", "teste_juros_ok", "Selic estável ou menor em 12 meses.",
             "Impacto potencial no custo de financiamento de obras e equipamentos."),
            ("Inflação", "teste_inflacao_ok", f"IPCA em 12 meses até {formatar_numero(teto_ipca, 1)}%.",
             "Impacto potencial no poder de compra e nas mensalidades."),
            ("Câmbio", "teste_cambio_ok", f"Alta do dólar em 12 meses de até {formatar_numero(teto_cambio, 1)}%.",
             "Impacto potencial no preço dos equipamentos importados."),
        ]
        for coluna, (nome, campo, regra, impacto) in zip(colunas, regras):
            coluna.markdown(f"**{nome} — {resultado_teste_macro(referencia[campo])}**")
            coluna.write(regra)
            coluna.caption(impacto)

    st.divider()
    st.subheader("Evolução dos indicadores econômicos")
    janela = st.selectbox("Período das séries históricas", [12, 24, 36, 0],
                          index=2, format_func=lambda n: f"Últimos {n} meses" if n else "Todo o histórico",
                          key="macro_periodo")
    serie = macro if janela == 0 else macro.loc[
        macro["mes"].ge(macro["mes"].max() - pd.DateOffset(months=janela - 1))]
    ref_data = None if referencia is None else referencia["mes"]
    colunas = st.columns(3)
    graficos = [
        ("Meta Selic no fim do mês", "selic_meta_fim_mes_pct", "% a.a.", None),
        ("IPCA acumulado em 12 meses", "ipca_12m_pct", "%", teto_ipca),
        ("Dólar médio mensal", "cambio_medio_mes", "R$/US$", None),
    ]
    for coluna, (titulo, campo, unidade, limite) in zip(colunas, graficos):
        with coluna:
            st.markdown(f"**{titulo}**")
            if serie[campo].notna().any():
                st.plotly_chart(criar_grafico_macro(serie, campo, unidade, ref_data, limite),
                                key=f"macro_grafico_{campo}")
            else:
                st.info("Sem dados neste período.")
    st.caption("Losango: mês incompleto. Ponto destacado: referência do sinal, quando disponível no período. "
               "Dados ausentes não são interpolados. Cada gráfico possui sua própria unidade e escala.")

    st.divider()
    st.subheader("Histórico e dados de apoio")
    tabela = serie.loc[:, list(COLUNAS_MACRO)].sort_values("mes", ascending=False).copy()
    tabela["mes"] = tabela["mes"].dt.strftime("%m/%Y")
    for campo in ("teste_juros_ok", "teste_inflacao_ok", "teste_cambio_ok"):
        tabela[campo] = tabela[campo].map(resultado_teste_macro)
    tabela["sinal_momento"] = tabela["sinal_momento"].map(
        lambda v: SINAIS_MACRO[v][0] if pd.notna(v) and v in SINAIS_MACRO else "Sem sinal")
    tabela["eh_mes_completo"] = tabela["eh_mes_completo"].map(
        lambda v: "Sem dados" if pd.isna(v) else "Sim" if bool(v) else "Não")
    tabela = tabela.rename(columns=COLUNAS_MACRO)
    st.dataframe(tabela, hide_index=True)
    st.download_button("Baixar histórico macroeconômico em CSV",
                       tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name="contexto_macroeconomico.csv", mime="text/csv", key="macro_csv")
    if "atualizado_em" in macro.columns:
        atualizacao = pd.to_datetime(macro["atualizado_em"], errors="coerce", utc=True).max()
        if pd.notna(atualizacao):
            st.caption("Última atualização registrada na Gold: " +
                       atualizacao.tz_convert("America/Sao_Paulo").strftime("%d/%m/%Y %H:%M") + " (Brasília).")
    st.caption("Fontes: Banco Central do Brasil (Selic e câmbio) e IBGE (IPCA). "
               "O sinal não integra a nota municipal e não substitui a análise de viabilidade financeira.")


# 5. METODOLOGIA — transparência e análise de sensibilidade.
CRITERIOS_METODO = {
    "poder_compra": ("Poder de compra", "PIB per capita", "Potencial econômico local; não é renda familiar."),
    "mercado": ("Tamanho de mercado", "População estimada", "Dimensão do mercado potencial."),
    "densidade": ("Densidade demográfica", "Habitantes por km²", "Concentração territorial dos consumidores."),
    "crescimento": ("Crescimento populacional", "Crescimento anualizado da população", "Expansão potencial da base de consumidores."),
    "dinamismo": ("Dinamismo econômico", "Crescimento real anualizado do PIB", "Dinamismo da economia local, descontada a inflação."),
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
    st.caption("Cenário hipotético nacional, independente dos filtros territoriais. "
               "Não altera a Gold, os pesos oficiais ou qualquer outra página.")
    if ranking.empty:
        st.info("Não há municípios elegíveis para simular.")
        return
    # Controles inteiros de 0 a 100; os pesos são normalizados pela soma.
    iniciais = {c: round(p * 100) for c, p in pesos_oficiais.items()}
    st.button("Restaurar pesos oficiais", key="metodo_reset", on_click=restaurar_pesos_metodo,
              args=(iniciais,))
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
    st.caption(f"Soma informada: {soma}. Os pesos são convertidos proporcionalmente para totalizar 100%.")
    tabela_pesos = pd.DataFrame([
        {"Critério": CRITERIOS_METODO[c][0], "Peso oficial (%)": pesos_oficiais[c] * 100,
         "Peso efetivo simulado (%)": p / soma * 100}
        for c, p in pesos.items()
    ])
    st.dataframe(tabela_pesos, hide_index=True, column_config={
        "Peso oficial (%)": st.column_config.NumberColumn(format="%.2f"),
        "Peso efetivo simulado (%)": st.column_config.NumberColumn(format="%.2f"),
    })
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
    col2.metric("Candidatos mantidos no Top 5", f"{len(ids_oficiais & ids_simulados)} de {len(ids_oficiais)}")
    st.caption("A simulação usa notas já arredondadas da Gold; mesmo com os pesos oficiais, "
               "pequenas diferenças de score e posição podem ocorrer. O ranking oficial é soberano.")
    st.markdown("**Top 5 do cenário hipotético**")
    campos = {"posicao_simulada": "Posição simulada", "posicao_brasil": "Posição oficial",
              "nome_municipio": "Município", "sigla_uf": "UF", "nota_final": "Score oficial",
              "score_simulado": "Score simulado", "variacao_posicao": "Posições ganhas (+) / perdidas (-)"}
    st.dataframe(simulado.head(5)[list(campos)].rename(columns=campos), hide_index=True,
                 column_config={nome: st.column_config.NumberColumn(format="%.1f")
                                for nome in ("Score oficial", "Score simulado")})
    opcoes = simulado.sort_values(["nome_municipio", "sigla_uf"])
    nomes = dict(zip(opcoes["id_municipio"], opcoes["nome_municipio"] + " - " + opcoes["sigla_uf"]))
    ids = opcoes["id_municipio"].tolist()
    municipio = st.selectbox("Comparar um município elegível", ids,
                             index=ids.index(lider["id_municipio"]),
                             format_func=lambda id_: nomes[id_], key="metodo_municipio")
    linha = simulado.loc[simulado["id_municipio"].eq(municipio)].iloc[0]
    col1, col2, col3 = st.columns(3)
    col1.metric("Score oficial", formatar_numero(float(linha["nota_final"]), 1))
    col2.metric("Score simulado", formatar_numero(float(linha["score_simulado"]), 1))
    col3.metric("Posição simulada", f"{int(linha['posicao_simulada'])}º",
                delta=f"{int(linha['variacao_posicao']):+d} posições")
    detalhes = pd.DataFrame([
        {"Critério": CRITERIOS_METODO[c][0], "Nota publicada": float(linha[f"nota_{c}"]),
         "Peso simulado (%)": p / soma * 100,
         "Contribuição simulada (pontos)": float(linha[f"nota_{c}"]) * p / soma}
        for c, p in pesos.items()
    ])
    st.dataframe(detalhes, hide_index=True, column_config={
        "Peso simulado (%)": st.column_config.NumberColumn(format="%.2f"),
        "Contribuição simulada (pontos)": st.column_config.NumberColumn(format="%.2f"),
    })
    st.download_button("Baixar cenário simulado (CSV)",
                       simulado[list(campos)].rename(columns=campos).to_csv(
                           index=False, sep=";", decimal=",").encode("utf-8-sig"),
                       file_name="ranking_cenario_hipotetico.csv", mime="text/csv", key="metodo_csv")


def exibir_metodologia(ranking: pd.DataFrame, indicadores: pd.DataFrame, macro: pd.DataFrame) -> None:
    """Documenta a metodologia oficial sem alterar os dados da Gold."""
    from src.config import carregar_ranking as carregar_config_ranking

    config = carregar_config_ranking()
    pesos = config["pesos"]
    janelas = config["janelas"]
    pop_min = config["elegibilidade"]["populacao_min"]
    versao = config["versao_criterios"]
    st.subheader("Como identificamos os municípios prioritários?")
    st.write("A análise combina cinco indicadores municipais em um score de 0 a 100, "
             "para apoiar a triagem de mercados de uma rede de academias de mensalidade acessível.")
    st.caption("Metodologia nacional: os filtros territoriais não alteram os percentis nem os pesos oficiais.")
    col1, col2, col3 = st.columns(3)
    col1.metric("Universo municipal", formatar_numero(len(indicadores)))
    col2.metric("Municípios elegíveis", formatar_numero(len(ranking)))
    col3.metric("Versão da configuração", versao)
    versoes_gold = set(ranking["versao_criterios"].dropna().astype(str)) if not ranking.empty else set()
    divergencia = bool(versoes_gold and versoes_gold != {versao})
    if divergencia:
        st.warning("A versão dos critérios na Gold difere da configuração local. "
                   "Confirme a configuração usada na carga antes de interpretar os pesos abaixo.")
    st.caption("Versões registradas na Gold: " + (", ".join(sorted(versoes_gold)) or "Não disponível"))
    st.markdown("### 1. Elegibilidade")
    st.write(f"População estimada de pelo menos {formatar_numero(pop_min)} habitantes, sem limite superior, "
             "e disponibilidade dos cinco indicadores usados no score. Municípios sem os dados "
             "necessários permanecem consultáveis no perfil municipal, mas ficam fora do ranking.")
    st.markdown("### 2. Critérios e pesos da configuração")
    criterios = pd.DataFrame([
        {"Critério": nome, "Peso (%)": pesos[c] * 100, "Indicador": indicador, "Justificativa": motivo}
        for c, (nome, indicador, motivo) in CRITERIOS_METODO.items()
    ])
    fig = go.Figure(go.Bar(x=criterios["Peso (%)"], y=criterios["Critério"], orientation="h",
                          marker_color=COR_DESTAQUE,
                          text=[f"{formatar_numero(v, 1)}%" for v in criterios["Peso (%)"]],
                          textposition="outside", cliponaxis=False,
                          hovertemplate="%{y}: %{x:.1f}%<extra></extra>"))
    fig.update_layout(height=300, showlegend=False, separators=",.",
                      margin=dict(l=10, r=40, t=10, b=15), xaxis_title="Peso no score (%)")
    fig.update_xaxes(range=[0, max(10, float(criterios["Peso (%)"].max()) * 1.2)], showgrid=False)
    fig.update_yaxes(autorange="reversed")
    st.plotly_chart(fig, key="metodo_pesos_grafico")
    st.dataframe(criterios, hide_index=True, column_config={
        "Peso (%)": st.column_config.NumberColumn(format="%.1f")})
    st.markdown("### 3. Normalização e score")
    st.write("A nota é o percentil de cada indicador entre todos os municípios elegíveis do Brasil. "
             "A ordenação é crescente e empates recebem a menor posição do grupo.")
    st.latex(r"n_{ij}=100\,\frac{r_{ij}-1}{N-1}\quad (N>1)")
    st.caption("N: número de elegíveis; r: posição crescente do indicador. Se N = 1, a nota é zero.")
    st.latex(r"S_i=\sum_{j=1}^{5} w_j n_{ij},\qquad \sum_{j=1}^{5}w_j=1")
    formula = " + ".join(f"{pesos[c]:.6g} \\cdot n_{{{i}}}" for i, c in enumerate(CRITERIOS_METODO, 1))
    st.latex("S_i=" + formula)
    st.write("O pipeline pondera as notas antes de arredondá-las. O score final é arredondado "
             "para uma casa decimal (meio para cima). Desempates: maior população e, depois, "
             "menor código IBGE. As posições nacionais, estaduais e regionais são oficiais da Gold.")
    with st.expander("Regras de cálculo dos indicadores"):
        st.markdown("- **PIB per capita:** PIB em reais dividido pela população do mesmo ano; "
                    "se indisponível, usa-se a estimativa disponível mais próxima e posterior.\n"
                    f"- **Densidade:** população recente dividida pela área territorial de {janelas['ano_area_territorial']}.\n"
                    f"- **Crescimento populacional:** taxa anualizada desde {janelas['ano_base_crescimento_populacao']}.\n"
                    f"- **Dinamismo:** crescimento real anualizado do PIB desde {janelas['ano_base_crescimento_pib']}, "
                    "descontando a inflação acumulada pelo IPCA.")
        st.latex(r"g=100\left[\left(\frac{V_f}{V_0}\right)^{1/t}-1\right]")
        st.caption("No crescimento real do PIB, a razão V_f/V_0 é dividida pelo fator de inflação acumulado antes da anualização.")
    st.divider()
    if divergencia:
        st.info("Simulador indisponível até conciliar a versão dos critérios.")
    else:
        exibir_simulador_metodo(ranking, pesos)
    st.divider()
    st.markdown("### 4. Fontes de dados e linhagem")
    st.markdown("- [IBGE — SIDRA](https://sidra.ibge.gov.br/): população, PIB, área territorial e IPCA.\n"
                "- [IBGE — API de Localidades](https://servicodados.ibge.gov.br/api/docs/localidades): municípios, UFs e regiões.\n"
                "- [Banco Central — SGS](https://www.bcb.gov.br/estabilidadefinanceira/seriestemporais): Selic e câmbio.")
    st.code("APIs → Bronze (JSON) → Silver (dados tratados) → Gold → Streamlit", language=None)
    st.caption("A Gold registra referências de origem e timestamps; a rastreabilidade detalhada "
               "permanece no banco. O dashboard consulta somente a camada Gold.")
    datas = []
    for nome, df, campo in [("Ranking", ranking, "calculado_em"),
                             ("Indicadores municipais", indicadores, "atualizado_em"),
                             ("Contexto macroeconômico", macro, "atualizado_em")]:
        data = pd.to_datetime(df[campo], errors="coerce", utc=True).max() if campo in df else pd.NaT
        rotulo = data.tz_convert("America/Sao_Paulo").strftime("%d/%m/%Y %H:%M") if pd.notna(data) else "Não disponível"
        datas.append({"Conjunto": nome, "Última atualização (Brasília)": rotulo})
    st.dataframe(pd.DataFrame(datas), hide_index=True)
    st.caption("Atualização semanal prevista via n8n. As datas acima refletem a carga efetivamente registrada. "
               "Resultados em cache por até uma hora, conforme a especificação.")
    st.markdown("### 5. Limitações e uso responsável")
    st.markdown("- PIB per capita não equivale à renda disponível das famílias; indústria, mineração e royalties podem distorcê-lo.\n"
                "- Densidade municipal mistura áreas urbanas e rurais e não mede o raio de atendimento de uma academia.\n"
                "- PIB municipal tem defasagem; os anos de referência dos indicadores podem ser diferentes.\n"
                f"- Estimativas populacionais anteriores a {janelas['ano_base_crescimento_populacao']} têm quebra de base; "
                "não são usadas no crescimento.\n"
                "- O modelo não inclui concorrência, faixa etária, aluguel, localização intramunicipal, "
                "previsão de matrículas ou retorno financeiro.\n"
                "- O contexto macroeconômico é nacional e separado da nota municipal.\n"
                "- Os critérios foram definidos para um cliente hipotético e precisam ser validados com um cliente real.")
    st.info("Use o ranking como triagem para estudos de mercado e viabilidade, não como decisão automática de investimento.")
    st.markdown("Documentação: [PRD](https://github.com/micaellimaj/bussola-radar-expansao-lakehouse-AI/blob/main/prd.md) · "
                "[Especificação técnica](https://github.com/micaellimaj/bussola-radar-expansao-lakehouse-AI/blob/main/spec.md) · "
                "[Configuração dos pesos](https://github.com/micaellimaj/bussola-radar-expansao-lakehouse-AI/blob/main/config/ranking.toml)")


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
aba1, aba_matriz, aba2, aba3, aba_metodo = st.tabs([
    "Ranking de expansão",
    "Densidade × PIB per capita",
    "Perfil municipal",
    "Contexto macroeconômico",
    "Como o ranking funciona",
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

# 6.2. MATRIZ DE ATRATIVIDADE
with aba_matriz:
    exibir_matriz(df_ranking, df_ranking_filtrado)

# 6.3. PERFIL MUNICIPAL
with aba2:
    exibir_perfil_municipal(df_indicadores_filtrado, df_ranking)

# 6.4. CONTEXTO MACROECONÔMICO
with aba3:
    exibir_cenario_macro(df_macro)

# 6.5. METODOLOGIA
with aba_metodo:
    exibir_metodologia(df_ranking, df_indicadores, df_macro)

# 7. RODAPÉ
st.divider()
st.caption("Bússola Pública | Squad LegoDados | Fontes: IBGE e Banco Central do Brasil.")
