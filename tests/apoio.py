"""Apoio aos testes: amostras reais da Etapa 2 e uma API falsa, sem rede."""

from __future__ import annotations

import json
from collections.abc import Callable, Mapping
from pathlib import Path
from typing import Any
from urllib.parse import urlencode

import requests

from src.ingestao.http import ErroHttp, RespostaHttp

DIR_AMOSTRAS = Path(__file__).resolve().parent.parent / "docs" / "exploracao" / "amostras"
AMOSTRAS = sorted(p.stem for p in DIR_AMOSTRAS.glob("*.json"))


def ler_amostra(nome: str) -> bytes:
    return (DIR_AMOSTRAS / f"{nome}.json").read_bytes()


def criar_resposta(
    status: int, corpo: bytes, url: str = "https://api.teste/x"
) -> requests.Response:
    resp = requests.Response()
    resp.status_code = status
    resp._content = corpo
    resp.url = url
    resp.encoding = "utf-8"
    return resp


class SessaoFalsa:
    """Devolve as respostas (ou levanta as excecoes) do roteiro, na ordem."""

    def __init__(self, roteiro: list[requests.Response | Exception]) -> None:
        self.roteiro = list(roteiro)
        self.chamadas: list[dict[str, Any]] = []

    def get(
        self,
        url: str,
        *,
        params: Mapping[str, str] | None,
        timeout: float,
        headers: Mapping[str, str],
    ) -> requests.Response:
        self.chamadas.append({"url": url, "params": dict(params or {}), "timeout": timeout})
        item = self.roteiro.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


class ApiFalsa:
    """Buscador falso: escolhe a amostra pela URL e registra cada chamada."""

    def __init__(self, rota: Callable[[str, dict[str, str]], bytes | int]) -> None:
        self.rota = rota
        self.chamadas: list[tuple[str, dict[str, str]]] = []

    def __call__(self, url: str, params: Mapping[str, str] | None) -> RespostaHttp:
        query = dict(params or {})
        self.chamadas.append((url, query))
        url_completa = f"{url}?{urlencode(query)}" if query else url
        resultado = self.rota(url, query)
        if isinstance(resultado, int):
            raise ErroHttp(f"HTTP {resultado}", url_completa, resultado)
        return RespostaHttp(url_completa, 200, resultado, json.loads(resultado), 0.01)


def periodos_json(ids: list[str]) -> bytes:
    return json.dumps([{"id": i, "literals": [i]} for i in ids]).encode()
