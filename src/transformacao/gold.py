"""Silver -> gold (spec.md secoes 3.3 e 4.2; prd.md secao 4).

Duas partes, como na silver:
- funcoes puras (crescimento, PIB per capita, percentil, notas, sinal do momento),
  testadas sem banco;
- carga: le a silver, recalcula as tres tabelas inteiras, grava e roda as checagens,
  tudo numa transacao so. Se uma checagem falha, nada da gold muda.

Pesos, limites e anos-base vem do config/ranking.toml. Nenhum fica fixo aqui.
"""

from __future__ import annotations

import csv
import io
import logging
import time
from bisect import bisect_left
from collections import defaultdict
from collections.abc import Iterable, Mapping, Sequence
from dataclasses import astuple, dataclass, fields
from datetime import date, datetime
from decimal import ROUND_HALF_UP, Decimal
from typing import Any, cast

from sqlalchemy import Connection, Engine, text

from src.transformacao.silver import FUSO_BRASILIA

logger = logging.getLogger(__name__)

# Primeiro mes do IPCA na tabela 7060 (spec 2.1): a gold.contexto_macro comeca aqui.
MES_INICIAL_MACRO = date(2020, 1, 1)

# Criterio do prd 4.2 -> coluna da gold.indicadores_municipio que gera a nota.
# Em todos os cinco, valor maior = nota maior.
CRITERIOS: dict[str, str] = {
    "poder_compra": "pib_per_capita_reais",
    "mercado": "populacao",
    "densidade": "densidade_hab_km2",
    "crescimento": "crescimento_pop_aa_pct",
    "dinamismo": "crescimento_pib_real_aa_pct",
}


class ErroQualidadeGold(Exception):
    """Uma checagem da gold falhou."""


# --------------------------------------------------------------------------- #
# Parametros (config/ranking.toml)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class ParametrosGold:
    versao_criterios: str
    populacao_min: int
    ano_base_crescimento_populacao: int
    ano_base_crescimento_pib: int
    ano_area_territorial: int
    pesos: dict[str, float]
    ipca_12m_teto_pct: float
    cambio_var_12m_max_pct: float

    @classmethod
    def do_config(cls, config: Mapping[str, Any]) -> ParametrosGold:
        pesos = {nome: float(peso) for nome, peso in config["pesos"].items()}
        if set(pesos) != set(CRITERIOS):
            raise ValueError(
                f"os pesos do ranking.toml {sorted(pesos)} nao batem com os criterios "
                f"do prd 4.2 {sorted(CRITERIOS)}"
            )
        janelas = config["janelas"]
        return cls(
            versao_criterios=str(config["versao_criterios"]),
            populacao_min=int(config["elegibilidade"]["populacao_min"]),
            ano_base_crescimento_populacao=int(janelas["ano_base_crescimento_populacao"]),
            ano_base_crescimento_pib=int(janelas["ano_base_crescimento_pib"]),
            ano_area_territorial=int(janelas["ano_area_territorial"]),
            pesos=pesos,
            ipca_12m_teto_pct=float(config["momento"]["ipca_12m_teto_pct"]),
            cambio_var_12m_max_pct=float(config["momento"]["cambio_var_12m_max_pct"]),
        )


# --------------------------------------------------------------------------- #
# Tipos de entrada (lidos da silver) e de saida (linhas da gold)
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class Municipio:
    id_municipio: int
    nome_municipio: str
    sigla_uf: str
    nome_uf: str
    nome_regiao: str


@dataclass(frozen=True)
class Medida:
    valor: float | None
    id_resposta: int


# id_municipio -> indicador ('populacao', 'pib', 'area_km2') -> ano -> medida
FatosMunicipais = Mapping[int, Mapping[str, Mapping[int, Medida]]]
# 1o dia do mes (IPCA) ou dia (Selic, dolar) -> valor
SerieDatada = Mapping[date, float]


