"""Exploracao das APIs do IBGE e do Banco Central (Etapa 2).

Roda uma bateria de chamadas reais, registra o que cada resposta contem e grava
amostras pequenas em docs/exploracao/amostras/ para o time desenvolver a silver
sem precisar chamar a API de novo. O relatorio completo vai para
docs/exploracao/resultados_exploracao.json.

Nao grava nada no banco: exploracao e so leitura.

Uso (a partir da raiz do repositorio):
    python -m src.exploracao.explorar_apis
"""

from __future__ import annotations

import json
import logging
import os
import time
from collections import Counter
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timedelta
from pathlib import Path
from typing import Any

import requests

IBGE_BASE = "https://servicodados.ibge.gov.br/api"
BCB_SERIE = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
TIMEOUT_S = 120

RAIZ = Path(__file__).resolve().parents[2]
DIR_SAIDA = RAIZ / "docs" / "exploracao"
DIR_AMOSTRAS = DIR_SAIDA / "amostras"

# Indicadores minimos obrigatorios do desafio.
AGREGADOS_IBGE: dict[str, tuple[int, int]] = {
    "populacao": (6579, 9324),
    "pib": (5938, 37),
    "ipca_mensal": (7060, 63),
}
SERIES_BCB: dict[str, int] = {"selic_meta": 432, "cambio_dolar": 10813}
# Indicador extra da vertical academias: area territorial do Censo 2022 (para a densidade).
AGREGADO_AREA: tuple[int, int] = (4714, 6318)

logger = logging.getLogger("explorar_apis")


@dataclass
class Chamada:
    """Uma chamada HTTP feita durante a exploracao."""

    nome: str
    url: str
    status_http: int | None
    segundos: float
    bytes_resposta: int
    erro: str | None = None


@dataclass
class Relatorio:
    """Tudo o que a exploracao descobriu, serializado em JSON no final."""

    gerado_em: str
    chamadas: list[Chamada] = field(default_factory=list)
    achados: dict[str, Any] = field(default_factory=dict)


def chamar(rel: Relatorio, nome: str, url: str) -> Any | None:
    """Faz um GET, registra a chamada no relatorio e devolve o JSON (ou None)."""
    inicio = time.perf_counter()
    try:
        resp = requests.get(url, timeout=TIMEOUT_S)
    except requests.RequestException as exc:
        segundos = round(time.perf_counter() - inicio, 2)
        rel.chamadas.append(Chamada(nome, url, None, segundos, 0, repr(exc)))
        logger.warning("%s: falhou (%s)", nome, exc)
        return None

    segundos = round(time.perf_counter() - inicio, 2)
    erro = None if resp.ok else resp.text[:500]
    rel.chamadas.append(Chamada(nome, url, resp.status_code, segundos, len(resp.content), erro))
    logger.info("%s: HTTP %s em %.2fs", nome, resp.status_code, segundos)
    if not resp.ok:
        return None
    try:
        return resp.json()
    except ValueError:
        rel.chamadas[-1].erro = "resposta nao e JSON"
        return None


def salvar_amostra(nome: str, conteudo: Any) -> None:
    """Grava uma amostra pequena da resposta, ja recortada pelo chamador."""
    DIR_AMOSTRAS.mkdir(parents=True, exist_ok=True)
    caminho = DIR_AMOSTRAS / f"{nome}.json"
    caminho.write_text(json.dumps(conteudo, ensure_ascii=False, indent=2), encoding="utf-8")


def eh_numero(valor: str) -> bool:
    try:
        float(valor)
    except ValueError:
        return False
    return True


def recortar_agregado(corpo: list[dict[str, Any]], n_series: int = 3) -> Any:
    """Mantem a estrutura do JSON do IBGE, mas so com as primeiras n series."""
    recorte = json.loads(json.dumps(corpo))
    for variavel in recorte:
        for resultado in variavel.get("resultados", []):
            resultado["series"] = resultado["series"][:n_series]
    return recorte


