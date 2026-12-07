"""Regras silver -> gold (spec 4.2, prd 4) com as amostras da Etapa 2, sem banco."""

from __future__ import annotations

import json
from dataclasses import replace
from datetime import date
from decimal import Decimal
from typing import Any

import pytest

from src.config import carregar_ranking
from src.transformacao import gold, silver
from tests.apoio import ler_amostra

PARAMS = gold.ParametrosGold.do_config(carregar_ranking())


def _amostra(nome: str) -> Any:
    return json.loads(ler_amostra(nome))


def _ipca_da_amostra() -> dict[date, float]:
    """IPCA mensal de jan/2020 a out/2026, passando pelo achatamento da silver."""
    return {
        linha[0]: float(linha[2])
        for linha in silver.linhas_ipca(_amostra("ibge_ipca_mensal"), 1)
        if linha[2] is not None
    }


def _fatos_da_amostra() -> dict[int, dict[str, dict[int, gold.Medida]]]:
    """Populacao 2026, PIB 2023 e area 2022 das amostras, como a silver grava."""
    fatos: dict[int, dict[str, dict[int, gold.Medida]]] = {}
    for nome, agregado, variavel in [
        ("ibge_populacao_2026", 6579, 9324),
        ("ibge_pib_2023", 5938, 37),
        ("ibge_area_territorial_2022", 4714, 6318),
    ]:
        for linha in silver.linhas_fato_municipal(_amostra(nome), agregado, variavel, 10):
            id_municipio, ano, _, indicador, valor = linha[:5]
            fatos.setdefault(id_municipio, {}).setdefault(indicador, {})[ano] = gold.Medida(
                float(valor) if valor is not None else None, int(linha[8])
            )
    return fatos


MUNICIPIOS = [
    gold.Municipio(1100015, "Alta Floresta D'Oeste", "RO", "Rondônia", "Norte"),
    gold.Municipio(1100023, "Ariquemes", "RO", "Rondônia", "Norte"),
    gold.Municipio(1100031, "Cabixi", "RO", "Rondônia", "Norte"),
]


# --------------------------------------------------------------------------- #
# Parametros
# --------------------------------------------------------------------------- #


def test_parametros_vem_do_toml() -> None:
    assert PARAMS.populacao_min == 100_000
    assert PARAMS.ano_base_crescimento_populacao == 2024
    assert PARAMS.ano_base_crescimento_pib == 2019
    assert sum(PARAMS.pesos.values()) == pytest.approx(1.0)
    assert PARAMS.versao_criterios == "academias-v1"


def test_peso_de_criterio_que_nao_existe_falha() -> None:
    config = carregar_ranking()
    config["pesos"] = {**config["pesos"], "concorrencia": 0.0}
    with pytest.raises(ValueError, match="criterios"):
        gold.ParametrosGold.do_config(config)


# --------------------------------------------------------------------------- #
# Calculos basicos
# --------------------------------------------------------------------------- #


def test_crescimento_anual_composto() -> None:
    # 100 -> 121 em 2 anos = 10% ao ano.
    assert gold.crescimento_anual_pct(121, 100, 2) == pytest.approx(10.0)
    assert gold.crescimento_anual_pct(90, 100, 1) == pytest.approx(-10.0)


@pytest.mark.parametrize(
    ("final", "inicial", "anos"),
    [(None, 100.0, 2), (100.0, None, 2), (100.0, 100.0, 0), (-19_046.0, 266_331.0, 1)],
)
def test_crescimento_sem_base_valida_fica_nulo(
    final: float | None, inicial: float | None, anos: int
) -> None:
    # O ultimo caso e o PIB negativo de Guamare-RN em 2012 (spec 4.1, item 9).
    assert gold.crescimento_anual_pct(final, inicial, anos) is None


def test_meses() -> None:
    assert gold.somar_meses(date(2026, 1, 1), -12) == date(2025, 1, 1)
    assert gold.somar_meses(date(2026, 11, 1), 2) == date(2027, 1, 1)
    assert gold.listar_meses(date(2025, 11, 15), date(2026, 2, 1)) == [
        date(2025, 11, 1),
        date(2025, 12, 1),
        date(2026, 1, 1),
        date(2026, 2, 1),
    ]


