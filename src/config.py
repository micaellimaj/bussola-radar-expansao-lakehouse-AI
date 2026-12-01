"""Leitura do .env e do config/ranking.toml.

Credencial que falta falha na inicializacao: nao existe valor padrao.
"""

import os
import tomllib
from pathlib import Path
from typing import Any

from dotenv import load_dotenv

RAIZ = Path(__file__).resolve().parent.parent
ARQUIVO_RANKING = RAIZ / "config" / "ranking.toml"

load_dotenv(RAIZ / ".env")


def obter_variavel(nome: str) -> str:
    """Devolve a variavel de ambiente ou falha dizendo qual falta."""
    valor = os.environ.get(nome, "").strip()
    if not valor or "<" in valor:
        raise RuntimeError(f"Variavel {nome} ausente ou ainda com o valor de exemplo no .env")
    return valor


def obter_nivel_log() -> str:
    return os.environ.get("LOG_LEVEL", "INFO").upper()


def carregar_ranking() -> dict[str, Any]:
    """Le o config/ranking.toml e valida que os pesos somam 1.0."""
    with ARQUIVO_RANKING.open("rb") as arquivo:
        config: dict[str, Any] = tomllib.load(arquivo)
    soma = sum(config["pesos"].values())
    if abs(soma - 1.0) > 1e-9:
        raise ValueError(f"Os pesos do ranking.toml somam {soma}, e precisam somar 1.0")
    return config