@dataclass(frozen=True)
class IndicadorMunicipio:
    id_municipio: int
    nome_municipio: str
    sigla_uf: str
    nome_uf: str
    nome_regiao: str
    ano_populacao: int | None
    populacao: int | None
    crescimento_pop_aa_pct: float | None
    ano_pib: int | None
    pib_mil_reais: float | None
    ano_populacao_per_capita: int | None
    pib_per_capita_reais: float | None
    pib_per_capita_media_uf_reais: float | None
    pib_per_capita_acima_media_uf: bool | None
    crescimento_pib_real_aa_pct: float | None
    area_km2: float | None
    densidade_hab_km2: float | None
    porte: str | None
    eh_elegivel: bool
    id_resposta_populacao: int | None
    id_resposta_pib: int | None


@dataclass(frozen=True)
class LinhaRanking:
    posicao_brasil: int
    posicao_uf: int
    posicao_regiao: int
    id_municipio: int
    nome_municipio: str
    sigla_uf: str
    nome_regiao: str
    pib_per_capita_reais: float
    populacao: int
    densidade_hab_km2: float
    crescimento_pop_aa_pct: float
    crescimento_pib_real_aa_pct: float
    nota_poder_compra: Decimal
    nota_mercado: Decimal
    nota_densidade: Decimal
    nota_crescimento: Decimal
    nota_dinamismo: Decimal
    nota_final: Decimal
    versao_criterios: str


@dataclass(frozen=True)
class LinhaMacro:
    mes: date
    selic_meta_fim_mes_pct: float | None
    cambio_medio_mes: float | None
    cambio_fim_mes: float | None
    ipca_mensal_pct: float | None
    ipca_12m_pct: float | None
    var_selic_12m_pp: float | None
    var_cambio_12m_pct: float | None
    teste_juros_ok: bool | None
    teste_inflacao_ok: bool | None
    teste_cambio_ok: bool | None
    sinal_momento: str | None
    eh_mes_completo: bool


# --------------------------------------------------------------------------- #
# Calculos (funcoes puras)
# --------------------------------------------------------------------------- #


def mais_recente(serie: Mapping[int, Medida]) -> tuple[int, Medida] | None:
    """O ano mais recente com valor preenchido, ou None se a serie so tem nulos."""
    anos = [ano for ano, medida in serie.items() if medida.valor is not None]
    if not anos:
        return None
    ano = max(anos)
    return ano, serie[ano]


def crescimento_anual_pct(final: float | None, inicial: float | None, anos: int) -> float | None:
    """Crescimento composto ao ano, em %. Nulo sem os dois valores positivos.

    Valor zero ou negativo nao tem raiz: o PIB municipal pode vir negativo
    (Guamare-RN, 2012, spec 4.1 item 9), e o crescimento fica nulo em vez de quebrar.
    """
    if final is None or inicial is None or anos <= 0 or final <= 0 or inicial <= 0:
        return None
    return float(((final / inicial) ** (1 / anos) - 1) * 100)


