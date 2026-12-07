"""Carga incremental: busca so o que ainda nao esta no banco (spec.md secao 5).

| Fonte | Como sabe o que e novo |
|---|---|
| IBGE localidades | Nao verifica: sempre as 3 chamadas (sao pequenas) |
| IBGE area (4714) | Periodo unico (2022): nao busca de novo |
| IBGE populacao e PIB | `/periodos` da API comparado com os periodos ja gravados na bronze |
| IPCA | Janelas anuais da API comparadas com as janelas ja gravadas na bronze |
| BCB | Maior data da serie na silver; busca de max + 1 ate hoje |

Como na carga completa, nada e transformado aqui: cada resposta segue para a bronze.
"""

from __future__ import annotations

import logging
from collections.abc import Iterator, Mapping
from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import Connection, text

from src.ingestao import bcb, http, ibge
from src.ingestao.tipos import RespostaColetada

logger = logging.getLogger(__name__)

# codigo SGS -> indicador na silver.fato_indicador_macro
INDICADOR_BCB: dict[int, str] = {
    bcb.SERIES["selic_meta"]: "selic_meta",
    bcb.SERIES["cambio_dolar"]: "cambio_dolar",
}


@dataclass(frozen=True)
class EstadoBanco:
    """O que o banco ja tem, para comparar com o que as APIs oferecem."""

    # agregado do IBGE -> valores de `parametros->>'periodo'` ja gravados na bronze
    periodos_na_bronze: Mapping[int, frozenset[str]]
    # codigo SGS -> maior data da serie na silver (None se a serie ainda nao existe)
    ultima_data_bcb: Mapping[int, date | None]


def ler_estado(conn: Connection) -> EstadoBanco:
    # So conta periodo de lote com sucesso: um lote que caiu no meio da divisao por UF
    # deixa o periodo incompleto, e ele precisa ser buscado de novo.
    periodos: dict[int, set[str]] = {}
    linhas = conn.execute(
        text(
            "select distinct (r.parametros->>'agregado')::int, r.parametros->>'periodo' "
            "from bronze.resposta_api r join bronze.lote_ingestao l using (id_lote) "
            "where r.endpoint = :endpoint and l.status = 'sucesso'"
        ),
        {"endpoint": ibge.ENDPOINT_AGREGADO},
    )
    for agregado, periodo in linhas:
        periodos.setdefault(int(agregado), set()).add(str(periodo))

    ultima: dict[int, date | None] = {}
    for codigo, indicador in INDICADOR_BCB.items():
        ultima[codigo] = conn.execute(
            text("select max(data) from silver.fato_indicador_macro where indicador = :i"),
            {"i": indicador},
        ).scalar_one()
    return EstadoBanco({a: frozenset(p) for a, p in periodos.items()}, ultima)


def coletar_novidades(
    estado: EstadoBanco,
    buscar: http.Buscador = http.buscar,
    hoje: date | None = None,
) -> Iterator[RespostaColetada]:
    """Carga incremental: as chamadas do spec 2, menos o que o banco ja tem."""
    hoje = hoje or date.today()

    ids_uf: list[int] = []
    for resposta in ibge.coletar_localidades(buscar):
        if resposta.endpoint == ibge.ENDPOINT_ESTADOS:
            ids_uf = ibge.ids_uf_do_payload(resposta.corpo)
        yield resposta
    if not ids_uf:
        raise RuntimeError("a resposta de /localidades/estados nao trouxe nenhuma UF")

    for agregado, variavel in (ibge.POPULACAO, ibge.PIB):
        ja_gravados = estado.periodos_na_bronze.get(agregado, frozenset())
        novos = [p for p in ibge.listar_periodos(agregado, buscar) if p not in ja_gravados]
        logger.info("IBGE agregado %s: %d periodo(s) novo(s) %s", agregado, len(novos), novos)
        yield from ibge.coletar_agregado_municipal(agregado, variavel, novos, ids_uf, buscar)

    # A janela do ano corrente muda a cada mes novo ("202601-202609" -> "202601-202610"):
    # o ano inteiro e buscado de novo, e a silver fica com a resposta mais nova.
    agregado_ipca = ibge.IPCA_MENSAL[0]
    ja_gravadas = estado.periodos_na_bronze.get(agregado_ipca, frozenset())
    janelas = ibge.janelas_ipca(ibge.listar_periodos(agregado_ipca, buscar))
    novas = [j for j in janelas if j not in ja_gravadas]
    logger.info("IPCA: %d janela(s) nova(s) %s", len(novas), novas)
    yield from ibge.coletar_ipca(novas, buscar)

    for codigo in bcb.SERIES.values():
        ultima = estado.ultima_data_bcb.get(codigo)
        inicio = ultima + timedelta(days=1) if ultima else date(bcb.ANO_INICIAL, 1, 1)
        if inicio > hoje:
            logger.info("BCB serie %s: ja atualizada ate %s", codigo, ultima)
            continue
        logger.info("BCB serie %s: buscando de %s a %s", codigo, inicio, hoje)
        yield from bcb.coletar_serie(codigo, inicio, hoje, buscar, aceitar_janela_vazia=True)