# --------------------------------------------------------------------------- #
# IBGE - Localidades
# --------------------------------------------------------------------------- #
def explorar_localidades(rel: Relatorio) -> None:
    base = f"{IBGE_BASE}/v1/localidades"
    regioes = chamar(rel, "ibge_regioes", f"{base}/regioes")
    estados = chamar(rel, "ibge_estados", f"{base}/estados")
    municipios = chamar(rel, "ibge_municipios", f"{base}/municipios")
    if regioes is None or estados is None or municipios is None:
        return

    sem_microrregiao = [m for m in municipios if m.get("microrregiao") is None]
    sem_regiao_imediata = [m for m in municipios if m.get("regiao-imediata") is None]
    # O caminho seguro ate a UF e pela regiao imediata/intermediaria (divisao 2017);
    # a microrregiao pode vir nula em municipio criado depois dela.
    por_uf = Counter(
        m["regiao-imediata"]["regiao-intermediaria"]["UF"]["sigla"]
        for m in municipios
        if m.get("regiao-imediata")
    )

    rel.achados["localidades"] = {
        "qtd_regioes": len(regioes),
        "qtd_estados": len(estados),
        "qtd_municipios": len(municipios),
        "municipios_sem_microrregiao": [
            {"id": m["id"], "nome": m["nome"]} for m in sem_microrregiao
        ],
        "qtd_municipios_sem_regiao_imediata": len(sem_regiao_imediata),
        "municipios_por_uf": dict(sorted(por_uf.items())),
        "chaves_municipio": sorted(municipios[0].keys()),
        "id_municipio_digitos": sorted({len(str(m["id"])) for m in municipios}),
    }
    salvar_amostra("ibge_regioes", regioes)
    salvar_amostra("ibge_estados", estados[:3])
    salvar_amostra("ibge_municipios", municipios[:2] + sem_microrregiao[:1])


# --------------------------------------------------------------------------- #
# IBGE - Agregados
# --------------------------------------------------------------------------- #
def explorar_metadados(rel: Relatorio) -> None:
    metadados: dict[str, Any] = {}
    for indicador, (agregado, _) in AGREGADOS_IBGE.items():
        meta = chamar(
            rel, f"ibge_metadados_{agregado}", f"{IBGE_BASE}/v3/agregados/{agregado}/metadados"
        )
        periodos = chamar(
            rel, f"ibge_periodos_{agregado}", f"{IBGE_BASE}/v3/agregados/{agregado}/periodos"
        )
        if meta is None or periodos is None:
            continue
        ids = [p["id"] for p in periodos]
        metadados[indicador] = {
            "agregado": agregado,
            "nome": meta.get("nome"),
            "periodicidade": meta.get("periodicidade"),
            "niveis_territoriais": meta.get("nivelTerritorial"),
            "variaveis": [
                {"id": v["id"], "nome": v["nome"], "unidade": v.get("unidade")}
                for v in meta.get("variaveis", [])
            ],
            "qtd_periodos": len(ids),
            "primeiro_periodo": ids[0],
            "ultimo_periodo": ids[-1],
            "periodos": ids,
        }
        if indicador != "ipca_mensal":
            anos = [int(p) for p in ids]
            faltantes = sorted(set(range(anos[0], anos[-1] + 1)) - set(anos))
            metadados[indicador]["anos_faltantes"] = faltantes
    rel.achados["agregados_metadados"] = metadados


def explorar_valores_municipais(rel: Relatorio) -> None:
    """Um ano inteiro, todos os municipios: formato, volume e valores ausentes."""
    resultado: dict[str, Any] = {}
    metas = rel.achados.get("agregados_metadados", {})
    for indicador in ("populacao", "pib"):
        agregado, variavel = AGREGADOS_IBGE[indicador]
        ultimo = metas.get(indicador, {}).get("ultimo_periodo")
        if ultimo is None:
            continue
        url = (
            f"{IBGE_BASE}/v3/agregados/{agregado}/periodos/{ultimo}"
            f"/variaveis/{variavel}?localidades=N6[all]"
        )
        corpo = chamar(rel, f"ibge_{indicador}_{ultimo}_todos_municipios", url)
        if corpo is None:
            continue
        series = corpo[0]["resultados"][0]["series"]
        valores = [v for s in series for v in s["serie"].values()]
        nao_numericos = Counter(v for v in valores if not eh_numero(v))
        resultado[indicador] = {
            "periodo": ultimo,
            "unidade": corpo[0].get("unidade"),
            "qtd_series": len(series),
            "qtd_valores_nao_numericos": dict(nao_numericos),
            "exemplo_serie": series[0],
        }
        salvar_amostra(f"ibge_{indicador}_{ultimo}", recortar_agregado(corpo))
    rel.achados["valores_municipais"] = resultado