@pytest.mark.parametrize(
    ("ano", "oficial"),
    [(2020, 4.52), (2021, 10.06), (2022, 5.79), (2023, 4.62), (2024, 4.83)],
)
def test_ipca_do_ano_bate_com_o_oficial(ano: int, oficial: float) -> None:
    fator = gold.fator_ipca(_ipca_da_amostra(), date(ano, 1, 1), date(ano, 12, 1))
    assert fator is not None
    assert (fator - 1) * 100 == pytest.approx(oficial, abs=0.01)


def test_fator_ipca_com_mes_faltando_fica_nulo() -> None:
    ipca = _ipca_da_amostra()
    del ipca[date(2023, 6, 1)]
    assert gold.fator_ipca(ipca, date(2023, 1, 1), date(2023, 12, 1)) is None


def test_denominador_do_pib_per_capita() -> None:
    anos_com_populacao = [2019, 2020, 2021, 2024, 2025, 2026]
    assert gold.ano_do_denominador(anos_com_populacao, 2021) == 2021  # mesmo ano
    assert gold.ano_do_denominador(anos_com_populacao, 2023) == 2024  # o posterior mais proximo
    assert gold.ano_do_denominador([2019, 2021], 2023) is None


@pytest.mark.parametrize(
    ("populacao", "porte"),
    [
        (49_999, "ate_50_mil"),
        (50_000, "50_a_100_mil"),
        (100_000, "100_a_500_mil"),
        (499_999, "100_a_500_mil"),
        (500_000, "acima_500_mil"),
    ],
)
def test_porte(populacao: int, porte: str) -> None:
    assert gold.classificar_porte(populacao) == porte


def test_percent_rank_igual_ao_do_postgres() -> None:
    # select percent_rank() over (order by v) com v = 10, 20, 20, 40 -> 0, 1/3, 1/3, 1
    assert gold.percent_rank([20, 10, 40, 20]) == pytest.approx([1 / 3, 0, 1, 1 / 3])
    assert gold.percent_rank([7.0]) == [0.0]
    assert gold.percent_rank([]) == []


def test_arredonda_meio_para_cima() -> None:
    assert gold.arredondar(78.25, 1) == Decimal("78.3")
    assert gold.arredondar(78.24, 1) == Decimal("78.2")


# --------------------------------------------------------------------------- #
# gold.indicadores_municipio
# --------------------------------------------------------------------------- #


def _fatos_completos() -> dict[int, dict[str, dict[int, gold.Medida]]]:
    """As amostras mais os anos-base que elas nao trazem (populacao 2024 e PIB 2019)."""
    fatos = _fatos_da_amostra()
    extras = {
        1100015: (22_000.0, 800_000.0),
        1100023: (100_000.0, 3_000_000.0),
        1100031: (5_700.0, 250_000.0),
    }
    for id_municipio, (pop_2024, pib_2019) in extras.items():
        fatos[id_municipio]["populacao"][2024] = gold.Medida(pop_2024, 5)
        fatos[id_municipio]["pib"][2019] = gold.Medida(pib_2019, 6)
    return fatos


def _indicadores(
    fatos: dict[int, dict[str, dict[int, gold.Medida]]] | None = None,
    params: gold.ParametrosGold = PARAMS,
) -> dict[int, gold.IndicadorMunicipio]:
    linhas = gold.calcular_indicadores(
        MUNICIPIOS, fatos or _fatos_completos(), _ipca_da_amostra(), params
    )
    return {i.id_municipio: i for i in linhas}


def test_indicadores_de_ariquemes() -> None:
    ariquemes = _indicadores()[1100023]

    assert (ariquemes.ano_populacao, ariquemes.populacao) == (2026, 109_731)
    assert (ariquemes.ano_pib, ariquemes.pib_mil_reais) == (2023, 4_383_815)
    # Sem populacao de 2023, o denominador e a de 2024 (spec 4.2, item 3).
    assert ariquemes.ano_populacao_per_capita == 2024
    assert ariquemes.pib_per_capita_reais == pytest.approx(4_383_815 * 1000 / 100_000)
    # 100.000 (2024) -> 109.731 (2026): 4,75% ao ano.
    assert ariquemes.crescimento_pop_aa_pct == pytest.approx(((109_731 / 100_000) ** 0.5 - 1) * 100)
    assert ariquemes.area_km2 == pytest.approx(4426.571)
    assert ariquemes.densidade_hab_km2 == pytest.approx(109_731 / 4426.571)
    assert ariquemes.porte == "100_a_500_mil"
    assert ariquemes.eh_elegivel
    assert (ariquemes.id_resposta_populacao, ariquemes.id_resposta_pib) == (10, 10)


