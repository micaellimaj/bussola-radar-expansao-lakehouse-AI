"""Gravacao na bronze.

Os testes de integracao usam o banco da branch dev do Neon e so rodam com
RODAR_INTEGRACAO=1. Tudo acontece dentro de uma transacao desfeita no fim: nada fica
gravado (a bronze e append-only, entao nao haveria como apagar depois).
"""

import hashlib
import json
import os
from collections.abc import Iterator

import pytest
from sqlalchemy import Connection, text
from sqlalchemy.exc import DBAPIError

from src.ingestao import bronze
from src.ingestao.tipos import RespostaColetada
from tests.apoio import AMOSTRAS, ler_amostra


def _resposta(nome: str) -> RespostaColetada:
    return RespostaColetada(
        fonte="BCB" if nome.startswith("bcb") else "IBGE",
        endpoint=f"/teste/{nome}",
        parametros={"amostra": nome, "periodo": "2026"},
        url=f"https://api.teste/{nome}",
        status_http=200,
        corpo=ler_amostra(nome),
        segundos=0.5,
    )


def test_hash_e_sha256_do_corpo() -> None:
    corpo = ler_amostra("ibge_populacao_2026")
    assert bronze.calcular_hash(corpo) == hashlib.sha256(corpo).hexdigest()
    assert len(bronze.calcular_hash(corpo)) == 64


integracao = pytest.mark.skipif(
    os.environ.get("RODAR_INTEGRACAO") != "1",
    reason="teste de banco: rode com RODAR_INTEGRACAO=1 (usa a branch dev do Neon)",
)


@pytest.fixture
def conn() -> Iterator[Connection]:
    from src.db import criar_engine

    engine = criar_engine()
    with engine.connect() as conexao:
        transacao = conexao.begin()
        try:
            yield conexao
        finally:
            transacao.rollback()
    engine.dispose()


@integracao
@pytest.mark.parametrize("nome", AMOSTRAS)
def test_grava_cada_amostra_intacta(conn: Connection, nome: str) -> None:
    resposta = _resposta(nome)
    id_lote = bronze.iniciar_lote(conn, "completo", "manual")

    id_resposta = bronze.gravar_resposta(conn, id_lote, resposta)

    linha = (
        conn.execute(
            text("select * from bronze.resposta_api where id_resposta = :id"), {"id": id_resposta}
        )
        .mappings()
        .one()
    )
    assert linha["payload"] == json.loads(resposta.corpo)
    assert linha["hash_payload"] == hashlib.sha256(resposta.corpo).hexdigest()
    assert linha["parametros"] == resposta.parametros
    assert (linha["fonte"], linha["endpoint"], linha["url"], linha["status_http"]) == (
        resposta.fonte,
        resposta.endpoint,
        resposta.url,
        200,
    )
    assert linha["id_lote"] == id_lote


@integracao
def test_lote_registra_inicio_e_fim(conn: Connection) -> None:
    id_lote = bronze.iniciar_lote(conn, "completo", "n8n")
    bronze.finalizar_lote(conn, id_lote, "falha", 3, "ErroHttp: HTTP 500")

    lote = (
        conn.execute(
            text("select * from bronze.lote_ingestao where id_lote = :id"), {"id": id_lote}
        )
        .mappings()
        .one()
    )
    assert (lote["status"], lote["qtd_chamadas"], lote["origem_disparo"]) == ("falha", 3, "n8n")
    assert lote["finalizado_em"] is not None


@integracao
@pytest.mark.parametrize(
    "comando",
    [
        "update bronze.resposta_api set fonte = 'BCB'",
        "delete from bronze.resposta_api",
        "truncate bronze.resposta_api",
    ],
)
def test_bronze_bloqueia_alteracao(conn: Connection, comando: str) -> None:
    id_lote = bronze.iniciar_lote(conn, "completo", "manual")
    bronze.gravar_resposta(conn, id_lote, _resposta("bcb_selic_meta"))

    # O savepoint desfaz so o comando que falhou; a transacao do teste continua valida.
    with pytest.raises(DBAPIError, match="append-only"), conn.begin_nested():
        conn.execute(text(comando))