def explorar_populacao_brasil(rel: Relatorio) -> None:
    """Serie nacional de populacao: mostra a quebra de base do Censo 2022."""
    agregado, variavel = AGREGADOS_IBGE["populacao"]
    url = (
        f"{IBGE_BASE}/v3/agregados/{agregado}/periodos/all/variaveis/{variavel}?localidades=N1[all]"
    )
    corpo = chamar(rel, "ibge_populacao_brasil_todos_anos", url)
    if corpo is None:
        return
    serie = corpo[0]["resultados"][0]["series"][0]["serie"]
    rel.achados["populacao_brasil_por_ano"] = {k: int(v) for k, v in serie.items() if eh_numero(v)}


def explorar_ipca(rel: Relatorio) -> None:
    agregado, variavel = AGREGADOS_IBGE["ipca_mensal"]
    url = (
        f"{IBGE_BASE}/v3/agregados/{agregado}/periodos/all/variaveis/{variavel}?localidades=N1[all]"
    )
    corpo = chamar(rel, "ibge_ipca_mensal_todos_periodos", url)
    if corpo is None:
        return
    resultados = corpo[0]["resultados"]
    serie = resultados[0]["series"][0]["serie"]
    rel.achados["ipca"] = {
        "qtd_resultados": len(resultados),
        "classificacoes": resultados[0]["classificacoes"],
        "qtd_meses": len(serie),
        "ultimos_6_meses": dict(list(serie.items())[-6:]),
    }
    salvar_amostra("ibge_ipca_mensal", recortar_agregado(corpo, 1))


def explorar_area_territorial(rel: Relatorio) -> None:
    """Area (km2) do Censo 2022: base da densidade, criterio proprio da vertical academias."""
    agregado, variavel = AGREGADO_AREA
    url = (
        f"{IBGE_BASE}/v3/agregados/{agregado}/periodos/2022"
        f"/variaveis/{variavel}?localidades=N6[all]"
    )
    corpo = chamar(rel, "ibge_area_territorial_2022_todos_municipios", url)
    if corpo is None:
        return
    series = corpo[0]["resultados"][0]["series"]
    valores = [s["serie"]["2022"] for s in series]
    areas = sorted(float(v) for v in valores if eh_numero(v))
    rel.achados["area_territorial"] = {
        "agregado": agregado,
        "variavel": variavel,
        "unidade": corpo[0].get("unidade"),
        "periodo_unico": "2022",
        "qtd_series": len(series),
        "qtd_valores_nao_numericos": dict(Counter(v for v in valores if not eh_numero(v))),
        "menor_area_km2": areas[0],
        "maior_area_km2": areas[-1],
        "exemplo_serie": series[0],
    }
    salvar_amostra("ibge_area_territorial_2022", recortar_agregado(corpo))


def testar_limite_ibge(rel: Relatorio) -> None:
    """Pedido grande demais (todos os anos x todos os municipios) e um lote valido."""
    agregado, variavel = AGREGADOS_IBGE["populacao"]
    grande = (
        f"{IBGE_BASE}/v3/agregados/{agregado}/periodos/all/variaveis/{variavel}?localidades=N6[all]"
    )
    chamar(rel, "ibge_limite_todos_anos_todos_municipios", grande)
    lote_uf = (
        f"{IBGE_BASE}/v3/agregados/{agregado}/periodos/all"
        f"/variaveis/{variavel}?localidades=N6[N3[31]]"
    )
    corpo = chamar(rel, "ibge_lote_todos_anos_uma_uf_mg", lote_uf)

    tentativas = [c for c in rel.chamadas if c.nome.startswith("ibge_limite")]
    rel.achados["limite_ibge"] = {
        "pedido_grande": asdict(tentativas[-1]) if tentativas else None,
        "lote_uma_uf_todos_anos_ok": corpo is not None,
    }


