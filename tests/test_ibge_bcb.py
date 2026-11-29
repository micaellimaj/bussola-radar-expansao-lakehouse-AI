"""Lotes do IBGE e janelas do BCB, com a API falsa respondendo as amostras."""

from datetime import date

import pytest

from src.ingestao import bcb, http, ibge
from tests.apoio import ApiFalsa, ler_amostra

UFS_AMOSTRA = [11, 12, 13]


def test_localidades_sao_3_chamadas_sem_parametros() -> None:
    api = ApiFalsa(lambda url, q: ler_amostra("ibge_regioes"))
    respostas = list(ibge.coletar_localidades(api))
    assert [r.endpoint for r in respostas] == [
        ibge.ENDPOINT_REGIOES,
        ibge.ENDPOINT_ESTADOS,
        ibge.ENDPOINT_MUNICIPIOS,
    ]
    assert all(r.fonte == "IBGE" and r.parametros == {} for r in respostas)


def test_ids_uf_vem_da_resposta_de_estados() -> None:
    assert ibge.ids_uf_do_payload(ler_amostra("ibge_estados")) == UFS_AMOSTRA


def test_agregado_um_lote_por_ano_com_todos_os_municipios() -> None:
    corpo = ler_amostra("ibge_populacao_2026")
    api = ApiFalsa(lambda url, q: corpo)

    respostas = list(
        ibge.coletar_agregado_municipal(6579, 9324, ["2025", "2026"], UFS_AMOSTRA, api)
    )

    assert len(respostas) == 2
    assert respostas[1].parametros == {
        "agregado": 6579,
        "periodo": "2026",
        "variavel": 9324,
        "localidades": "N6[all]",
    }
    assert respostas[1].endpoint == ibge.ENDPOINT_AGREGADO
    assert api.chamadas[1][0].endswith("/v3/agregados/6579/periodos/2026/variaveis/9324")
    assert respostas[1].corpo == corpo


def test_agregado_com_5xx_divide_por_uf() -> None:
    corpo = ler_amostra("ibge_pib_2023")
    api = ApiFalsa(lambda url, q: 500 if q["localidades"] == "N6[all]" else corpo)

    respostas = list(ibge.coletar_agregado_municipal(5938, 37, ["2023"], UFS_AMOSTRA, api))

    assert [r.parametros["localidades"] for r in respostas] == [
        "N6[N3[11]]",
        "N6[N3[12]]",
        "N6[N3[13]]",
    ]


def test_agregado_com_4xx_nao_divide() -> None:
    api = ApiFalsa(lambda url, q: 400)
    with pytest.raises(http.ErroHttp):
        list(ibge.coletar_agregado_municipal(5938, 37, ["2023"], UFS_AMOSTRA, api))
    assert len(api.chamadas) == 1


def test_janelas_do_ipca_uma_por_ano_a_partir_de_2020() -> None:
    meses = [f"{a}{m:02d}" for a in (2019, 2020, 2021) for m in range(1, 13)] + [
        f"2026{m:02d}" for m in range(1, 11)
    ]
    assert ibge.janelas_ipca(meses) == ["202001-202012", "202101-202112", "202601-202610"]


def test_ipca_pede_o_brasil() -> None:
    api = ApiFalsa(lambda url, q: ler_amostra("ibge_ipca_mensal"))
    [resposta] = list(ibge.coletar_ipca(["202001-202012"], api))
    assert resposta.parametros["localidades"] == "N1[all]"
    assert "/periodos/202001-202012/variaveis/63" in api.chamadas[0][0]


def test_bcb_janelas_de_ano_civil_ate_hoje() -> None:
    janelas = bcb.janelas_anuais(date(2019, 1, 1), date(2026, 11, 29))
    assert len(janelas) == 8
    assert janelas[0] == (date(2019, 1, 1), date(2019, 12, 31))
    assert janelas[-1] == (date(2026, 1, 1), date(2026, 11, 29))


def test_bcb_sempre_envia_as_duas_datas() -> None:
    api = ApiFalsa(lambda url, q: ler_amostra("bcb_selic_meta"))

    respostas = list(bcb.coletar_serie(432, date(2025, 1, 1), date(2025, 12, 31), api))

    assert len(respostas) == 1
    assert respostas[0].parametros == {
        "codigo": 432,
        "formato": "json",
        "dataInicial": "01/01/2025",
        "dataFinal": "31/12/2025",
    }
    assert api.chamadas[0][0].endswith("/dados/serie/bcdata.sgs.432/dados")


def test_bcb_502_persistente_divide_a_janela_ao_meio() -> None:
    corpo = ler_amostra("bcb_cambio_dolar")

    def rota(url: str, q: dict[str, str]) -> bytes | int:
        return 502 if q["dataInicial"] == "01/01/2025" and q["dataFinal"] == "31/12/2025" else corpo

    respostas = list(bcb.coletar_serie(10813, date(2025, 1, 1), date(2025, 12, 31), ApiFalsa(rota)))

    assert [(r.parametros["dataInicial"], r.parametros["dataFinal"]) for r in respostas] == [
        ("01/01/2025", "02/07/2025"),
        ("03/07/2025", "31/12/2025"),
    ]


def test_bcb_406_nao_divide() -> None:
    api = ApiFalsa(lambda url, q: 406)
    with pytest.raises(http.ErroHttp):
        list(bcb.coletar_serie(432, date(2025, 1, 1), date(2025, 12, 31), api))
    assert len(api.chamadas) == 1
