"""Testes analíticos do dashboard: não chamam APIs nem o Neon."""

import pandas as pd
import pytest

from src.app.utils import formatar_indicador, formatar_numero
from src.app.views.macroeconomia import (
    criar_grafico_macro,
    obter_referencia_macro,
    preparar_macro,
    variacao_ipca_mes_anterior,
)
from src.app.views.matriz import (
    calcular_corte_nacional,
    classificar_quadrantes,
    criar_grafico_matriz,
)
from src.app.views.metodologia import simular_ranking
from src.app.views.perfil_municipal import criar_grafico_populacao, diferenca_pib_per_capita
from src.app.views.ranking import calcular_concentracao_regional


def test_concentracao_top_50_nacional():
    ranking = pd.DataFrame(
        {
            "posicao_brasil": range(1, 61),
            "nome_regiao": ["Sul"] * 30 + ["Sudeste"] * 20 + ["Norte"] * 10,
        }
    )
    resultado = calcular_concentracao_regional(ranking.sample(frac=1, random_state=42))
    contagem = resultado.set_index("regiao")
    assert contagem.loc["Sul", "municipios"] == 30
    assert contagem.loc["Sudeste", "municipios"] == 20
    assert contagem.loc["Norte", "municipios"] == 0
    assert resultado["municipios"].sum() == 50
    assert resultado["participacao_pct"].sum() == pytest.approx(100)


def test_concentracao_recorte_menor_e_vazio():
    ranking = pd.DataFrame({"posicao_brasil": [1, 2], "nome_regiao": ["Sul", "Norte"]})
    resultado = calcular_concentracao_regional(ranking)
    assert resultado["municipios"].sum() == 2
    assert resultado["participacao_pct"].max() == 50
    assert calcular_concentracao_regional(ranking.iloc[:0])["municipios"].sum() == 0


def test_quadrantes_e_cortes_nacionais():
    ranking = pd.DataFrame(
        {
            "posicao_brasil": [1, 2, 3, 4],
            "nome_municipio": list("ABCD"),
            "sigla_uf": ["BA"] * 4,
            "nota_densidade": [90, 50, 50, 90],
            "nota_poder_compra": [90, 90, 50, 50],
            "densidade_hab_km2": [200, 100, 100, 200],
            "pib_per_capita_reais": [60000, 60000, 30000, 30000],
            "populacao": [100000] * 4,
            "nota_final": [90, 70, 50, 60],
        }
    )
    matriz = classificar_quadrantes(ranking)
    assert matriz["quadrante"].str[:2].tolist() == ["Q1", "Q2", "Q3", "Q4"]
    corte = calcular_corte_nacional(ranking, "densidade_hab_km2", "nota_densidade")
    assert corte == 150
    fig = criar_grafico_matriz(matriz, corte, 45000)
    assert len(fig.layout.shapes) == 3
    assert "quadrante" not in ranking


def test_benchmark_e_formatacao():
    assert diferenca_pib_per_capita(75000, 50000) == pytest.approx(50)
    assert diferenca_pib_per_capita(100, 0) is None
    assert diferenca_pib_per_capita(None, 100) is None
    assert formatar_numero(5571.23, 2) == "5.571,23"
    assert formatar_indicador(None) == "—"


def test_historico_preserva_lacunas():
    fig = criar_grafico_populacao(pd.DataFrame({"ano": [2024, 2026], "populacao": [100, 110]}))
    assert list(fig.data[0].x) == [2024, 2025, 2026]
    assert pd.isna(fig.data[0].y[1])
    assert fig.data[0].connectgaps is False


def test_macro_referencia_e_lacunas():
    bruto = pd.DataFrame(
        {
            "mes": ["2026-09-01", "2026-10-01", "2026-12-01"],
            "sinal_momento": ["favoravel", "neutro", None],
            "eh_mes_completo": [True, True, False],
            "selic_meta_fim_mes_pct": [12, 12, 11],
            "var_selic_12m_pp": [0, 0, -1],
            "ipca_mensal_pct": [0.1, 0.2, None],
            "ipca_12m_pct": [4.1, 4.2, None],
            "cambio_medio_mes": [5, 5, 5.1],
            "cambio_fim_mes": [5, 5, 5.1],
            "var_cambio_12m_pct": [0, 0, 2],
        }
    )
    macro = preparar_macro(bruto)
    ref = obter_referencia_macro(macro)
    assert ref is not None and ref["mes"] == pd.Timestamp("2026-10-01")
    assert variacao_ipca_mes_anterior(macro, ref) == pytest.approx(0.1)
    fig = criar_grafico_macro(macro, "selic_meta_fim_mes_pct", "%", ref["mes"])
    assert len(fig.data[0].x) == 4
    assert pd.isna(fig.data[0].y[2])
    assert fig.data[0].connectgaps is False


def test_simulacao_preserva_ranking_e_desempate():
    ranking = pd.DataFrame(
        {
            "id_municipio": [2, 1, 3],
            "posicao_brasil": [1, 2, 3],
            "populacao": [100000, 120000, 150000],
            "nota_final": [80, 70, 60],
            "nota_poder_compra": [60, 80, 50],
            "nota_mercado": [80, 80, 80],
            "nota_densidade": [70, 70, 70],
            "nota_crescimento": [50, 50, 50],
            "nota_dinamismo": [50, 50, 50],
        }
    )
    pesos = {"poder_compra": 0, "mercado": 100, "densidade": 0, "crescimento": 0, "dinamismo": 0}
    copia = ranking.copy(deep=True)
    simulado = simular_ranking(ranking, pesos)
    assert simulado["id_municipio"].tolist() == [3, 1, 2]
    assert simulado["score_simulado"].tolist() == [80, 80, 80]
    pd.testing.assert_frame_equal(ranking, copia)
    with pytest.raises(ValueError):
        simular_ranking(ranking, dict.fromkeys(pesos, 0))