# --------------------------------------------------------------------------- #
# Banco Central - SGS
# --------------------------------------------------------------------------- #
def url_bcb(codigo: int, inicio: date | None, fim: date | None) -> str:
    url = f"{BCB_SERIE.format(codigo=codigo)}?formato=json"
    if inicio is not None:
        url += f"&dataInicial={inicio:%d/%m/%Y}"
    if fim is not None:
        url += f"&dataFinal={fim:%d/%m/%Y}"
    return url


def explorar_bcb(rel: Relatorio) -> None:
    hoje = date.today()
    um_ano = hoje - timedelta(days=365)
    achados: dict[str, Any] = {}

    for indicador, codigo in SERIES_BCB.items():
        corpo = chamar(rel, f"bcb_{indicador}_12m", url_bcb(codigo, um_ano, hoje))
        ultimo = chamar(
            rel,
            f"bcb_{indicador}_ultimo",
            f"{BCB_SERIE.format(codigo=codigo)}/ultimos/1?formato=json",
        )
        if corpo is None:
            continue
        datas = [datetime.strptime(p["data"], "%d/%m/%Y").date() for p in corpo]
        achados[indicador] = {
            "codigo_serie": codigo,
            "qtd_pontos_12m": len(corpo),
            "primeiro": corpo[0],
            "ultimo_no_intervalo": corpo[-1],
            "endpoint_ultimos_1": ultimo,
            "tem_fim_de_semana": any(d.weekday() >= 5 for d in datas),
            "valores_distintos_12m": sorted({p["valor"] for p in corpo}),
            "tipo_do_valor": type(corpo[0]["valor"]).__name__,
        }
        salvar_amostra(f"bcb_{indicador}", corpo[:5])

    # Limites documentados no enunciado.
    chamar(rel, "bcb_sem_datas", url_bcb(432, None, None))
    chamar(rel, "bcb_janela_maior_que_10_anos", url_bcb(432, date(2010, 1, 1), date(2025, 12, 31)))
    dez_anos = chamar(
        rel, "bcb_janela_10_anos_exatos", url_bcb(432, date(2016, 1, 1), date(2025, 12, 31))
    )
    achados["janela_10_anos_exatos_ok"] = dez_anos is not None
    achados["erros_limite"] = [
        asdict(c)
        for c in rel.chamadas
        if c.nome in ("bcb_sem_datas", "bcb_janela_maior_que_10_anos")
    ]
    rel.achados["bcb"] = achados


def main() -> int:
    logging.basicConfig(
        level=os.getenv("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s"
    )
    inicio = time.perf_counter()
    rel = Relatorio(gerado_em=datetime.now().isoformat(timespec="seconds"))

    explorar_localidades(rel)
    explorar_metadados(rel)
    explorar_valores_municipais(rel)
    explorar_populacao_brasil(rel)
    explorar_ipca(rel)
    explorar_area_territorial(rel)
    testar_limite_ibge(rel)
    explorar_bcb(rel)

    DIR_SAIDA.mkdir(parents=True, exist_ok=True)
    saida = DIR_SAIDA / "resultados_exploracao.json"
    saida.write_text(json.dumps(asdict(rel), ensure_ascii=False, indent=2), encoding="utf-8")
    falhas = [c for c in rel.chamadas if c.erro is not None]
    logger.info(
        "Relatorio gravado em %s: %d chamadas, %d com erro (esperado nos testes de limite), %.1fs",
        saida.relative_to(RAIZ),
        len(rel.chamadas),
        len(falhas),
        time.perf_counter() - inicio,
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
