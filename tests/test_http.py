"""Cliente HTTP: retentativa, timeout e erros, com as amostras como resposta."""

import json

import pytest
import requests

from src.ingestao import http
from tests.apoio import AMOSTRAS, SessaoFalsa, criar_resposta, ler_amostra

OK = criar_resposta(200, b"[]")


def _buscar(sessao: SessaoFalsa, esperas: list[float]) -> http.RespostaHttp:
    return http.buscar("https://api.teste/x", {"a": "1"}, sessao=sessao, dormir=esperas.append)


@pytest.mark.parametrize("nome", AMOSTRAS)
def test_devolve_corpo_intacto_e_json_de_cada_amostra(nome: str) -> None:
    corpo = ler_amostra(nome)
    sessao = SessaoFalsa([criar_resposta(200, corpo)])
    esperas: list[float] = []

    resp = _buscar(sessao, esperas)

    assert resp.corpo == corpo
    assert resp.dados == json.loads(corpo)
    assert resp.status_http == 200
    assert esperas == []


def test_envia_parametros_e_timeout_de_120s() -> None:
    sessao = SessaoFalsa([OK])
    _buscar(sessao, [])
    assert sessao.chamadas == [{"url": "https://api.teste/x", "params": {"a": "1"}, "timeout": 120}]


@pytest.mark.parametrize("status", [429, 500, 502, 503])
def test_retenta_429_e_5xx(status: int) -> None:
    sessao = SessaoFalsa([criar_resposta(status, b"erro"), OK])
    esperas: list[float] = []

    resp = _buscar(sessao, esperas)

    assert resp.status_http == 200
    assert esperas == [2]


@pytest.mark.parametrize("excecao", [requests.Timeout("lento"), requests.ConnectionError("caiu")])
def test_retenta_timeout_e_erro_de_conexao(excecao: Exception) -> None:
    sessao = SessaoFalsa([excecao, OK])
    esperas: list[float] = []
    assert _buscar(sessao, esperas).status_http == 200
    assert esperas == [2]


def test_desiste_depois_de_3_retentativas_com_espera_2_4_8() -> None:
    sessao = SessaoFalsa([criar_resposta(502, b"bad gateway") for _ in range(4)])
    esperas: list[float] = []

    with pytest.raises(http.ErroHttp) as erro:
        _buscar(sessao, esperas)

    assert erro.value.status_http == 502
    assert len(sessao.chamadas) == 4
    assert esperas == [2, 4, 8]


def test_erro_de_rede_persistente_guarda_a_causa() -> None:
    sessao = SessaoFalsa([requests.ConnectionError("caiu") for _ in range(4)])
    with pytest.raises(http.ErroHttp) as erro:
        _buscar(sessao, [])
    assert erro.value.status_http is None
    assert isinstance(erro.value.__cause__, requests.ConnectionError)


@pytest.mark.parametrize("status", [400, 404, 406])
def test_outro_4xx_falha_na_hora(status: int) -> None:
    corpo_406 = b'{"error": "O sistema aceita uma janela de consulta de, no maximo, 10 anos"}'
    sessao = SessaoFalsa([criar_resposta(status, corpo_406)])
    esperas: list[float] = []

    with pytest.raises(http.ErroHttp) as erro:
        _buscar(sessao, esperas)

    assert erro.value.status_http == status
    assert len(sessao.chamadas) == 1
    assert esperas == []


def test_304_sem_corpo_nao_passa_como_sucesso() -> None:
    sessao = SessaoFalsa([criar_resposta(304, b"")])
    with pytest.raises(http.ErroHttp):
        _buscar(sessao, [])


def test_200_que_nao_e_json_falha() -> None:
    sessao = SessaoFalsa([criar_resposta(200, b"<html>manutencao</html>")])
    with pytest.raises(http.ErroHttp, match="nao e JSON"):
        _buscar(sessao, [])
