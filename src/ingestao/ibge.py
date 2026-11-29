"""Coleta do IBGE: localidades e agregados (spec.md secao 2.1).

Nada e transformado aqui: cada resposta segue para a bronze como veio.
"""

from __future__ import annotations

import json
import logging
from collections.abc import Iterator, Mapping
from typing import Any

from src.ingestao import http
from src.ingestao.tipos import RespostaColetada

IBGE_BASE = "https://servicodados.ibge.gov.br/api"
FONTE = "IBGE"

ENDPOINT_REGIOES = "/v1/localidades/regioes"
ENDPOINT_ESTADOS = "/v1/localidades/estados"
ENDPOINT_MUNICIPIOS = "/v1/localidades/municipios"
ENDPOINT_AGREGADO = "/v3/agregados/{agregado}/periodos/{periodo}/variaveis/{variavel}"

# (agregado, variavel)
POPULACAO = (6579, 9324)
PIB = (5938, 37)
AREA = (4714, 6318)
IPCA_MENSAL = (7060, 63)

NIVEL_MUNICIPIOS = "N6[all]"
NIVEL_BRASIL = "N1[all]"
ANO_INICIAL_IPCA = 2020

logger = logging.getLogger(__name__)


def _coletar(
    buscar: http.Buscador,
    endpoint: str,
    caminho: Mapping[str, Any],
    query: Mapping[str, str] | None,
) -> RespostaColetada:
    resp = buscar(IBGE_BASE + endpoint.format(**caminho), query)
    return RespostaColetada(
        fonte=FONTE,
        endpoint=endpoint,
        parametros={**caminho, **(query or {})},
        url=resp.url,
        status_http=resp.status_http,
        corpo=resp.corpo,
        segundos=resp.segundos,
    )


def coletar_localidades(buscar: http.Buscador = http.buscar) -> Iterator[RespostaColetada]:
    """Regioes, estados e municipios: 3 chamadas."""
    for endpoint in (ENDPOINT_REGIOES, ENDPOINT_ESTADOS, ENDPOINT_MUNICIPIOS):
        yield _coletar(buscar, endpoint, {}, None)


def ids_uf_do_payload(corpo: bytes) -> list[int]:
    """Codigos das UFs a partir da resposta de /localidades/estados (usado na divisao por UF)."""
    return sorted(int(uf["id"]) for uf in json.loads(corpo))


def listar_periodos(agregado: int, buscar: http.Buscador = http.buscar) -> list[str]:
    """Consulta de controle: periodos disponiveis do agregado. Nao vai para a bronze."""
    resp = buscar(f"{IBGE_BASE}/v3/agregados/{agregado}/periodos", None)
    return [str(p["id"]) for p in resp.dados]


def coletar_agregado_municipal(
    agregado: int,
    variavel: int,
    periodos: list[str],
    ids_uf: list[int],
    buscar: http.Buscador = http.buscar,
) -> Iterator[RespostaColetada]:
    """Um lote por periodo com todos os municipios. Se o lote der 5xx, divide por UF."""
    for periodo in periodos:
        caminho = {"agregado": agregado, "periodo": periodo, "variavel": variavel}
        try:
            yield _coletar(buscar, ENDPOINT_AGREGADO, caminho, {"localidades": NIVEL_MUNICIPIOS})
        except http.ErroHttp as err:
            if err.status_http is None or err.status_http < 500:
                raise
            logger.warning(
                "agregado %s periodo %s falhou com %s; dividindo em %d chamadas por UF",
                agregado,
                periodo,
                err.status_http,
                len(ids_uf),
            )
            for id_uf in ids_uf:
                yield _coletar(
                    buscar, ENDPOINT_AGREGADO, caminho, {"localidades": f"N6[N3[{id_uf}]]"}
                )


def janelas_ipca(periodos: list[str], ano_inicial: int = ANO_INICIAL_IPCA) -> list[str]:
    """Agrupa os meses disponiveis (AAAAMM) em uma janela por ano: '202001-202012'."""
    por_ano: dict[str, list[str]] = {}
    for periodo in periodos:
        if int(periodo[:4]) >= ano_inicial:
            por_ano.setdefault(periodo[:4], []).append(periodo)
    return [f"{min(meses)}-{max(meses)}" for _, meses in sorted(por_ano.items())]


def coletar_ipca(
    janelas: list[str], buscar: http.Buscador = http.buscar
) -> Iterator[RespostaColetada]:
    """IPCA mensal do Brasil, uma chamada por ano."""
    agregado, variavel = IPCA_MENSAL
    for janela in janelas:
        caminho = {"agregado": agregado, "periodo": janela, "variavel": variavel}
        yield _coletar(buscar, ENDPOINT_AGREGADO, caminho, {"localidades": NIVEL_BRASIL})