def test_crescimento_real_do_pib_desconta_o_ipca() -> None:
    ariquemes = _indicadores()[1100023]
    fator = gold.fator_ipca(_ipca_da_amostra(), date(2020, 1, 1), date(2023, 12, 1))
    assert fator is not None
    esperado = (((4_383_815 / 3_000_000) / fator) ** (1 / 4) - 1) * 100
    assert ariquemes.crescimento_pib_real_aa_pct == pytest.approx(esperado)
    # O real e menor que o nominal, porque houve inflacao no periodo.
    nominal = gold.crescimento_anual_pct(4_383_815, 3_000_000, 4)
    assert nominal is not None and esperado < nominal


def test_media_da_uf_e_soma_do_pib_sobre_soma_da_populacao() -> None:
    indicadores = _indicadores()
    media = (1_046_343 + 4_383_815 + 300_832) * 1000 / (22_000 + 100_000 + 5_700)
    medias = [i.pib_per_capita_media_uf_reais for i in indicadores.values()]
    assert medias == [pytest.approx(media)] * 3
    # Ariquemes: 43.838 < 44.878 (media de RO nas 3 amostras); Cabixi: 52.778.
    assert indicadores[1100023].pib_per_capita_acima_media_uf is False
    assert indicadores[1100031].pib_per_capita_acima_media_uf is True


def test_abaixo_de_100_mil_nao_e_elegivel() -> None:
    indicadores = _indicadores()
    assert not indicadores[1100015].eh_elegivel  # 22.724 habitantes
    assert indicadores[1100015].porte == "ate_50_mil"


def test_sem_algum_indicador_nao_e_elegivel() -> None:
    fatos = _fatos_completos()
    del fatos[1100023]["area_km2"]  # sem area nao ha densidade
    ariquemes = _indicadores(fatos)[1100023]
    assert ariquemes.densidade_hab_km2 is None
    assert not ariquemes.eh_elegivel


def test_pib_negativo_nao_quebra_a_gold() -> None:
    fatos = _fatos_completos()
    fatos[1100023]["pib"][2023] = gold.Medida(-19_046.0, 7)
    ariquemes = _indicadores(fatos)[1100023]
    assert ariquemes.pib_per_capita_reais is not None and ariquemes.pib_per_capita_reais < 0
    assert ariquemes.crescimento_pib_real_aa_pct is None
    assert not ariquemes.eh_elegivel


def test_municipio_sem_fatos_entra_com_nulos() -> None:
    novo = gold.Municipio(5101837, "Boa Esperança do Norte", "MT", "Mato Grosso", "Centro-Oeste")
    [linha] = gold.calcular_indicadores([novo], {}, {}, PARAMS)
    assert linha.populacao is None and linha.porte is None and not linha.eh_elegivel


# --------------------------------------------------------------------------- #
# gold.ranking_expansao
# --------------------------------------------------------------------------- #


def _indicador(id_municipio: int, uf: str, regiao: str, **valores: Any) -> gold.IndicadorMunicipio:
    base = _indicadores()[1100023]
    return replace(
        base,
        id_municipio=id_municipio,
        nome_municipio=f"M{id_municipio}",
        sigla_uf=uf,
        nome_regiao=regiao,
        **valores,
    )


def test_ranking_com_notas_e_posicoes() -> None:
    a = _indicador(1, "SP", "Sudeste", pib_per_capita_reais=90_000.0, populacao=900_000)
    b = _indicador(2, "SP", "Sudeste", pib_per_capita_reais=50_000.0, populacao=300_000)
    c = _indicador(3, "BA", "Nordeste", pib_per_capita_reais=20_000.0, populacao=150_000)
    fora = replace(c, id_municipio=4, eh_elegivel=False)

    ranking = gold.calcular_ranking([b, fora, c, a], PARAMS)

    assert [r.id_municipio for r in ranking] == [1, 2, 3]
    assert [r.posicao_uf for r in ranking] == [1, 2, 1]
    assert [r.posicao_regiao for r in ranking] == [1, 2, 1]
    # Os outros 3 criterios empatam (mesmo valor nos 3) e valem 0.
    primeiro = ranking[0]
    assert (primeiro.nota_poder_compra, primeiro.nota_mercado) == (Decimal("100.0"),) * 2
    assert primeiro.nota_densidade == Decimal("0.0")
    assert primeiro.nota_final == Decimal("60.0")  # 0,35 x 100 + 0,25 x 100
    assert ranking[1].nota_final == Decimal("30.0")  # 0,35 x 50 + 0,25 x 50
    assert {r.versao_criterios for r in ranking} == {"academias-v1"}


