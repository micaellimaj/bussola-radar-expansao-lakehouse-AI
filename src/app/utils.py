"""Formatação compartilhada."""

from typing import Any

import pandas as pd


def formatar_numero(valor: int | float, casas: int = 0) -> str:
    """Formata números com separadores brasileiros."""
    return f"{valor:,.{casas}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def formatar_indicador(valor: Any, casas: int = 0, prefixo: str = "", sufixo: str = "") -> str:
    """Trata valores ausentes sem convertê-los em zero."""
    if pd.isna(valor):
        return "—"
    return f"{prefixo}{formatar_numero(float(valor), casas)}{sufixo}"
