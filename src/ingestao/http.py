"""GET com timeout e retentativa. Toda chamada HTTP do projeto passa por aqui.

Regras (spec.md secao 2.3):
- timeout de 120 s;
- 3 retentativas, com espera de 2, 4 e 8 s, para timeout, erro de conexao, 429 e 5xx;
- outro 4xx falha na hora, porque indica parametro errado.
"""

from __future__ import annotations

import json
import logging
import time
from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass
from typing import Any, Protocol

import requests

TIMEOUT_S = 120
ESPERAS_S: tuple[float, ...] = (2, 4, 8)
CABECALHOS: dict[str, str] = {
    "Accept": "application/json",
    # Sem isto o BCB ja devolveu 304 sem corpo no /ultimos/1.
    "Cache-Control": "no-cache",
    "User-Agent": "radar-expansao/0.1",
}

logger = logging.getLogger(__name__)


class ErroHttp(Exception):
    """Falha de uma chamada depois das retentativas. `status_http` e None em erro de rede."""

    def __init__(self, mensagem: str, url: str, status_http: int | None = None) -> None:
        super().__init__(mensagem)
        self.url = url
        self.status_http = status_http


@dataclass(frozen=True)
class RespostaHttp:
    url: str
    status_http: int
    corpo: bytes
    dados: Any
    segundos: float


class Sessao(Protocol):
    def get(
        self,
        url: str,
        *,
        params: Mapping[str, str] | None,
        timeout: float,
        headers: Mapping[str, str],
    ) -> requests.Response: ...


Buscador = Callable[[str, Mapping[str, str] | None], RespostaHttp]

_SESSAO_PADRAO = requests.Session()


def _eh_retentavel(status_http: int) -> bool:
    return status_http == 429 or status_http >= 500


def buscar(
    url: str,
    params: Mapping[str, str] | None = None,
    *,
    sessao: Sessao | None = None,
    esperas: Sequence[float] = ESPERAS_S,
    dormir: Callable[[float], None] = time.sleep,
    timeout: float = TIMEOUT_S,
) -> RespostaHttp:
    """Faz o GET e devolve o corpo e o JSON. Levanta ErroHttp se nao conseguir."""
    cliente: Sessao = sessao if sessao is not None else _SESSAO_PADRAO
    total = len(esperas) + 1
    ultimo_erro: ErroHttp | None = None

    for tentativa in range(1, total + 1):
        inicio = time.perf_counter()
        try:
            resp = cliente.get(url, params=params, timeout=timeout, headers=CABECALHOS)
        except (requests.Timeout, requests.ConnectionError) as err:
            ultimo_erro = ErroHttp(f"{type(err).__name__}: {err}", url)
            ultimo_erro.__cause__ = err
        else:
            segundos = round(time.perf_counter() - inicio, 2)
            url_final = resp.url or url
            if resp.status_code == 200:
                try:
                    dados = json.loads(resp.content)
                except ValueError as err:
                    raise ErroHttp("resposta nao e JSON", url_final, 200) from err
                logger.debug("GET %s -> 200 em %.2fs", url_final, segundos)
                return RespostaHttp(url_final, 200, resp.content, dados, segundos)

            erro = ErroHttp(
                f"HTTP {resp.status_code}: {resp.text[:300]}", url_final, resp.status_code
            )
            if not _eh_retentavel(resp.status_code):
                raise erro
            ultimo_erro = erro

        if tentativa < total:
            espera = esperas[tentativa - 1]
            logger.warning(
                "tentativa %d/%d falhou (%s); nova tentativa em %ss: %s",
                tentativa,
                total,
                ultimo_erro,
                espera,
                url,
            )
            dormir(espera)

    assert ultimo_erro is not None
    raise ultimo_erro
