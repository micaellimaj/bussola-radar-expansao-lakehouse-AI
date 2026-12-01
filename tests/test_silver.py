"""Regras bronze -> silver (spec 4.1) com as amostras da Etapa 2, sem banco."""

import json
from datetime import UTC, date, datetime
from decimal import Decimal
from typing import Any

import pytest

from src.transformacao import silver
from tests.apoio import ler_amostra


def _amostra(nome: str) -> Any:
    return json.loads(ler_amostra(nome))


# --------------------------------------------------------------------------- #
# Conversoes
# --------------------------------------------------------------------------- #


@pytest.mark.parametrize(
    ("texto", "esperado"),
    [("22724", Decimal("22724")), ("13.75", Decimal("13.75")), ("-0.31", Decimal("-0.31"))],
)
def test_texto_vira_numero(texto: str, esperado: Decimal) -> None:
    assert silver.converter_valor(texto) == esperado


@pytest.mark.parametrize("simbolo", ["...", "..", "-", "X"])
def test_simbolos_do_ibge_viram_nulo(simbolo: str) -> None:
    assert silver.converter_valor(simbolo) is None


@pytest.mark.parametrize("texto", ["abc", "", "NaN", "1,5"])
def test_texto_que_nao_e_numero_falha(texto: str) -> None:
    with pytest.raises(silver.ErroConversao):
        silver.converter_valor(texto)


def test_data_do_bcb() -> None:
    assert silver.converter_data_bcb("24/11/2026") == date(2026, 11, 24)
    with pytest.raises(silver.ErroConversao):
        silver.converter_data_bcb("2026-11-24")


@pytest.mark.parametrize(
    ("periodo", "esperado"),
    [("2026", date(2026, 1, 1)), ("202610", date(2026, 10, 1))],
)
def test_periodo_do_ibge(periodo: str, esperado: date) -> None:
    assert silver.converter_periodo_ibge(periodo) == esperado


@pytest.mark.parametrize("periodo", ["26", "202613", "20261", "abcd"])
def test_periodo_invalido_falha(periodo: str) -> None:
    with pytest.raises(silver.ErroConversao):
        silver.converter_periodo_ibge(periodo)


# --------------------------------------------------------------------------- #
# Achatamento com as amostras
# --------------------------------------------------------------------------- #


def test_regioes_e_ufs() -> None:
    regioes = list(silver.linhas_regiao(_amostra("ibge_regioes")))
    assert (1, "N", "Norte") in regioes and len(regioes) == 5
    assert list(silver.linhas_uf(_amostra("ibge_estados")))[0] == (11, "RO", "Rondônia", 1)


def test_municipio_tira_a_uf_da_regiao_intermediaria() -> None:
    [primeira, *_] = list(silver.linhas_municipio(_amostra("ibge_municipios"), 18))
    assert primeira == (
        1100015,
        "Alta Floresta D'Oeste",
        11,
        110005,
        "Cacoal",
        1102,
        "Ji-Paraná",
        18,
    )


def test_municipio_com_microrregiao_nula_entra() -> None:
    payload = _amostra("ibge_municipios")[:1]
    payload[0]["microrregiao"] = None  # como Boa Esperanca do Norte-MT, criado em 2025
    assert len(list(silver.linhas_municipio(payload, 1))) == 1


def test_municipio_com_uf_incoerente_falha() -> None:
    payload = _amostra("ibge_municipios")[:1]
    payload[0]["id"] = 3500105  # codigo de SP com a cadeia de RO
    with pytest.raises(silver.ErroConversao):
        list(silver.linhas_municipio(payload, 1))


def test_populacao_vira_formato_longo() -> None:
    linhas = list(silver.linhas_fato_municipal(_amostra("ibge_populacao_2026"), 6579, 9324, 40))
    assert len(linhas) == 3
    assert linhas[0] == (
        1100015,
        2026,
        date(2026, 1, 1),
        "populacao",
        Decimal("22724"),
        "pessoas",
        6579,
        9324,
        40,
    )


def test_pib_e_area_com_unidade_certa() -> None:
    pib = list(silver.linhas_fato_municipal(_amostra("ibge_pib_2023"), 5938, 37, 62))
    area = list(
        silver.linhas_fato_municipal(_amostra("ibge_area_territorial_2022"), 4714, 6318, 63)
    )
    assert {(x[3], x[5], x[1]) for x in pib} == {("pib", "mil_reais", 2023)}
    assert {(x[3], x[5], x[1]) for x in area} == {("area_km2", "km2", 2022)}
    # A area vem com 3 casas decimais; a coluna e numeric(20,3).
    assert area[0][4] == Decimal("7067.127")


def test_valor_ausente_fica_como_linha_nula() -> None:
    payload = _amostra("ibge_populacao_2026")
    payload[0]["resultados"][0]["series"][0]["serie"]["2026"] = "..."
    linhas = list(silver.linhas_fato_municipal(payload, 6579, 9324, 1))
    assert len(linhas) == 3
    assert linhas[0][4] is None


