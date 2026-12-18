"""Perfil municipal e comparativos P4 e P5."""

from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.app.constantes import COR_COMPARACAO, COR_DESTAQUE, ROTULOS_PORTE
from src.app.dados import consultar_dados
from src.app.utils import formatar_indicador, formatar_numero

NOTAS_PERFIL = {
    "nota_poder_compra": "Poder de compra",
    "nota_mercado": "Mercado",
    "nota_densidade": "Densidade",
    "nota_crescimento": "Crescimento",
    "nota_dinamismo": "Dinamismo",
}


def diferenca_pib_per_capita(municipal: Any, estadual: Any) -> float | None:
    """Diferença percentual em relação à referência estadual da Gold."""
    if pd.isna(municipal) or pd.isna(estadual) or float(estadual) <= 0:
        return None
    return (float(municipal) / float(estadual) - 1) * 100


def criar_benchmark_pib(municipal: Any, estadual: Any) -> go.Figure:
    fig = go.Figure(
        go.Bar(
            x=[float(municipal), float(estadual)],
            y=["Município", "Média da UF"],
            orientation="h",
            marker_color=[COR_DESTAQUE, COR_COMPARACAO],
            text=[formatar_indicador(v, 2, "R$ ") for v in (municipal, estadual)],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: R$ %{x:,.2f}<extra></extra>",
        )
    )
    fig.update_layout(
        height=240,
        separators=",.",
        showlegend=False,
        margin=dict(l=10, r=20, t=15, b=20),
        xaxis_title="R$ por habitante",
    )
    minimo = min(0, float(municipal), float(estadual))
    maximo = max(0, float(municipal), float(estadual))
    folga = max(maximo - minimo, 1) * 0.30
    fig.update_xaxes(
        range=[minimo - folga if minimo < 0 else 0, maximo + folga],
        showgrid=False,
        tickformat=",.0f",
    )
    fig.update_yaxes(autorange="reversed")
    return fig


def criar_grafico_notas(linha: pd.Series) -> go.Figure:
    notas = [float(linha[c]) for c in NOTAS_PERFIL]
    fig = go.Figure(
        go.Bar(
            x=notas,
            y=list(NOTAS_PERFIL.values()),
            orientation="h",
            marker_color=COR_DESTAQUE,
            text=[formatar_numero(n, 1) for n in notas],
            textposition="outside",
            cliponaxis=False,
            hovertemplate="%{y}: %{x:.1f}<extra></extra>",
        )
    )
    fig.update_layout(
        height=300,
        separators=",.",
        showlegend=False,
        margin=dict(l=10, r=20, t=15, b=20),
        xaxis_title="Nota (0–100)",
    )
    fig.update_xaxes(range=[0, 110], tickvals=[0, 25, 50, 75, 100], showgrid=False)
    fig.update_yaxes(autorange="reversed")
    return fig


def criar_grafico_populacao(historico: pd.DataFrame) -> go.Figure:
    historico = historico.sort_values("ano")
    # Eixo categórico inclui anos ausentes, sem inventar valores intermediários.
    anos = list(range(int(historico["ano"].min()), int(historico["ano"].max()) + 1))
    serie = historico.set_index("ano")["populacao"].reindex(anos)
    fig = go.Figure(
        go.Scatter(
            x=anos,
            y=serie,
            mode="lines+markers",
            connectgaps=False,
            line=dict(color=COR_DESTAQUE, width=3),
            marker=dict(size=8),
            hovertemplate="%{x}: %{y:,.0f} habitantes<extra></extra>",
        )
    )
    fig.update_layout(
        height=290,
        separators=",.",
        margin=dict(l=10, r=15, t=15, b=20),
        xaxis_title="Ano",
        yaxis_title="Habitantes",
    )
    fig.update_xaxes(tickmode="array", tickvals=anos, showgrid=False)
    fig.update_yaxes(tickformat=",.0f", rangemode="tozero")
    return fig