def test_empate_na_nota_final_vence_a_mais_populosa() -> None:
    a = _indicador(1, "SP", "Sudeste", populacao=200_000)
    b = _indicador(2, "RJ", "Sudeste", populacao=800_000)
    ranking = gold.calcular_ranking([a, b], PARAMS)
    # Populacao e criterio: b tem nota de mercado maior. Para testar so o desempate,
    # todos os criterios precisam empatar.
    assert ranking[0].id_municipio == 2

    iguais = [_indicador(i, "SP", "Sudeste") for i in (7, 5)]
    iguais[1] = replace(iguais[1], populacao=iguais[0].populacao)
    assert [r.id_municipio for r in gold.calcular_ranking(iguais, PARAMS)] == [5, 7]


def test_ranking_sem_elegiveis_fica_vazio() -> None:
    assert (
        gold.calcular_ranking([replace(_indicadores()[1100023], eh_elegivel=False)], PARAMS) == []
    )


# --------------------------------------------------------------------------- #
# gold.contexto_macro
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("testes", "sinal"),
    [
        ((True, True, True), "favoravel"),
        ((True, False, True), "neutro"),
        ((False, True, False), "cautela"),
        ((False, False, False), "cautela"),
        ((True, None, True), None),
    ],
)
def test_sinal_do_momento(testes: tuple[bool | None, ...], sinal: str | None) -> None:
    assert gold.classificar_momento(testes) == sinal


def _diario(inicio: date, fim: date, valor: float) -> dict[date, float]:
    return {
        d: valor
        for d in (date.fromordinal(o) for o in range(inicio.toordinal(), fim.toordinal() + 1))
    }


def test_contexto_macro_de_dez_2023() -> None:
    selic = {**_diario(date(2022, 12, 1), date(2022, 12, 31), 13.75)}
    selic.update(_diario(date(2023, 12, 1), date(2023, 12, 31), 11.75))
    cambio = {**_diario(date(2022, 12, 1), date(2022, 12, 31), 5.0)}
    cambio.update({date(2023, 12, 1): 5.0, date(2023, 12, 29): 5.4})

    linhas = gold.calcular_contexto_macro(
        selic, cambio, _ipca_da_amostra(), PARAMS, hoje=date(2026, 11, 30)
    )
    por_mes = {linha.mes: linha for linha in linhas}
    dez = por_mes[date(2023, 12, 1)]

    assert dez.selic_meta_fim_mes_pct == 11.75
    assert dez.var_selic_12m_pp == pytest.approx(-2.0)
    assert dez.teste_juros_ok is True
    assert dez.ipca_12m_pct == pytest.approx(4.62, abs=0.01)
    assert dez.teste_inflacao_ok is False  # 4,62% > teto de 4,5%
    assert (dez.cambio_medio_mes, dez.cambio_fim_mes) == (pytest.approx(5.2), 5.4)
    assert dez.var_cambio_12m_pct == pytest.approx(4.0)
    assert dez.teste_cambio_ok is True
    assert dez.sinal_momento == "neutro"
    assert dez.eh_mes_completo


def test_contexto_macro_vai_de_jan_2020_ao_mes_corrente() -> None:
    linhas = gold.calcular_contexto_macro({}, {}, _ipca_da_amostra(), PARAMS, date(2026, 11, 30))
    assert linhas[0].mes == date(2020, 1, 1)
    assert linhas[-1].mes == date(2026, 11, 1)
    assert len(linhas) == 83
    assert not linhas[-1].eh_mes_completo
    # Sem 12 meses de IPCA antes, o acumulado de nov/2020 ainda e nulo.
    assert linhas[10].ipca_12m_pct is None and linhas[11].ipca_12m_pct is not None
    # Sem Selic e dolar, o sinal fica nulo em vez de inventar um teste.
    assert {linha.sinal_momento for linha in linhas} == {None}