def test_ipca_mensal_no_primeiro_dia_do_mes() -> None:
    linhas = list(silver.linhas_ipca(_amostra("ibge_ipca_mensal"), 64))
    assert linhas[0] == (
        date(2020, 1, 1),
        "ipca_mensal",
        Decimal("0.21"),
        "pct_mes",
        "IBGE",
        "7060/63",
        64,
    )
    assert any(x[2] < 0 for x in linhas)  # deflacao (ex.: 04/2020) continua negativa


def test_bcb_descarta_datas_depois_da_ingestao() -> None:
    payload = _amostra("bcb_selic_meta")  # 24/11/2025 a 28/11/2025
    linhas = list(silver.linhas_bcb(payload, 432, 71, data_limite=date(2025, 11, 26)))
    assert [x[0] for x in linhas] == [date(2025, 11, 24), date(2025, 11, 25), date(2025, 11, 26)]
    assert linhas[0][1:] == ("selic_meta", Decimal("15.00"), "pct_aa", "BCB", "432", 71)


def test_dolar() -> None:
    [primeira, *_] = list(
        silver.linhas_bcb(_amostra("bcb_cambio_dolar"), 10813, 79, data_limite=date(2030, 1, 1))
    )
    assert primeira[1:4] == ("cambio_dolar", primeira[2], "reais_por_dolar")
    assert isinstance(primeira[2], Decimal)


def test_data_limite_usa_o_dia_de_brasilia() -> None:
    # 29/11 as 23h10 UTC ainda e 29/11 em Brasilia (20h10).
    ingerido = datetime(2026, 11, 29, 23, 10, tzinfo=UTC)
    assert ingerido.astimezone(silver.FUSO_BRASILIA).date() == date(2026, 11, 29)
    # 30/11 as 01h UTC ainda e 29/11 em Brasilia.
    ingerido = datetime(2026, 11, 30, 1, 0, tzinfo=UTC)
    assert ingerido.astimezone(silver.FUSO_BRASILIA).date() == date(2026, 11, 29)


# --------------------------------------------------------------------------- #
# Calendario e deduplicacao
# --------------------------------------------------------------------------- #


def test_calendario_2001_a_2030() -> None:
    linhas = silver.gerar_calendario()
    assert len(linhas) == (date(2030, 12, 31) - date(2001, 1, 1)).days + 1
    por_data = {x[0]: x for x in linhas}
    # 29/11/2026 e um domingo.
    assert por_data[date(2026, 11, 29)] == (
        date(2026, 11, 29),
        2026,
        4,
        11,
        202611,
        "novembro",
        7,
        False,
    )
    assert por_data[date(2026, 11, 30)][6:] == (1, True)


def test_deduplicar_fica_com_a_resposta_mais_nova() -> None:
    linhas = [
        (1100015, 2026, "populacao", Decimal("1"), 10),
        (1100015, 2026, "populacao", Decimal("2"), 30),
        (1100015, 2026, "populacao", Decimal("3"), 20),
        (1100023, 2026, "populacao", Decimal("9"), 10),
    ]
    resultado = silver.deduplicar(linhas, [0, 1, 2], 4)
    assert sorted(resultado) == [
        (1100015, 2026, "populacao", Decimal("2"), 30),
        (1100023, 2026, "populacao", Decimal("9"), 10),
    ]


# --------------------------------------------------------------------------- #
# Destinos: cada resposta da bronze vai para a tabela certa
# --------------------------------------------------------------------------- #


def _resposta(fonte: str, endpoint: str, **parametros: Any) -> silver.RespostaBronze:
    return silver.RespostaBronze(1, fonte, endpoint, parametros, datetime.now(UTC))


@pytest.mark.parametrize(
    ("resposta", "tabela"),
    [
        (_resposta("IBGE", "/v1/localidades/regioes"), "dim_regiao"),
        (_resposta("IBGE", "/v1/localidades/estados"), "dim_uf"),
        (_resposta("IBGE", "/v1/localidades/municipios"), "dim_municipio"),
        (
            _resposta("IBGE", silver.ibge.ENDPOINT_AGREGADO, agregado=6579),
            "fato_indicador_municipal",
        ),
        (
            _resposta("IBGE", silver.ibge.ENDPOINT_AGREGADO, agregado=5938),
            "fato_indicador_municipal",
        ),
        (
            _resposta("IBGE", silver.ibge.ENDPOINT_AGREGADO, agregado=4714),
            "fato_indicador_municipal",
        ),
        (_resposta("IBGE", silver.ibge.ENDPOINT_AGREGADO, agregado=7060), "fato_indicador_macro"),
        (_resposta("BCB", silver.bcb.ENDPOINT, codigo=432), "fato_indicador_macro"),
    ],
)
def test_cada_resposta_vai_para_uma_tabela(resposta: silver.RespostaBronze, tabela: str) -> None:
    assert [d.tabela for d in silver.DESTINOS if d.seleciona(resposta)] == [tabela]


def test_csv_do_copy_manda_nulo_como_campo_vazio() -> None:
    buffer = silver._para_csv([(1, None, Decimal("1.5"), date(2026, 1, 1), "D'Oeste, RO")])
    assert buffer.read() == '1,,1.5,2026-01-01,"D\'Oeste, RO"\r\n'