def exibir_comparativos_municipais(indicadores: pd.DataFrame) -> None:
    """P4 e P5: universo populacional do projeto, sem exigir score completo."""
    st.divider()
    st.subheader("Quais municípios se destacam no recorte?")
    base = indicadores.loc[indicadores["populacao"].ge(100_000)].copy()
    st.caption(
        "Municípios com pelo menos 100 mil habitantes, conforme o limite do projeto. "
        "Os comparativos não exigem elegibilidade completa para o ranking."
    )
    if base.empty:
        st.info("Nenhum município com pelo menos 100 mil habitantes neste recorte.")
        return
    p4 = base.loc[base["pib_per_capita_acima_media_uf"].eq(True)].copy()  # noqa: E712
    p4["diferenca_pct"] = [
        diferenca_pib_per_capita(m, u)
        for m, u in zip(
            p4["pib_per_capita_reais"], p4["pib_per_capita_media_uf_reais"], strict=True
        )
    ]
    p4 = p4.sort_values(
        ["diferenca_pct", "id_municipio"], ascending=[False, True], na_position="last"
    )
    p5 = base.dropna(subset=["crescimento_pop_aa_pct"]).sort_values(
        ["crescimento_pop_aa_pct", "id_municipio"], ascending=[False, True]
    )
    c1, c2 = st.columns(2)
    c1.metric("Acima da média estadual (P4)", formatar_numero(len(p4)))
    c2.metric("Com crescimento populacional calculado (P5)", formatar_numero(len(p5)))
    t4, t5 = st.tabs(["PIB per capita acima da UF", "Crescimento populacional desde 2024"])
    with t4:
        if p4.empty:
            st.info("Nenhum município com PIB per capita acima da referência estadual.")
        else:
            colunas = {
                "nome_municipio": "Município",
                "sigla_uf": "UF",
                "pib_per_capita_reais": "PIB per capita (R$)",
                "pib_per_capita_media_uf_reais": "Referência UF (R$)",
                "diferenca_pct": "Diferença (%)",
            }
            tabela = p4[list(colunas)].rename(columns=colunas)
            st.dataframe(
                tabela,
                hide_index=True,
                column_config={
                    "PIB per capita (R$)": st.column_config.NumberColumn(format="%.2f"),
                    "Referência UF (R$)": st.column_config.NumberColumn(format="%.2f"),
                    "Diferença (%)": st.column_config.NumberColumn(format="%.2f%%"),
                },
            )
            st.download_button(
                "Baixar comparativo P4",
                tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                "comparativo_pib_per_capita.csv",
                "text/csv",
                key="download_p4",
            )
    with t5:
        if p5.empty:
            st.info("Nenhum município com crescimento populacional calculado.")
        else:
            colunas = {
                "nome_municipio": "Município",
                "sigla_uf": "UF",
                "ano_populacao": "Ano da população",
                "populacao": "População",
                "crescimento_pop_aa_pct": "Crescimento anual (%)",
            }
            tabela = p5[list(colunas)].rename(columns=colunas)
            st.caption("Ordenação pela taxa anualizada desde 2024, não pela variação acumulada.")
            st.dataframe(
                tabela,
                hide_index=True,
                column_config={
                    "Crescimento anual (%)": st.column_config.NumberColumn(format="%.2f%%"),
                },
            )
            st.download_button(
                "Baixar comparativo P5",
                tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
                "comparativo_crescimento.csv",
                "text/csv",
                key="download_p5",
            )


