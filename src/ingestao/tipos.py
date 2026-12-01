"""Tipos compartilhados da ingestao."""

from dataclasses import dataclass
from typing import Any


@dataclass(frozen=True)
class RespostaColetada:
    """Uma chamada com sucesso, pronta para virar uma linha de bronze.resposta_api.

    `corpo` sao os bytes exatamente como a API devolveu. Nada e transformado aqui.
    """

    fonte: str
    endpoint: str
    parametros: dict[str, Any]
    url: str
    status_http: int
    corpo: bytes
    segundos: float
