"""Carga incremental (spec 5) com a API falsa: so busca o que o banco ainda nao tem."""

from collections import Counter
from datetime import date

import pytest

from src.ingestao import bcb, http
from src.ingestao.incremental import EstadoBanco, coletar_novidades
from src.ingestao.tipos import RespostaColetada
from tests.apoio import ApiFalsa, ler_amostra, periodos_json

POP = ["2024", "2025", "2026"]
PIB = ["2022", "2023"]
IPCA = [f"2026{m:02d}" for m in range(1, 11)]  # 202601 a 202610


def rota(url: str, q: dict[str, str]) -> bytes | int:
    if url.endswith("/agregados/6579/periodos"):
        return periodos_json(POP)
    if url.endswith("/agregados/5938/periodos"):
        return periodos_json(PIB)
    if url.endswith("/agregados/7060/periodos"):
        return periodos_json(IPCA)
    for trecho, amostra in [
        ("/localidades/regioes", "ibge_regioes"),
        ("/localidades/estados", "ibge_estados"),
        ("/localidades/municipios", "ibge_municipios"),
        ("/agregados/6579/", "ibge_populacao_2026"),
        ("/agregados/5938/", "ibge_pib_2023"),
        ("/agregados/7060/", "ibge_ipca_mensal"),
        ("sgs.432", "bcb_selic_meta"),
        ("sgs.10813", "bcb_cambio_dolar"),
    ]:
        if trecho in url:
            return ler_amostra(amostra)
    return 404


def _tipos(respostas: list[RespostaColetada]) -> Counter[tuple[str, object]]:
    return Counter(
        (r.fonte, r.parametros.get("agregado") or r.parametros.get("codigo") or r.endpoint)
        for r in respostas
    )


ESTADO_EM_DIA = EstadoBanco(
    periodos_na_bronze={
        6579: frozenset(POP),
        5938: frozenset(PIB),
        4714: frozenset({"2022"}),
        7060: frozenset({"202601-202610"}),
    },
    ultima_data_bcb={432: date(2026, 11, 30), 10813: date(2026, 11, 30)},
)


def test_sem_novidade_so_busca_as_localidades() -> None:
    api = ApiFalsa(rota)
    respostas = list(coletar_novidades(ESTADO_EM_DIA, api, hoje=date(2026, 11, 30)))
    assert [r.endpoint for r in respostas] == [
        "/v1/localidades/regioes",
        "/v1/localidades/estados",
        "/v1/localidades/municipios",
    ]
    # Nao chamou o BCB nem a area; consultou os /periodos para comparar.
    assert not any("sgs." in url or "/4714/" in url for url, _ in api.chamadas)


def test_busca_so_o_ano_novo_do_ibge() -> None:
    estado = EstadoBanco(
        periodos_na_bronze={**ESTADO_EM_DIA.periodos_na_bronze, 6579: frozenset(POP[:-1])},
        ultima_data_bcb=ESTADO_EM_DIA.ultima_data_bcb,
    )
    respostas = list(coletar_novidades(estado, ApiFalsa(rota), hoje=date(2026, 11, 30)))
    [populacao] = [r for r in respostas if r.parametros.get("agregado") == 6579]
    assert populacao.parametros["periodo"] == "2026"
    assert _tipos(respostas)[("IBGE", 5938)] == 0


def test_mes_novo_do_ipca_busca_o_ano_de_novo() -> None:
    estado = EstadoBanco(
        periodos_na_bronze={**ESTADO_EM_DIA.periodos_na_bronze, 7060: frozenset({"202601-202609"})},
        ultima_data_bcb=ESTADO_EM_DIA.ultima_data_bcb,
    )
    respostas = list(coletar_novidades(estado, ApiFalsa(rota), hoje=date(2026, 11, 30)))
    assert [r.parametros["periodo"] for r in respostas if r.parametros.get("agregado") == 7060] == [
        "202601-202610"
    ]


def test_bcb_busca_do_dia_seguinte_ate_hoje() -> None:
    estado = EstadoBanco(
        periodos_na_bronze=ESTADO_EM_DIA.periodos_na_bronze,
        ultima_data_bcb={432: date(2026, 11, 23), 10813: date(2026, 11, 20)},
    )
    api = ApiFalsa(rota)
    respostas = list(coletar_novidades(estado, api, hoje=date(2026, 11, 30)))
    bcb_respostas = [r for r in respostas if r.fonte == "BCB"]
    assert [(r.parametros["codigo"], r.parametros["dataInicial"]) for r in bcb_respostas] == [
        (432, "24/11/2026"),
        (10813, "21/11/2026"),
    ]
    assert {r.parametros["dataFinal"] for r in bcb_respostas} == {"30/11/2026"}


def test_serie_que_nao_existe_na_silver_vem_desde_2019() -> None:
    estado = EstadoBanco(ESTADO_EM_DIA.periodos_na_bronze, {432: None, 10813: date(2026, 11, 30)})
    respostas = list(coletar_novidades(estado, ApiFalsa(rota), hoje=date(2026, 11, 30)))
    assert _tipos(respostas)[("BCB", 432)] == 8  # 2019 a 2026, uma janela por ano


def _rota_fim_de_semana(url: str, q: dict[str, str]) -> bytes | int:
    # O SGS devolve 404 "Value(s) not found" quando a janela nao tem cotacao.
    return 404 if "sgs.10813" in url else rota(url, q)


def test_janela_sem_cotacao_do_dolar_nao_falha() -> None:
    estado = EstadoBanco(
        ESTADO_EM_DIA.periodos_na_bronze, {432: date(2026, 11, 30), 10813: date(2026, 11, 27)}
    )
    # Sexta 27/11 ja esta na silver; sabado e domingo nao tem cotacao.
    respostas = list(
        coletar_novidades(estado, ApiFalsa(_rota_fim_de_semana), hoje=date(2026, 11, 29))
    )
    assert _tipos(respostas)[("BCB", 10813)] == 0


def test_na_carga_completa_o_404_do_bcb_continua_falhando() -> None:
    with pytest.raises(http.ErroHttp):
        list(
            bcb.coletar_serie(
                10813, date(2026, 11, 28), date(2026, 11, 29), ApiFalsa(_rota_fim_de_semana)
            )
        )


def test_outro_erro_do_bcb_no_incremental_falha() -> None:
    estado = EstadoBanco(
        ESTADO_EM_DIA.periodos_na_bronze, {432: date(2026, 11, 20), 10813: date(2026, 11, 30)}
    )

    def rota_quebrada(url: str, q: dict[str, str]) -> bytes | int:
        return 406 if "sgs.432" in url else rota(url, q)

    with pytest.raises(http.ErroHttp):
        list(coletar_novidades(estado, ApiFalsa(rota_quebrada), hoje=date(2026, 11, 30)))
