"""Ponto de entrada do pipeline, chamado a mao ou pelo n8n.

Uso (a partir da raiz do repositorio):
    python -m src.pipeline --modo completo                        # APIs -> bronze -> silver -> gold
    python -m src.pipeline --modo completo --etapas silver gold   # so bronze -> silver -> gold
    python -m src.pipeline --modo completo --etapas gold          # so silver -> gold
    python -m src.pipeline --modo incremental --etapas silver gold

--modo na silver: "completo" reprocessa toda a bronze; "incremental" le so as respostas
depois da marca d'agua (silver.controle_carga). A gold e sempre recalculada inteira.
A ingestao incremental (bronze) ainda nao esta implementada (Etapa 6).
"""

from __future__ import annotations

import argparse
import json
import logging
import sys
import time
from collections.abc import Iterator, Sequence
from datetime import date

from sqlalchemy import Engine

from src.config import carregar_ranking, obter_nivel_log
from src.db import criar_engine
from src.ingestao import bcb, bronze, http, ibge
from src.ingestao.tipos import RespostaColetada
from src.transformacao.gold import carregar_gold
from src.transformacao.silver import carregar_silver

logger = logging.getLogger("pipeline")

ETAPAS = ("bronze", "silver", "gold")


def coletar_tudo(
    buscar: http.Buscador = http.buscar,
    hoje: date | None = None,
    ano_area: int = 2022,
) -> Iterator[RespostaColetada]:
    """Carga completa: todas as chamadas do spec.md secao 2, na ordem."""
    hoje = hoje or date.today()

    ids_uf: list[int] = []
    for resposta in ibge.coletar_localidades(buscar):
        if resposta.endpoint == ibge.ENDPOINT_ESTADOS:
            ids_uf = ibge.ids_uf_do_payload(resposta.corpo)
        yield resposta
    if not ids_uf:
        raise RuntimeError("a resposta de /localidades/estados nao trouxe nenhuma UF")

    for agregado, variavel in (ibge.POPULACAO, ibge.PIB):
        periodos = ibge.listar_periodos(agregado, buscar)
        logger.info(
            "IBGE agregado %s: %d periodos (%s a %s)",
            agregado,
            len(periodos),
            periodos[0],
            periodos[-1],
        )
        yield from ibge.coletar_agregado_municipal(agregado, variavel, periodos, ids_uf, buscar)

    agregado_area, variavel_area = ibge.AREA
    yield from ibge.coletar_agregado_municipal(
        agregado_area, variavel_area, [str(ano_area)], ids_uf, buscar
    )

    janelas = ibge.janelas_ipca(ibge.listar_periodos(ibge.IPCA_MENSAL[0], buscar))
    yield from ibge.coletar_ipca(janelas, buscar)

    for codigo in bcb.SERIES.values():
        yield from bcb.coletar_serie(codigo, date(bcb.ANO_INICIAL, 1, 1), hoje, buscar)


def executar_carga_completa(engine: Engine, origem: str) -> int:
    """Grava cada resposta assim que chega (uma transacao por resposta) e fecha o lote."""
    ano_area = int(carregar_ranking()["janelas"]["ano_area_territorial"])
    with engine.begin() as conn:
        id_lote = bronze.iniciar_lote(conn, "completo", origem)
    logger.info("lote %s iniciado (modo completo, origem %s)", id_lote, origem)

    inicio = time.perf_counter()
    qtd = 0
    total_bytes = 0
    try:
        for resposta in coletar_tudo(ano_area=ano_area):
            with engine.begin() as conn:
                id_resposta = bronze.gravar_resposta(conn, id_lote, resposta)
            qtd += 1
            total_bytes += len(resposta.corpo)
            logger.info(
                "bronze <- %s %s | %s | %.0f KB | %.2fs | id_resposta=%d",
                resposta.fonte,
                resposta.endpoint,
                json.dumps(resposta.parametros, ensure_ascii=False),
                len(resposta.corpo) / 1024,
                resposta.segundos,
                id_resposta,
            )
    except BaseException as err:
        mensagem = f"{type(err).__name__}: {err}"[:2000]
        with engine.begin() as conn:
            bronze.finalizar_lote(conn, id_lote, "falha", qtd, mensagem)
        logger.error("lote %s falhou depois de %d chamadas: %s", id_lote, qtd, mensagem)
        raise

    with engine.begin() as conn:
        bronze.finalizar_lote(conn, id_lote, "sucesso", qtd)
    logger.info(
        "lote %s concluido: %d chamadas, %.1f MB, %.0fs",
        id_lote,
        qtd,
        total_bytes / 1024 / 1024,
        time.perf_counter() - inicio,
    )
    return qtd


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Pipeline do Radar de Expansao")
    parser.add_argument("--modo", choices=bronze.MODOS, required=True)
    parser.add_argument("--origem", choices=bronze.ORIGENS, default="manual")
    parser.add_argument(
        "--etapas",
        nargs="+",
        choices=ETAPAS,
        default=list(ETAPAS),
        help="etapas a rodar, na ordem do lakehouse (padrao: todas)",
    )
    args = parser.parse_args(argv)

    logging.basicConfig(
        level=obter_nivel_log(),
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
    )

    if args.modo == "incremental" and "bronze" in args.etapas:
        logger.error("ingestao incremental ainda nao implementada (Etapa 6)")
        return 2

    engine = criar_engine()
    if "bronze" in args.etapas:
        executar_carga_completa(engine, args.origem)
    if "silver" in args.etapas:
        carregar_silver(engine, completo=args.modo == "completo")
    if "gold" in args.etapas:
        carregar_gold(engine, carregar_ranking())
    return 0


if __name__ == "__main__":
    sys.exit(main())
