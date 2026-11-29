"""Contrato das respostas: as chaves de que a silver depende.

Se a API mudar o formato, regere as amostras (python -m src.exploracao.explorar_apis)
e estes testes avisam o que quebrou.
"""

import json
from datetime import datetime
from typing import Any

import pytest

from tests.apoio import ler_amostra


def _carregar(nome: str) -> Any:
    return json.loads(ler_amostra(nome))


def test_regioes() -> None:
    regioes = _carregar("ibge_regioes")
    assert {r["sigla"] for r in regioes} == {"N", "NE", "SE", "S", "CO"}
    assert all(isinstance(r["id"], int) and r["nome"] for r in regioes)


def test_estados_trazem_a_regiao() -> None:
    for uf in _carregar("ibge_estados"):
        assert isinstance(uf["id"], int)
        assert len(uf["sigla"]) == 2
        assert isinstance(uf["regiao"]["id"], int)


def test_municipios_trazem_a_cadeia_ate_a_uf() -> None:
    for mun in _carregar("ibge_municipios"):
        assert isinstance(mun["id"], int) and len(str(mun["id"])) == 7
        uf = mun["regiao-imediata"]["regiao-intermediaria"]["UF"]
        # Os 2 primeiros digitos do municipio sao a UF (spec 4.1, item 5).
        assert str(mun["id"])[:2] == str(uf["id"])
        assert uf["regiao"]["id"] == int(str(mun["id"])[0])


@pytest.mark.parametrize(
    ("nome", "variavel", "nivel"),
    [
        ("ibge_populacao_2026", "9324", "N6"),
        ("ibge_pib_2023", "37", "N6"),
        ("ibge_area_territorial_2022", "6318", "N6"),
        ("ibge_ipca_mensal", "63", "N1"),
    ],
)
def test_agregados_tem_variavel_resultados_series_serie(
    nome: str, variavel: str, nivel: str
) -> None:
    corpo = _carregar(nome)
    assert [v["id"] for v in corpo] == [variavel]
    series = [s for r in corpo[0]["resultados"] for s in r["series"]]
    assert series
    for serie in series:
        localidade = serie["localidade"]
        # Nos agregados o codigo vem como texto (nas localidades vem como numero).
        assert isinstance(localidade["id"], str) and localidade["id"].isdigit()
        assert localidade["nivel"]["id"] == nivel
        assert serie["serie"]
        for periodo, valor in serie["serie"].items():
            assert periodo.isdigit() and len(periodo) in (4, 6)
            assert isinstance(valor, str)


@pytest.mark.parametrize("nome", ["bcb_selic_meta", "bcb_cambio_dolar"])
def test_series_do_bcb_tem_data_e_valor_como_texto(nome: str) -> None:
    pontos = _carregar(nome)
    assert pontos
    for ponto in pontos:
        assert set(ponto) == {"data", "valor"}
        datetime.strptime(ponto["data"], "%d/%m/%Y")
        float(ponto["valor"])
