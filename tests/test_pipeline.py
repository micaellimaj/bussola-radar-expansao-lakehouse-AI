"""Carga completa de ponta a ponta com a API falsa: quais chamadas, em que ordem."""

from collections import Counter
from datetime import date

from src.pipeline import coletar_tudo
from tests.apoio import ApiFalsa, ler_amostra, periodos_json

POP = ["2024", "2025", "2026"]
PIB = ["2022", "2023"]
IPCA = [f"{a}{m:02d}" for a in (2025, 2026) for m in range(1, 13)][:22]  # ate 202610


def rota(url: str, q: dict[str, str]) -> bytes | int:
    if url.endswith("/agregados/6579/periodos"):
        return periodos_json(POP)
    if url.endswith("/agregados/5938/periodos"):
        return periodos_json(PIB)
    if url.endswith("/agregados/7060/periodos"):
        return periodos_json(IPCA)
    for trecho, amostra in [
        ("/localidades/regioes", "ibge_regioes"),
        ("/localidades/estados", "ibge_estados"),
        ("/localidades/municipios", "ibge_municipios"),
        ("/agregados/6579/", "ibge_populacao_2026"),
        ("/agregados/5938/", "ibge_pib_2023"),
        ("/agregados/4714/", "ibge_area_territorial_2022"),
        ("/agregados/7060/", "ibge_ipca_mensal"),
        ("sgs.432", "bcb_selic_meta"),
        ("sgs.10813", "bcb_cambio_dolar"),
    ]:
        if trecho in url:
            return ler_amostra(amostra)
    return 404


def test_carga_completa_faz_as_chamadas_do_spec() -> None:
    api = ApiFalsa(rota)

    respostas = list(coletar_tudo(api, hoje=date(2026, 11, 29)))

    por_tipo = Counter(
        (r.fonte, r.parametros.get("agregado") or r.parametros.get("codigo") or r.endpoint)
        for r in respostas
    )
    assert por_tipo == {
        ("IBGE", "/v1/localidades/regioes"): 1,
        ("IBGE", "/v1/localidades/estados"): 1,
        ("IBGE", "/v1/localidades/municipios"): 1,
        ("IBGE", 6579): len(POP),
        ("IBGE", 5938): len(PIB),
        ("IBGE", 4714): 1,
        ("IBGE", 7060): 2,  # 2025 e 2026
        ("BCB", 432): 8,  # 2019 a 2026
        ("BCB", 10813): 8,
    }
    # As consultas de /periodos sao de controle e nao viram resposta da bronze.
    assert not any(r.url.endswith("/periodos") for r in respostas)
    # Localidades primeiro, BCB por ultimo.
    assert respostas[0].endpoint == "/v1/localidades/regioes"
    assert respostas[-1].fonte == "BCB"
