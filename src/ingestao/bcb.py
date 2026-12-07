"""Coleta do Banco Central (SGS): series diarias em janelas de 1 ano civil (spec.md 2.2 e 2.3)."""

from __future__ import annotations

import logging
from collections.abc import Iterator
from datetime import date, timedelta

from src.ingestao import http
from src.ingestao.tipos import RespostaColetada

BCB_BASE = "https://api.bcb.gov.br"
FONTE = "BCB"
ENDPOINT = "/dados/serie/bcdata.sgs.{codigo}/dados"

SERIES: dict[str, int] = {"selic_meta": 432, "cambio_dolar": 10813}
# 2019 para que a variacao em 12 meses ja exista em janeiro de 2020.
ANO_INICIAL = 2019
# Abaixo disso a janela nao e mais dividida: o 502 persistente vira falha.
JANELA_MINIMA_DIAS = 31
FORMATO_DATA = "%d/%m/%Y"

logger = logging.getLogger(__name__)


def janelas_anuais(inicio: date, fim: date) -> list[tuple[date, date]]:
    """Divide [inicio, fim] em janelas que nunca passam de um ano civil."""
    janelas: list[tuple[date, date]] = []
    atual = inicio
    while atual <= fim:
        fim_ano = min(date(atual.year, 12, 31), fim)
        janelas.append((atual, fim_ano))
        atual = fim_ano + timedelta(days=1)
    return janelas


def _coletar_janela(
    codigo: int, inicio: date, fim: date, buscar: http.Buscador
) -> Iterator[RespostaColetada]:
    query = {
        "formato": "json",
        "dataInicial": inicio.strftime(FORMATO_DATA),
        "dataFinal": fim.strftime(FORMATO_DATA),
    }
    try:
        resp = buscar(BCB_BASE + ENDPOINT.format(codigo=codigo), query)
    except http.ErroHttp as err:
        if err.status_http != 502 or (fim - inicio).days < JANELA_MINIMA_DIAS:
            raise
        meio = inicio + (fim - inicio) // 2
        logger.warning(
            "serie %s de %s a %s: 502 persistente; dividindo a janela ao meio",
            codigo,
            query["dataInicial"],
            query["dataFinal"],
        )
        yield from _coletar_janela(codigo, inicio, meio, buscar)
        yield from _coletar_janela(codigo, meio + timedelta(days=1), fim, buscar)
        return

    yield RespostaColetada(
        fonte=FONTE,
        endpoint=ENDPOINT,
        parametros={"codigo": codigo, **query},
        url=resp.url,
        status_http=resp.status_http,
        corpo=resp.corpo,
        segundos=resp.segundos,
    )


def coletar_serie(
    codigo: int,
    inicio: date,
    fim: date,
    buscar: http.Buscador = http.buscar,
    *,
    aceitar_janela_vazia: bool = False,
) -> Iterator[RespostaColetada]:
    """Uma chamada por ano civil entre `inicio` e `fim`, sempre com as duas datas.

    O SGS responde 404 ("Value(s) not found") quando a janela nao tem nenhuma data, como
    num fim de semana sem cotacao do dolar (testado em 01/12/2026). Na carga incremental a
    janela e curta e isso e esperado: com `aceitar_janela_vazia`, o 404 vira "nada novo".
    """
    for ini, fim_janela in janelas_anuais(inicio, fim):
        try:
            yield from _coletar_janela(codigo, ini, fim_janela, buscar)
        except http.ErroHttp as err:
            if not (aceitar_janela_vazia and err.status_http == 404):
                raise
            logger.info(
                "serie %s sem dados de %s a %s (404 do SGS): nada novo",
                codigo,
                ini.strftime(FORMATO_DATA),
                fim_janela.strftime(FORMATO_DATA),
            )
