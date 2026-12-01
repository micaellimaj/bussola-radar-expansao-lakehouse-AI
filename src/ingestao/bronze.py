"""Gravacao na bronze (spec.md secao 3.1). So INSERT em resposta_api: ela e append-only."""

from __future__ import annotations

import hashlib
import json
from uuid import UUID

from sqlalchemy import Connection, text

from src.ingestao.tipos import RespostaColetada

MODOS = ("completo", "incremental")
ORIGENS = ("manual", "n8n")
STATUS_FINAIS = ("sucesso", "falha")


def calcular_hash(corpo: bytes) -> str:
    """SHA-256 do corpo como veio, para saber se uma nova ingestao trouxe algo diferente."""
    return hashlib.sha256(corpo).hexdigest()


def iniciar_lote(conn: Connection, modo: str, origem: str) -> UUID:
    if modo not in MODOS or origem not in ORIGENS:
        raise ValueError(f"modo={modo!r} ou origem={origem!r} invalido")
    id_lote: UUID = conn.execute(
        text(
            "insert into bronze.lote_ingestao (modo, origem_disparo) "
            "values (:modo, :origem) returning id_lote"
        ),
        {"modo": modo, "origem": origem},
    ).scalar_one()
    return id_lote


def gravar_resposta(conn: Connection, id_lote: UUID, resposta: RespostaColetada) -> int:
    """Grava uma resposta e devolve o id_resposta (a chave da linhagem)."""
    id_resposta: int = conn.execute(
        text(
            "insert into bronze.resposta_api "
            "(id_lote, fonte, endpoint, parametros, url, status_http, payload, hash_payload) "
            "values (:id_lote, :fonte, :endpoint, cast(:parametros as jsonb), :url, "
            ":status_http, cast(:payload as jsonb), :hash_payload) "
            "returning id_resposta"
        ),
        {
            "id_lote": id_lote,
            "fonte": resposta.fonte,
            "endpoint": resposta.endpoint,
            "parametros": json.dumps(resposta.parametros, ensure_ascii=False),
            "url": resposta.url,
            "status_http": resposta.status_http,
            "payload": resposta.corpo.decode("utf-8"),
            "hash_payload": calcular_hash(resposta.corpo),
        },
    ).scalar_one()
    return id_resposta


def finalizar_lote(
    conn: Connection,
    id_lote: UUID,
    status: str,
    qtd_chamadas: int,
    mensagem_erro: str | None = None,
) -> None:
    if status not in STATUS_FINAIS:
        raise ValueError(f"status final invalido: {status!r}")
    conn.execute(
        text(
            "update bronze.lote_ingestao set status = :status, qtd_chamadas = :qtd, "
            "mensagem_erro = :erro, finalizado_em = now() where id_lote = :id_lote"
        ),
        {"status": status, "qtd": qtd_chamadas, "erro": mensagem_erro, "id_lote": id_lote},
    )