def exibir_perfil_municipal(indicadores: pd.DataFrame, ranking: pd.DataFrame) -> None:
    """Perfil municipal, benchmarking estadual e perguntas P4/P5."""
    st.subheader("Conheça o mercado de cada município")
    if indicadores.empty:
        st.info("Nenhum município encontrado para os filtros selecionados.")
        return
    base = indicadores.sort_values(["nome_municipio", "sigla_uf", "id_municipio"]).set_index(
        "id_municipio", drop=False
    )
    rotulos = (base["nome_municipio"] + " — " + base["sigla_uf"]).to_dict()
    # Preferir o líder do ranking quando não houver seleção anterior válida.
    ids = list(base.index)
    candidatos = ranking.loc[ranking["id_municipio"].isin(ids)].sort_values("posicao_brasil")
    padrao = candidatos.iloc[0]["id_municipio"] if not candidatos.empty else ids[0]
    if st.session_state.get("perfil_municipio") not in ids:
        st.session_state["perfil_municipio"] = padrao
    id_municipio = st.selectbox(
        "Selecione o município", ids, format_func=rotulos.__getitem__, key="perfil_municipio"
    )
    linha = base.loc[id_municipio]
    linha_rank = ranking.loc[ranking["id_municipio"].eq(id_municipio)]
    st.markdown(f"### {linha['nome_municipio']} — {linha['nome_uf']}")
    porte = ROTULOS_PORTE.get(linha["porte"], "Porte não informado")
    st.caption(f"Região {linha['nome_regiao']} | {porte}")

    c1, c2, c3 = st.columns(3)
    c1.metric("População", formatar_indicador(linha["populacao"]))
    # A origem registra PIB em milhares de reais, não reais.
    c2.metric(
        "PIB total (R$)",
        formatar_indicador(
            float(linha["pib_mil_reais"]) * 1000 if pd.notna(linha["pib_mil_reais"]) else None,
            0,
            "R$ ",
        ),
    )
    c3.metric("PIB per capita", formatar_indicador(linha["pib_per_capita_reais"], 2, "R$ "))
    st.caption(
        f"População: {formatar_indicador(linha['ano_populacao'])} | "
        f"PIB: {formatar_indicador(linha['ano_pib'])} | "
        f"Ano da população usada no PIB per capita: "
        f"{formatar_indicador(linha['ano_populacao_per_capita'])}."
    )
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Densidade (hab/km²)", formatar_indicador(linha["densidade_hab_km2"], 2))
    c2.metric("Área (km²)", formatar_indicador(linha["area_km2"], 2))
    c3.metric(
        "Cresc. população a.a.", formatar_indicador(linha["crescimento_pop_aa_pct"], 2, sufixo="%")
    )
    c4.metric(
        "Cresc. real do PIB a.a.",
        formatar_indicador(linha["crescimento_pib_real_aa_pct"], 2, sufixo="%"),
    )
    st.caption("Taxas anualizadas: população desde 2024; PIB real desde 2019.")

    st.divider()
    st.subheader("Posicionamento no ranking oficial")
    if linha_rank.empty:
        st.info(
            "O município não possui posição no ranking oficial da Gold. "
            "A elegibilidade exige população mínima e os cinco critérios disponíveis."
        )
    else:
        r = linha_rank.iloc[0]
        c1, c2, c3, c4 = st.columns(4)
        c1.metric("Ranking Brasil", formatar_indicador(r["posicao_brasil"], sufixo="º"))
        c2.metric("Ranking UF", formatar_indicador(r["posicao_uf"], sufixo="º"))
        c3.metric("Ranking Região", formatar_indicador(r["posicao_regiao"], sufixo="º"))
        c4.metric("Score final", formatar_indicador(r["nota_final"], 1, sufixo=" / 100"))
        st.plotly_chart(criar_grafico_notas(r), key="perfil_notas")
        st.caption(
            "Notas por percentil nacional; o score final é ponderado. As notas não são pesos."
        )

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
                st.caption(
                    "Diferença percentual não calculável para referência estadual não positiva."
                )
            st.plotly_chart(criar_benchmark_pib(municipal, estadual), key="perfil_benchmark")
            flag = linha["pib_per_capita_acima_media_uf"]
            if not pd.isna(flag):
                st.write(
                    "O município está acima da média da UF."
                    if bool(flag)
                    else "O município não supera a média da UF."
                )
        st.caption(
            "Referência estadual da Gold: soma do PIB dividida pela soma da população "
            "correspondente. Não é renda domiciliar nem média simples das cidades."
        )
    with evolucao:
        st.subheader("Evolução da população")
        try:
            historico = consultar_dados(
                "SELECT id_municipio, ano, populacao FROM gold.historico_populacao ORDER BY ano"
            )
        except Exception:
            st.info(
                "Histórico indisponível. Verifique se a view gold.historico_populacao "
                "foi criada e se app_leitura possui acesso. "
                "Os demais indicadores continuam disponíveis."
            )
        else:
            serie = historico.loc[historico["id_municipio"].eq(id_municipio)].dropna(
                subset=["ano", "populacao"]
            )
            if serie.empty:
                st.info("Nenhuma estimativa histórica disponível para este município.")
            else:
                st.plotly_chart(criar_grafico_populacao(serie), key="perfil_historico")
                st.caption(
                    "Estimativas disponíveis desde 2024. Anos ausentes não são interpolados."
                )
    exibir_comparativos_municipais(indicadores)