def somar_meses(mes: date, quantidade: int) -> date:
    indice = mes.year * 12 + mes.month - 1 + quantidade
    return date(indice // 12, indice % 12 + 1, 1)


def listar_meses(primeiro: date, ultimo: date) -> list[date]:
    """1o dia de cada mes, de `primeiro` a `ultimo`, inclusive."""
    meses: list[date] = []
    mes = date(primeiro.year, primeiro.month, 1)
    while mes <= ultimo:
        meses.append(mes)
        mes = somar_meses(mes, 1)
    return meses


def fator_ipca(ipca_mensal: SerieDatada, primeiro: date, ultimo: date) -> float | None:
    """Produto de (1 + ipca/100) de `primeiro` a `ultimo`. Nulo se faltar algum mes."""
    fator = 1.0
    for mes in listar_meses(primeiro, ultimo):
        if mes not in ipca_mensal:
            return None
        fator *= 1 + ipca_mensal[mes] / 100
    return fator


def ano_do_denominador(anos_com_populacao: Iterable[int], ano_pib: int) -> int | None:
    """Spec 4.2, item 3: o ano do PIB, ou o ano disponivel mais proximo e posterior."""
    candidatos = [ano for ano in anos_com_populacao if ano >= ano_pib]
    return min(candidatos) if candidatos else None


def classificar_porte(populacao: int) -> str:
    if populacao < 50_000:
        return "ate_50_mil"
    if populacao < 100_000:
        return "50_a_100_mil"
    if populacao < 500_000:
        return "100_a_500_mil"
    return "acima_500_mil"


def percent_rank(valores: Sequence[float]) -> list[float]:
    """Igual ao percent_rank() do Postgres, em ordem crescente: (rank - 1) / (n - 1).

    Empate recebe a mesma nota (o menor rank do grupo). Com um valor so, a nota e 0.
    """
    if len(valores) <= 1:
        return [0.0] * len(valores)
    ordenados = sorted(valores)
    return [bisect_left(ordenados, valor) / (len(valores) - 1) for valor in valores]


def arredondar(valor: float, casas: int) -> Decimal:
    """Arredonda "meio para cima" (78,25 -> 78,3), como se le no papel."""
    return Decimal(repr(valor)).quantize(Decimal(1).scaleb(-casas), rounding=ROUND_HALF_UP)


@dataclass(frozen=True)
class _Base:
    """Valores de um municipio antes da media da UF (que depende de todos)."""

    municipio: Municipio
    ano_populacao: int | None
    populacao: float | None
    id_resposta_populacao: int | None
    crescimento_pop: float | None
    ano_pib: int | None
    pib: float | None
    id_resposta_pib: int | None
    ano_per_capita: int | None
    populacao_per_capita: float | None
    crescimento_pib_real: float | None
    area: float | None


def _calcular_base(
    municipio: Municipio,
    series: Mapping[str, Mapping[int, Medida]],
    ipca_mensal: SerieDatada,
    params: ParametrosGold,
) -> _Base:
    populacao = series.get("populacao", {})
    pib = series.get("pib", {})
    area = series.get("area_km2", {})

    ano_pop: int | None = None
    pop: float | None = None
    id_pop: int | None = None
    crescimento_pop: float | None = None
    if (recente := mais_recente(populacao)) is not None:
        ano_pop, medida = recente
        pop, id_pop = medida.valor, medida.id_resposta
        base = params.ano_base_crescimento_populacao
        if base in populacao:
            crescimento_pop = crescimento_anual_pct(pop, populacao[base].valor, ano_pop - base)

    ano_pib: int | None = None
    valor_pib: float | None = None
    id_pib: int | None = None
    ano_pc: int | None = None
    pop_pc: float | None = None
    crescimento_pib: float | None = None
    if (recente_pib := mais_recente(pib)) is not None:
        ano_pib, medida_pib = recente_pib
        valor_pib, id_pib = medida_pib.valor, medida_pib.id_resposta
        anos_pop = [a for a, m in populacao.items() if m.valor is not None and m.valor > 0]
        ano_pc = ano_do_denominador(anos_pop, ano_pib)
        pop_pc = populacao[ano_pc].valor if ano_pc is not None else None

        base_pib = params.ano_base_crescimento_pib
        if ano_pib > base_pib and base_pib in pib:
            fator = fator_ipca(ipca_mensal, date(base_pib + 1, 1, 1), date(ano_pib, 12, 1))
            pib_base = pib[base_pib].valor
            if fator is not None and valor_pib is not None and pib_base is not None:
                # Razao real = razao nominal / inflacao do periodo, anualizada.
                crescimento_pib = crescimento_anual_pct(
                    valor_pib / fator, pib_base, ano_pib - base_pib
                )

    medida_area = area.get(params.ano_area_territorial)
    return _Base(
        municipio=municipio,
        ano_populacao=ano_pop,
        populacao=pop,
        id_resposta_populacao=id_pop,
        crescimento_pop=crescimento_pop,
        ano_pib=ano_pib,
        pib=valor_pib,
        id_resposta_pib=id_pib,
        ano_per_capita=ano_pc,
        populacao_per_capita=pop_pc,
        crescimento_pib_real=crescimento_pib,
        area=medida_area.valor if medida_area is not None else None,
    )


def calcular_indicadores(
    municipios: Iterable[Municipio],
    fatos: FatosMunicipais,
    ipca_mensal: SerieDatada,
    params: ParametrosGold,
) -> list[IndicadorMunicipio]:
    """Uma linha por municipio (gold.indicadores_municipio, spec 3.3)."""
    bases = [
        _calcular_base(m, fatos.get(m.id_municipio, {}), ipca_mensal, params) for m in municipios
    ]

    # Media da UF = soma do PIB da UF / soma da populacao do denominador (spec 3.3).
    soma_pib: dict[str, float] = defaultdict(float)
    soma_pop: dict[str, float] = defaultdict(float)
    for b in bases:
        if b.pib is not None and b.populacao_per_capita:
            soma_pib[b.municipio.sigla_uf] += b.pib
            soma_pop[b.municipio.sigla_uf] += b.populacao_per_capita

    indicadores: list[IndicadorMunicipio] = []
    for b in bases:
        m = b.municipio
        per_capita = (
            b.pib * 1000 / b.populacao_per_capita
            if b.pib is not None and b.populacao_per_capita
            else None
        )
        media_uf = (
            soma_pib[m.sigla_uf] * 1000 / soma_pop[m.sigla_uf] if soma_pop[m.sigla_uf] else None
        )
        densidade = b.populacao / b.area if b.populacao is not None and b.area else None
        populacao = int(b.populacao) if b.populacao is not None else None
        notas_preenchidas = None not in (
            per_capita,
            populacao,
            densidade,
            b.crescimento_pop,
            b.crescimento_pib_real,
        )
        indicadores.append(
            IndicadorMunicipio(
                id_municipio=m.id_municipio,
                nome_municipio=m.nome_municipio,
                sigla_uf=m.sigla_uf,
                nome_uf=m.nome_uf,
                nome_regiao=m.nome_regiao,
                ano_populacao=b.ano_populacao,
                populacao=populacao,
                crescimento_pop_aa_pct=b.crescimento_pop,
                ano_pib=b.ano_pib,
                pib_mil_reais=b.pib,
                ano_populacao_per_capita=b.ano_per_capita,
                pib_per_capita_reais=per_capita,
                pib_per_capita_media_uf_reais=media_uf,
                pib_per_capita_acima_media_uf=(
                    per_capita > media_uf
                    if per_capita is not None and media_uf is not None
                    else None
                ),
                crescimento_pib_real_aa_pct=b.crescimento_pib_real,
                area_km2=b.area,
                densidade_hab_km2=densidade,
                porte=classificar_porte(populacao) if populacao is not None else None,
                eh_elegivel=(
                    populacao is not None
                    and populacao >= params.populacao_min
                    and notas_preenchidas
                ),
                id_resposta_populacao=b.id_resposta_populacao,
                id_resposta_pib=b.id_resposta_pib,
            )
        )
    return indicadores


def calcular_ranking(
    indicadores: Iterable[IndicadorMunicipio], params: ParametrosGold
) -> list[LinhaRanking]:
    """Notas por percentil entre os elegiveis e nota final ponderada (prd 4.2).

    A nota final usa as notas sem arredondar e so depois e arredondada. A ordem e pela
    nota final arredondada (a que aparece na tela) e, no empate, pela maior populacao.
    """
    elegiveis = [i for i in indicadores if i.eh_elegivel]
    if not elegiveis:
        return []

    notas: dict[str, list[float]] = {}
    for criterio, coluna in CRITERIOS.items():
        valores = [float(cast(float, getattr(i, coluna))) for i in elegiveis]
        notas[criterio] = [p * 100 for p in percent_rank(valores)]

    linhas: list[tuple[IndicadorMunicipio, dict[str, Decimal], Decimal]] = []
    for posicao, indicador in enumerate(elegiveis):
        finais = {c: notas[c][posicao] for c in CRITERIOS}
        ponderada = sum(params.pesos[c] * finais[c] for c in CRITERIOS)
        linhas.append(
            (indicador, {c: arredondar(v, 1) for c, v in finais.items()}, arredondar(ponderada, 1))
        )
    linhas.sort(key=lambda x: (-x[2], -cast(int, x[0].populacao), x[0].id_municipio))

    contador_uf: dict[str, int] = defaultdict(int)
    contador_regiao: dict[str, int] = defaultdict(int)
    ranking: list[LinhaRanking] = []
    for posicao_brasil, (i, nota, nota_final) in enumerate(linhas, start=1):
        contador_uf[i.sigla_uf] += 1
        contador_regiao[i.nome_regiao] += 1
        ranking.append(
            LinhaRanking(
                posicao_brasil=posicao_brasil,
                posicao_uf=contador_uf[i.sigla_uf],
                posicao_regiao=contador_regiao[i.nome_regiao],
                id_municipio=i.id_municipio,
                nome_municipio=i.nome_municipio,
                sigla_uf=i.sigla_uf,
                nome_regiao=i.nome_regiao,
                pib_per_capita_reais=cast(float, i.pib_per_capita_reais),
                populacao=cast(int, i.populacao),
                densidade_hab_km2=cast(float, i.densidade_hab_km2),
                crescimento_pop_aa_pct=cast(float, i.crescimento_pop_aa_pct),
                crescimento_pib_real_aa_pct=cast(float, i.crescimento_pib_real_aa_pct),
                nota_poder_compra=nota["poder_compra"],
                nota_mercado=nota["mercado"],
                nota_densidade=nota["densidade"],
                nota_crescimento=nota["crescimento"],
                nota_dinamismo=nota["dinamismo"],
                nota_final=nota_final,
                versao_criterios=params.versao_criterios,
            )
        )
    return ranking


def _por_mes(serie: SerieDatada) -> dict[date, list[tuple[date, float]]]:
    meses: dict[date, list[tuple[date, float]]] = defaultdict(list)
    for dia, valor in serie.items():
        meses[date(dia.year, dia.month, 1)].append((dia, valor))
    return meses


def classificar_momento(testes: Sequence[bool | None]) -> str | None:
    """prd 4.3: 3 testes = favoravel, 2 = neutro, 0 ou 1 = cautela. Faltou um: nulo."""
    if any(t is None for t in testes):
        return None
    aprovados = sum(1 for t in testes if t)
    if aprovados == 3:
        return "favoravel"
    return "neutro" if aprovados == 2 else "cautela"


def calcular_contexto_macro(
    selic: SerieDatada,
    cambio: SerieDatada,
    ipca_mensal: SerieDatada,
    params: ParametrosGold,
    hoje: date,
) -> list[LinhaMacro]:
    """Uma linha por mes, de jan/2020 ate o mes de `hoje` (gold.contexto_macro, spec 3.3)."""
    selic_mes = {m: max(pontos)[1] for m, pontos in _por_mes(selic).items()}
    cambio_pontos = _por_mes(cambio)
    cambio_medio = {m: sum(v for _, v in p) / len(p) for m, p in cambio_pontos.items()}
    cambio_fim = {m: max(p)[1] for m, p in cambio_pontos.items()}
    mes_corrente = date(hoje.year, hoje.month, 1)

    linhas: list[LinhaMacro] = []
    for mes in listar_meses(MES_INICIAL_MACRO, mes_corrente):
        ha_12_meses = somar_meses(mes, -12)
        fator_12m = fator_ipca(ipca_mensal, somar_meses(mes, -11), mes)
        ipca_12m = (fator_12m - 1) * 100 if fator_12m is not None else None
        var_selic = (
            selic_mes[mes] - selic_mes[ha_12_meses]
            if mes in selic_mes and ha_12_meses in selic_mes
            else None
        )
        var_cambio = (
            (cambio_medio[mes] / cambio_medio[ha_12_meses] - 1) * 100
            if mes in cambio_medio and cambio_medio.get(ha_12_meses)
            else None
        )
        teste_juros = var_selic <= 0 if var_selic is not None else None
        teste_inflacao = ipca_12m <= params.ipca_12m_teto_pct if ipca_12m is not None else None
        teste_cambio = (
            var_cambio <= params.cambio_var_12m_max_pct if var_cambio is not None else None
        )
        linhas.append(
            LinhaMacro(
                mes=mes,
                selic_meta_fim_mes_pct=selic_mes.get(mes),
                cambio_medio_mes=cambio_medio.get(mes),
                cambio_fim_mes=cambio_fim.get(mes),
                ipca_mensal_pct=ipca_mensal.get(mes),
                ipca_12m_pct=ipca_12m,
                var_selic_12m_pp=var_selic,
                var_cambio_12m_pct=var_cambio,
                teste_juros_ok=teste_juros,
                teste_inflacao_ok=teste_inflacao,
                teste_cambio_ok=teste_cambio,
                sinal_momento=classificar_momento((teste_juros, teste_inflacao, teste_cambio)),
                eh_mes_completo=mes < mes_corrente,
            )
        )
    return linhas


# --------------------------------------------------------------------------- #
# Leitura da silver
# --------------------------------------------------------------------------- #


def ler_municipios(conn: Connection) -> list[Municipio]:
    linhas = conn.execute(
        text(
            "select m.id_municipio, m.nome_municipio, u.sigla_uf, u.nome_uf, r.nome_regiao "
            "from silver.dim_municipio m "
            "join silver.dim_uf u using (id_uf) "
            "join silver.dim_regiao r using (id_regiao) "
            "order by m.id_municipio"
        )
    ).all()
    return [Municipio(int(a), str(b), str(c), str(d), str(e)) for a, b, c, d, e in linhas]


def ler_fatos_municipais(conn: Connection) -> dict[int, dict[str, dict[int, Medida]]]:
    fatos: dict[int, dict[str, dict[int, Medida]]] = defaultdict(lambda: defaultdict(dict))
    linhas = conn.execute(
        text(
            "select id_municipio, indicador, ano, valor, id_resposta_bronze "
            "from silver.fato_indicador_municipal"
        )
    )
    for id_municipio, indicador, ano, valor, id_resposta in linhas:
        fatos[int(id_municipio)][str(indicador)][int(ano)] = Medida(
            float(valor) if valor is not None else None, int(id_resposta)
        )
    return fatos


def ler_serie_macro(conn: Connection, indicador: str) -> dict[date, float]:
    linhas = conn.execute(
        text(
            "select data, valor from silver.fato_indicador_macro "
            "where indicador = :indicador and valor is not null"
        ),
        {"indicador": indicador},
    )
    return {data: float(valor) for data, valor in linhas}


# --------------------------------------------------------------------------- #
# Gravacao e checagens
# --------------------------------------------------------------------------- #


def _para_csv(linhas: Iterable[tuple[Any, ...]]) -> io.StringIO:
    buffer = io.StringIO()
    escritor = csv.writer(buffer)
    for linha in linhas:
        # None vira campo vazio sem aspas, que o COPY CSV le como NULL.
        escritor.writerow(["" if v is None else v for v in linha])
    buffer.seek(0)
    return buffer


def substituir_tabela(
    conn: Connection, tabela: str, linhas: Sequence[IndicadorMunicipio | LinhaRanking | LinhaMacro]
) -> int:
    """Apaga a tabela da gold e grava as linhas novas com COPY (spec 4.2, item 1).

    Roda dentro da transacao da carga: quem le a gold ve a versao anterior ate o commit.
    O Postgres arredonda cada numero para as casas da coluna.
    """
    conn.execute(text(f"delete from gold.{tabela}"))
    if not linhas:
        return 0
    colunas = ", ".join(f.name for f in fields(linhas[0]))
    cursor = cast(Any, conn.connection.driver_connection).cursor()
    cursor.copy_expert(
        f"copy gold.{tabela} ({colunas}) from stdin with (format csv)",
        _para_csv(astuple(linha) for linha in linhas),
    )
    return len(linhas)


CHECAGENS: dict[str, str] = {
    "indicadores_municipio com a mesma quantidade da dim_municipio": """
        select (select count(*) from gold.indicadores_municipio)
             - (select count(*) from silver.dim_municipio)
    """,
    "ranking_expansao com todos os elegiveis": """
        select (select count(*) from gold.ranking_expansao)
             - (select count(*) from gold.indicadores_municipio where eh_elegivel)
    """,
    "ranking_expansao vazio": """
        select case when exists (select 1 from gold.ranking_expansao) then 0 else 1 end
    """,
    "posicao_brasil fora da sequencia 1..n": """
        select count(*) from (
            select posicao_brasil, row_number() over (order by posicao_brasil) as esperado
            from gold.ranking_expansao) p
        where posicao_brasil <> esperado
    """,
    "nota fora de 0 a 100": """
        select count(*) from gold.ranking_expansao
        where least(nota_poder_compra, nota_mercado, nota_densidade, nota_crescimento,
                    nota_dinamismo, nota_final) < 0
           or greatest(nota_poder_compra, nota_mercado, nota_densidade, nota_crescimento,
                       nota_dinamismo, nota_final) > 100
    """,
    "contexto_macro com mes faltando": """
        select count(*) from (
            select mes, lag(mes) over (order by mes) as anterior from gold.contexto_macro) m
        where anterior is not null and mes <> (anterior + interval '1 month')::date
    """,
}


def checar_qualidade(conn: Connection) -> None:
    falhas = []
    for nome, sql in CHECAGENS.items():
        problemas = int(conn.execute(text(sql)).scalar_one())
        if problemas != 0:
            falhas.append(f"{nome}: {problemas}")
    if falhas:
        raise ErroQualidadeGold("checagens da gold falharam: " + "; ".join(falhas))
    logger.info("gold: %d checagens de qualidade passaram", len(CHECAGENS))


# --------------------------------------------------------------------------- #
# Orquestracao
# --------------------------------------------------------------------------- #


def carregar_gold(
    engine: Engine, config: Mapping[str, Any], hoje: date | None = None
) -> dict[str, int]:
    """Silver -> gold numa transacao. A gold e sempre recalculada inteira (spec 5)."""
    params = ParametrosGold.do_config(config)
    hoje = hoje or datetime.now(FUSO_BRASILIA).date()
    totais: dict[str, int] = {}
    with engine.begin() as conn:
        inicio = time.perf_counter()
        municipios = ler_municipios(conn)
        fatos = ler_fatos_municipais(conn)
        ipca = ler_serie_macro(conn, "ipca_mensal")
        selic = ler_serie_macro(conn, "selic_meta")
        cambio = ler_serie_macro(conn, "cambio_dolar")
        logger.info(
            "gold <- silver | %d municipios, %d com fatos, IPCA %s a %s | %.1fs",
            len(municipios),
            len(fatos),
            min(ipca, default=None),
            max(ipca, default=None),
            time.perf_counter() - inicio,
        )

        inicio = time.perf_counter()
        indicadores = calcular_indicadores(municipios, fatos, ipca, params)
        totais["indicadores_municipio"] = substituir_tabela(
            conn, "indicadores_municipio", indicadores
        )
        ranking = calcular_ranking(indicadores, params)
        totais["ranking_expansao"] = substituir_tabela(conn, "ranking_expansao", ranking)
        macro = calcular_contexto_macro(selic, cambio, ipca, params, hoje)
        totais["contexto_macro"] = substituir_tabela(conn, "contexto_macro", macro)
        logger.info(
            "gold -> %s | criterios %s | %.1fs",
            ", ".join(f"{t}: {n} linhas" for t, n in totais.items()),
            params.versao_criterios,
            time.perf_counter() - inicio,
        )

        checar_qualidade(conn)

    for linha in ranking[:5]:
        logger.info(
            "gold: %d. %s-%s (nota %s)",
            linha.posicao_brasil,
            linha.nome_municipio,
            linha.sigla_uf,
            linha.nota_final,
        )
    return totais
