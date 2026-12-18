"""Cenário econômico nacional (P7 a P10)."""

from typing import Any

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from src.app.constantes import COR_BORDA, COR_DESTAQUE, COR_OURO, COR_TEXTO_SECUNDARIO
from src.app.utils import formatar_indicador, formatar_numero

SINAIS_MACRO = {
    "favoravel": (
        "Favorável",
        "Os três critérios do modelo foram atendidos. "
        "O cenário permite aprofundar os estudos de expansão.",
    ),
    "neutro": (
        "Neutro",
        "Dois critérios foram atendidos. Avalie o risco do critério não atendido.",
    ),
    "cautela": (
        "Cautela",
        "No máximo um critério foi atendido. "
        "Reavalie os riscos e as premissas do plano de expansão.",
    ),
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
        "selic_meta_fim_mes_pct",
        "var_selic_12m_pp",
        "ipca_mensal_pct",
        "ipca_12m_pct",
        "cambio_medio_mes",
        "cambio_fim_mes",
        "var_cambio_12m_pct",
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


def formatar_variacao(valor: Any, unidade: str) -> str:
    if pd.isna(valor):
        return "Sem comparação disponível"
    sinal = "+" if float(valor) > 0 else ""
    return f"{sinal}{formatar_numero(float(valor), 2)} {unidade}"


def resultado_teste_macro(valor: Any) -> str:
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
    fig = go.Figure(
        go.Scatter(
            x=dados["mes"],
            y=dados[coluna],
            mode="lines+markers",
            line=dict(color=COR_DESTAQUE, width=2.5),
            marker=dict(size=4),
            connectgaps=False,
            name="Série mensal",
            hovertemplate=f"%{{x|%m/%Y}}<br>%{{y:,.2f}} {unidade}<extra></extra>",
        )
    )
    parciais = dados.loc[dados["eh_mes_completo"].eq(False) & dados[coluna].notna()]
    if not parciais.empty:
        fig.add_trace(
            go.Scatter(
                x=parciais["mes"],
                y=parciais[coluna],
                mode="markers",
                name="Mês incompleto",
                marker=dict(symbol="diamond-open", size=11, color=COR_DESTAQUE, line=dict(width=2)),
                hovertemplate=f"%{{x|%m/%Y}} (parcial)<br>%{{y:,.2f}} {unidade}<extra></extra>",
            )
        )
    if referencia is not None:
        ponto = dados.loc[dados["mes"].eq(referencia) & dados[coluna].notna()]
        if not ponto.empty:
            fig.add_trace(
                go.Scatter(
                    x=ponto["mes"],
                    y=ponto[coluna],
                    mode="markers",
                    name="Referência do sinal",
                    marker=dict(size=10, color=COR_OURO, line=dict(width=1.5, color="white")),
                    hovertemplate=(
                        f"Referência do sinal: %{{x|%m/%Y}}<br>%{{y:,.2f}} {unidade}<extra></extra>"
                    ),
                )
            )
    if limite is not None:
        fig.add_hline(
            y=limite,
            line_dash="dash",
            line_color=COR_TEXTO_SECUNDARIO,
            annotation_text=f"Limite: {formatar_numero(limite, 1)}%",
            annotation_position="top left",
        )
    fig.update_layout(
        height=320,
        showlegend=False,
        separators=",.",
        margin=dict(l=8, r=12, t=30, b=12),
        yaxis_title=unidade,
    )
    fig.update_xaxes(tickformat="%m/%Y", nticks=5, showgrid=False)
    fig.update_yaxes(showgrid=True, gridcolor=COR_BORDA)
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
        st.info(
            "Ainda não há mês com sinal econômico calculado na Gold. "
            "As séries disponíveis continuam acessíveis abaixo."
        )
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
        col1.metric(
            "Selic no fim do mês",
            formatar_indicador(referencia["selic_meta_fim_mes_pct"], 2, sufixo="% a.a."),
        )
        col1.caption("12 meses: " + formatar_variacao(referencia["var_selic_12m_pp"], "p.p."))
        col2.metric(
            "IPCA acumulado em 12 meses",
            formatar_indicador(referencia["ipca_12m_pct"], 2, sufixo="%"),
        )
        delta_ipca = variacao_ipca_mes_anterior(macro, referencia)
        col2.caption("Frente ao mês anterior: " + formatar_variacao(delta_ipca, "p.p."))
        col3.metric(
            "Dólar médio mensal",
            formatar_indicador(referencia["cambio_medio_mes"], 2, prefixo="R$ "),
        )
        col3.caption("12 meses: " + formatar_variacao(referencia["var_cambio_12m_pct"], "%"))

        st.subheader("O que sustenta o sinal econômico?")
        colunas = st.columns(3)
        regras = [
            (
                "Juros",
                "teste_juros_ok",
                "Selic estável ou menor em 12 meses.",
                "Impacto potencial no custo de financiamento de obras e equipamentos.",
            ),
            (
                "Inflação",
                "teste_inflacao_ok",
                f"IPCA em 12 meses até {formatar_numero(teto_ipca, 1)}%.",
                "Impacto potencial no poder de compra e nas mensalidades.",
            ),
            (
                "Câmbio",
                "teste_cambio_ok",
                f"Alta do dólar em 12 meses de até {formatar_numero(teto_cambio, 1)}%.",
                "Impacto potencial no preço dos equipamentos importados.",
            ),
        ]
        for coluna, (nome, campo, regra, impacto) in zip(colunas, regras, strict=True):
            coluna.markdown(f"**{nome} — {resultado_teste_macro(referencia[campo])}**")
            coluna.write(regra)
            coluna.caption(impacto)

    st.divider()
    st.subheader("Evolução dos indicadores econômicos")
    janela = st.selectbox(
        "Período das séries históricas",
        [12, 24, 36, 0],
        index=2,
        format_func=lambda n: f"Últimos {n} meses" if n else "Todo o histórico",
        key="macro_periodo",
    )
    serie = (
        macro
        if janela == 0
        else macro.loc[macro["mes"].ge(macro["mes"].max() - pd.DateOffset(months=janela - 1))]
    )
    ref_data = None if referencia is None else referencia["mes"]
    colunas = st.columns(3)
    graficos = [
        ("Meta Selic no fim do mês", "selic_meta_fim_mes_pct", "% a.a.", None),
        ("IPCA acumulado em 12 meses", "ipca_12m_pct", "%", teto_ipca),
        ("Dólar médio mensal", "cambio_medio_mes", "R$/US$", None),
    ]
    for coluna, (titulo, campo, unidade, limite) in zip(colunas, graficos, strict=True):
        with coluna:
            st.markdown(f"**{titulo}**")
            if serie[campo].notna().any():
                st.plotly_chart(
                    criar_grafico_macro(serie, campo, unidade, ref_data, limite),
                    key=f"macro_grafico_{campo}",
                )
            else:
                st.info("Sem dados neste período.")
    st.caption(
        "Losango: mês incompleto. Ponto destacado: referência do sinal, "
        "quando disponível no período. Dados ausentes não são interpolados. "
        "Cada gráfico possui sua própria unidade e escala."
    )

    st.divider()
    st.subheader("Histórico e dados de apoio")
    tabela = serie.loc[:, list(COLUNAS_MACRO)].sort_values("mes", ascending=False).copy()
    tabela["mes"] = tabela["mes"].dt.strftime("%m/%Y")
    for campo in ("teste_juros_ok", "teste_inflacao_ok", "teste_cambio_ok"):
        tabela[campo] = tabela[campo].map(resultado_teste_macro)
    tabela["sinal_momento"] = tabela["sinal_momento"].map(
        lambda v: SINAIS_MACRO[v][0] if pd.notna(v) and v in SINAIS_MACRO else "Sem sinal"
    )
    tabela["eh_mes_completo"] = tabela["eh_mes_completo"].map(
        lambda v: "Sem dados" if pd.isna(v) else "Sim" if bool(v) else "Não"
    )
    tabela = tabela.rename(columns=COLUNAS_MACRO)
    st.dataframe(tabela, hide_index=True)
    st.download_button(
        "Baixar histórico macroeconômico em CSV",
        tabela.to_csv(index=False, sep=";", decimal=",").encode("utf-8-sig"),
        file_name="contexto_macroeconomico.csv",
        mime="text/csv",
        key="macro_csv",
    )
    if "atualizado_em" in macro.columns:
        atualizacao = pd.to_datetime(macro["atualizado_em"], errors="coerce", utc=True).max()
        if pd.notna(atualizacao):
            st.caption(
                "Última atualização registrada na Gold: "
                + atualizacao.tz_convert("America/Sao_Paulo").strftime("%d/%m/%Y %H:%M")
                + " (Brasília)."
            )
    st.caption(
        "Fontes: Banco Central do Brasil (Selic e câmbio) e IBGE (IPCA). "
        "O sinal não integra a nota municipal e não substitui a análise de viabilidade financeira."
    )
