"""Bronze -> silver (spec.md secoes 3.2 e 4.1).

Duas partes:
- funcoes puras (conversao e achatamento), testadas com as amostras, sem banco;
- carga: le a bronze, grava com upsert e roda as checagens de qualidade, tudo numa
  transacao so. Se uma checagem falha, nada da silver muda.
"""

from __future__ import annotations

import csv
import io
import logging
import time
from collections.abc import Callable, Iterable, Iterator, Sequence
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from decimal import Decimal, InvalidOperation
from typing import Any, NamedTuple, cast

from sqlalchemy import Connection, Engine, text

from src.ingestao import bcb, ibge

logger = logging.getLogger(__name__)

Linha = tuple[Any, ...]

# O Brasil nao tem horario de verao desde 2019: UTC-3 fixo dispensa o banco de fusos.
FUSO_BRASILIA = timezone(timedelta(hours=-3))
# Simbolos do IBGE no lugar de numero (docs/exploracao_apis.md). Viram nulo.
SIMBOLOS_AUSENTE = frozenset({"...", "..", "-", "X"})
CALENDARIO_INICIO = date(2001, 1, 1)
CALENDARIO_FIM = date(2030, 12, 31)
NOMES_MES = (
    "janeiro",
    "fevereiro",
    "marco",
    "abril",
    "maio",
    "junho",
    "julho",
    "agosto",
    "setembro",
    "outubro",
    "novembro",
    "dezembro",
)

# (agregado, variavel) -> (indicador, unidade)
INDICADORES_MUNICIPAIS: dict[tuple[int, int], tuple[str, str]] = {
    ibge.POPULACAO: ("populacao", "pessoas"),
    ibge.PIB: ("pib", "mil_reais"),
    ibge.AREA: ("area_km2", "km2"),
}
# codigo SGS -> (indicador, unidade)
INDICADORES_BCB: dict[int, tuple[str, str]] = {
    bcb.SERIES["selic_meta"]: ("selic_meta", "pct_aa"),
    bcb.SERIES["cambio_dolar"]: ("cambio_dolar", "reais_por_dolar"),
}

COLUNAS_REGIAO = ("id_regiao", "sigla_regiao", "nome_regiao")
COLUNAS_UF = ("id_uf", "sigla_uf", "nome_uf", "id_regiao")
COLUNAS_MUNICIPIO = (
    "id_municipio",
    "nome_municipio",
    "id_uf",
    "id_regiao_imediata",
    "nome_regiao_imediata",
    "id_regiao_intermediaria",
    "nome_regiao_intermediaria",
    "id_resposta_bronze",
)
COLUNAS_CALENDARIO = (
    "data",
    "ano",
    "trimestre",
    "mes",
    "ano_mes",
    "nome_mes",
    "dia_semana_iso",
    "eh_dia_util",
)
COLUNAS_FATO_MUNICIPAL = (
    "id_municipio",
    "ano",
    "data_referencia",
    "indicador",
    "valor",
    "unidade",
    "id_agregado",
    "id_variavel",
    "id_resposta_bronze",
)
COLUNAS_FATO_MACRO = (
    "data",
    "indicador",
    "valor",
    "unidade",
    "fonte",
    "codigo_origem",
    "id_resposta_bronze",
)


class ErroConversao(ValueError):
    """Valor da API que nao e numero, data ou periodo valido."""


class ErroQualidade(Exception):
    """Uma checagem do spec 4.1 (item 9) falhou."""


# --------------------------------------------------------------------------- #
# Conversoes
# --------------------------------------------------------------------------- #


def converter_valor(texto: str) -> Decimal | None:
    """Texto da API -> numero. Simbolo de ausencia do IBGE -> None. Outro texto -> erro."""
    limpo = texto.strip()
    if limpo in SIMBOLOS_AUSENTE:
        return None
    try:
        valor = Decimal(limpo)
    except InvalidOperation as err:
        raise ErroConversao(f"valor nao numerico: {texto!r}") from err
    if not valor.is_finite():
        raise ErroConversao(f"valor nao numerico: {texto!r}")
    return valor


def converter_data_bcb(texto: str) -> date:
    """'24/11/2026' -> date(2026, 11, 24)."""
    try:
        return datetime.strptime(texto, "%d/%m/%Y").date()
    except ValueError as err:
        raise ErroConversao(f"data do BCB invalida: {texto!r}") from err


def converter_periodo_ibge(periodo: str) -> date:
    """'2026' -> 01/01/2026; '202610' -> 01/10/2026."""
    if periodo.isdigit() and len(periodo) == 4:
        return date(int(periodo), 1, 1)
    if periodo.isdigit() and len(periodo) == 6:
        try:
            return date(int(periodo[:4]), int(periodo[4:]), 1)
        except ValueError as err:
            raise ErroConversao(f"periodo do IBGE invalido: {periodo!r}") from err
    raise ErroConversao(f"periodo do IBGE invalido: {periodo!r}")


# --------------------------------------------------------------------------- #
# Achatamento (payload da bronze -> linhas da silver)
# --------------------------------------------------------------------------- #


class ValorAgregado(NamedTuple):
    id_localidade: int
    periodo: str
    valor: Decimal | None


def achatar_agregado(payload: Any) -> Iterator[ValorAgregado]:
    """[variavel] -> resultados -> series -> serie {periodo: valor}: uma linha por par."""
    for variavel in payload:
        for resultado in variavel["resultados"]:
            for serie in resultado["series"]:
                id_localidade = int(serie["localidade"]["id"])
                for periodo, valor in serie["serie"].items():
                    yield ValorAgregado(id_localidade, periodo, converter_valor(valor))


def linhas_regiao(payload: Any) -> Iterator[Linha]:
    for regiao in payload:
        yield (int(regiao["id"]), regiao["sigla"], regiao["nome"])


def linhas_uf(payload: Any) -> Iterator[Linha]:
    for uf in payload:
        yield (int(uf["id"]), uf["sigla"], uf["nome"], int(uf["regiao"]["id"]))


def linhas_municipio(payload: Any, id_resposta: int) -> Iterator[Linha]:
    """A UF vem de regiao-imediata -> regiao-intermediaria -> UF (spec 4.1, item 5).

    `microrregiao` nao e usada: chega nula em municipio criado depois de 2017.
    """
    for municipio in payload:
        imediata = municipio["regiao-imediata"]
        intermediaria = imediata["regiao-intermediaria"]
        id_municipio = int(municipio["id"])
        id_uf = int(intermediaria["UF"]["id"])
        if str(id_municipio)[:2] != str(id_uf):
            raise ErroConversao(f"municipio {id_municipio} nao comeca com o codigo da UF {id_uf}")
        yield (
            id_municipio,
            municipio["nome"],
            id_uf,
            int(imediata["id"]),
            imediata["nome"],
            int(intermediaria["id"]),
            intermediaria["nome"],
            id_resposta,
        )


def linhas_fato_municipal(
    payload: Any, agregado: int, variavel: int, id_resposta: int
) -> Iterator[Linha]:
    indicador, unidade = INDICADORES_MUNICIPAIS[(agregado, variavel)]
    for item in achatar_agregado(payload):
        if len(item.periodo) != 4:
            raise ErroConversao(
                f"agregado {agregado}: periodo anual esperado, veio {item.periodo!r}"
            )
        data_referencia = converter_periodo_ibge(item.periodo)
        yield (
            item.id_localidade,
            data_referencia.year,
            data_referencia,
            indicador,
            item.valor,
            unidade,
            agregado,
            variavel,
            id_resposta,
        )


def linhas_ipca(payload: Any, id_resposta: int) -> Iterator[Linha]:
    agregado, variavel = ibge.IPCA_MENSAL
    for item in achatar_agregado(payload):
        if len(item.periodo) != 6:
            raise ErroConversao(f"IPCA: periodo mensal esperado, veio {item.periodo!r}")
        yield (
            converter_periodo_ibge(item.periodo),
            "ipca_mensal",
            item.valor,
            "pct_mes",
            "IBGE",
            f"{agregado}/{variavel}",
            id_resposta,
        )


def linhas_bcb(payload: Any, codigo: int, id_resposta: int, data_limite: date) -> Iterator[Linha]:
    """Serie do SGS. Descarta datas depois de `data_limite` (a Selic traz datas futuras)."""
    indicador, unidade = INDICADORES_BCB[codigo]
    for ponto in payload:
        data = converter_data_bcb(ponto["data"])
        if data > data_limite:
            continue
        yield (
            data,
            indicador,
            converter_valor(ponto["valor"]),
            unidade,
            "BCB",
            str(codigo),
            id_resposta,
        )


def gerar_calendario(inicio: date = CALENDARIO_INICIO, fim: date = CALENDARIO_FIM) -> list[Linha]:
    linhas: list[Linha] = []
    dia = inicio
    while dia <= fim:
        linhas.append(
            (
                dia,
                dia.year,
                (dia.month - 1) // 3 + 1,
                dia.month,
                dia.year * 100 + dia.month,
                NOMES_MES[dia.month - 1],
                dia.isoweekday(),
                dia.isoweekday() <= 5,
            )
        )
        dia += timedelta(days=1)
    return linhas


def deduplicar(
    linhas: Iterable[Linha], indices_chave: Sequence[int], indice_id_resposta: int | None
) -> list[Linha]:
    """Uma linha por chave. Em conflito, fica a da resposta mais nova (maior id_resposta)."""
    por_chave: dict[tuple[Any, ...], Linha] = {}
    for linha in linhas:
        chave = tuple(linha[i] for i in indices_chave)
        atual = por_chave.get(chave)
        if (
            atual is None
            or indice_id_resposta is None
            or linha[indice_id_resposta] >= atual[indice_id_resposta]
        ):
            por_chave[chave] = linha
    return list(por_chave.values())


# --------------------------------------------------------------------------- #
# Leitura da bronze
# --------------------------------------------------------------------------- #


@dataclass(frozen=True)
class RespostaBronze:
    id_resposta: int
    fonte: str
    endpoint: str
    parametros: dict[str, Any]
    ingerido_em: datetime


def ler_respostas_vigentes(conn: Connection, depois_de: int, ate: int) -> list[RespostaBronze]:
    """Para cada fonte + endpoint + parametros, a resposta mais nova (spec 4.1, item 1)."""
    linhas = conn.execute(
        text(
            "select distinct on (fonte, endpoint, parametros) "
            "id_resposta, fonte, endpoint, parametros, ingerido_em "
            "from bronze.resposta_api "
            "where id_resposta > :depois_de and id_resposta <= :ate "
            "order by fonte, endpoint, parametros, ingerido_em desc, id_resposta desc"
        ),
        {"depois_de": depois_de, "ate": ate},
    ).all()
    respostas = [RespostaBronze(*linha) for linha in linhas]
    return sorted(respostas, key=lambda r: r.id_resposta)


def ler_payload(conn: Connection, id_resposta: int) -> Any:
    return conn.execute(
        text("select payload from bronze.resposta_api where id_resposta = :id"),
        {"id": id_resposta},
    ).scalar_one()


# --------------------------------------------------------------------------- #
# Destinos: o que cada tabela le da bronze e como gera as linhas
# --------------------------------------------------------------------------- #


def _eh_agregado(resposta: RespostaBronze, agregados: Iterable[int]) -> bool:
    return resposta.endpoint == ibge.ENDPOINT_AGREGADO and int(
        resposta.parametros["agregado"]
    ) in set(agregados)


def _gerar_fato_municipal(resposta: RespostaBronze, payload: Any) -> Iterator[Linha]:
    agregado = int(resposta.parametros["agregado"])
    variavel = int(resposta.parametros["variavel"])
    return linhas_fato_municipal(payload, agregado, variavel, resposta.id_resposta)


def _gerar_fato_macro(resposta: RespostaBronze, payload: Any) -> Iterator[Linha]:
    if resposta.fonte == bcb.FONTE:
        # Spec 4.1, item 6: so datas ate o dia da ingestao.
        data_limite = resposta.ingerido_em.astimezone(FUSO_BRASILIA).date()
        codigo = int(resposta.parametros["codigo"])
        return linhas_bcb(payload, codigo, resposta.id_resposta, data_limite)
    return linhas_ipca(payload, resposta.id_resposta)


@dataclass(frozen=True)
class Destino:
    tabela: str
    colunas: tuple[str, ...]
    chave: tuple[str, ...]
    seleciona: Callable[[RespostaBronze], bool]
    gerar: Callable[[RespostaBronze, Any], Iterable[Linha]]

    @property
    def tem_linhagem(self) -> bool:
        return "id_resposta_bronze" in self.colunas


# Na ordem das chaves estrangeiras.
DESTINOS: tuple[Destino, ...] = (
    Destino(
        "dim_regiao",
        COLUNAS_REGIAO,
        ("id_regiao",),
        lambda r: r.endpoint == ibge.ENDPOINT_REGIOES,
        lambda r, p: linhas_regiao(p),
    ),
    Destino(
        "dim_uf",
        COLUNAS_UF,
        ("id_uf",),
        lambda r: r.endpoint == ibge.ENDPOINT_ESTADOS,
        lambda r, p: linhas_uf(p),
    ),
    Destino(
        "dim_municipio",
        COLUNAS_MUNICIPIO,
        ("id_municipio",),
        lambda r: r.endpoint == ibge.ENDPOINT_MUNICIPIOS,
        lambda r, p: linhas_municipio(p, r.id_resposta),
    ),
    Destino(
        "fato_indicador_municipal",
        COLUNAS_FATO_MUNICIPAL,
        ("id_municipio", "ano", "indicador"),
        lambda r: _eh_agregado(r, (a for a, _ in INDICADORES_MUNICIPAIS)),
        _gerar_fato_municipal,
    ),
    Destino(
        "fato_indicador_macro",
        COLUNAS_FATO_MACRO,
        ("data", "indicador"),
        lambda r: r.fonte == bcb.FONTE or _eh_agregado(r, (ibge.IPCA_MENSAL[0],)),
        _gerar_fato_macro,
    ),
)


# --------------------------------------------------------------------------- #
# Gravacao
# --------------------------------------------------------------------------- #


def _para_csv(linhas: Iterable[Linha]) -> io.StringIO:
    buffer = io.StringIO()
    escritor = csv.writer(buffer)
    for linha in linhas:
        # None vira campo vazio sem aspas, que o COPY CSV le como NULL.
        escritor.writerow(["" if v is None else v for v in linha])
    buffer.seek(0)
    return buffer


def gravar(
    conn: Connection,
    tabela: str,
    colunas: Sequence[str],
    chave: Sequence[str],
    linhas: list[Linha],
) -> int:
    """COPY para uma tabela temporaria e INSERT ... ON CONFLICT na silver.

    Com linhagem, a linha so e atualizada se vier de uma resposta igual ou mais nova.
    Sem colunas fora da chave a atualizar (calendario), o conflito e ignorado.
    """
    if not linhas:
        return 0
    lista = ", ".join(colunas)
    temporaria = f"tmp_{tabela}"
    conn.execute(
        text(
            f"create temp table {temporaria} on commit drop as "
            f"select {lista} from silver.{tabela} with no data"
        )
    )
    cursor = cast(Any, conn.connection.driver_connection).cursor()
    cursor.copy_expert(
        f"copy {temporaria} ({lista}) from stdin with (format csv)", _para_csv(linhas)
    )

    atualizaveis = [c for c in colunas if c not in chave]
    if tabela == "dim_calendario" or not atualizaveis:
        conflito = "do nothing"
    else:
        sets = [f"{c} = excluded.{c}" for c in atualizaveis]
        condicao = ""
        if "id_resposta_bronze" in colunas:
            sets.append("carregado_em = now()")
            condicao = f" where excluded.id_resposta_bronze >= silver.{tabela}.id_resposta_bronze"
        conflito = f"do update set {', '.join(sets)}{condicao}"

    resultado = conn.execute(
        text(
            f"insert into silver.{tabela} ({lista}) select {lista} from {temporaria} "
            f"on conflict ({', '.join(chave)}) {conflito}"
        )
    )
    conn.execute(text(f"drop table {temporaria}"))
    return int(resultado.rowcount)


def ler_marca_dagua(conn: Connection, tabela: str) -> int:
    valor = conn.execute(
        text("select ultimo_id_resposta from silver.controle_carga where tabela_destino = :t"),
        {"t": tabela},
    ).scalar_one_or_none()
    return int(valor) if valor is not None else 0


def gravar_marca_dagua(conn: Connection, tabela: str, ultimo_id: int) -> None:
    conn.execute(
        text(
            "insert into silver.controle_carga (tabela_destino, ultimo_id_resposta) "
            "values (:t, :id) on conflict (tabela_destino) do update set "
            "ultimo_id_resposta = greatest(silver.controle_carga.ultimo_id_resposta, "
            "excluded.ultimo_id_resposta), atualizado_em = now()"
        ),
        {"t": tabela, "id": ultimo_id},
    )


# --------------------------------------------------------------------------- #
# Checagens (spec 4.1, item 9)
# --------------------------------------------------------------------------- #


def checar_orfaos(conn: Connection, linhas: list[Linha]) -> None:
    """Nenhum fato com municipio fora da dimensao. Checado antes de gravar, para dar nome."""
    existentes = set(conn.execute(text("select id_municipio from silver.dim_municipio")).scalars())
    orfaos = sorted({linha[0] for linha in linhas} - existentes)
    if orfaos:
        raise ErroQualidade(
            f"{len(orfaos)} municipio(s) nos fatos fora da dim_municipio: {orfaos[:10]}"
        )


CHECAGENS: dict[str, str] = {
    "dim_municipio com a mesma quantidade da API": """
        select (select count(*) from silver.dim_municipio) - coalesce((
            select jsonb_array_length(payload) from bronze.resposta_api
            where endpoint = '/v1/localidades/municipios'
            order by ingerido_em desc, id_resposta desc limit 1), 0)
    """,
    "fatos municipais sem municipio na dimensao": """
        select count(*) from silver.fato_indicador_municipal f
        left join silver.dim_municipio d using (id_municipio)
        where d.id_municipio is null
    """,
    "populacao menor ou igual a zero": """
        select count(*) from silver.fato_indicador_municipal
        where indicador = 'populacao' and valor <= 0
    """,
    "area menor ou igual a zero": """
        select count(*) from silver.fato_indicador_municipal
        where indicador = 'area_km2' and valor <= 0
    """,
    "chave duplicada nos fatos municipais": """
        select count(*) from (select 1 from silver.fato_indicador_municipal
        group by id_municipio, ano, indicador having count(*) > 1) d
    """,
    "chave duplicada nos fatos macro": """
        select count(*) from (select 1 from silver.fato_indicador_macro
        group by data, indicador having count(*) > 1) d
    """,
}


def checar_qualidade(conn: Connection) -> None:
    falhas = []
    for nome, sql in CHECAGENS.items():
        problemas = int(conn.execute(text(sql)).scalar_one())
        if problemas != 0:
            falhas.append(f"{nome}: {problemas}")
    if falhas:
        raise ErroQualidade("checagens da silver falharam: " + "; ".join(falhas))
    logger.info("silver: %d checagens de qualidade passaram", len(CHECAGENS))

    # PIB <= 0 e dado oficial possivel (ex.: Guamare-RN, 2012: -19.046 mil R$, polo de
    # petroleo). Nao bloqueia; fica registrado no log para quem for olhar a gold.
    pib_nao_positivo = conn.execute(
        text(
            "select id_municipio, ano, valor from silver.fato_indicador_municipal "
            "where indicador = 'pib' and valor <= 0 order by ano, id_municipio"
        )
    ).all()
    if pib_nao_positivo:
        logger.warning(
            "silver: %d PIB(s) municipal(is) <= 0 mantidos como vieram do IBGE: %s",
            len(pib_nao_positivo),
            [tuple(str(v) for v in linha) for linha in pib_nao_positivo[:10]],
        )


# --------------------------------------------------------------------------- #
# Orquestracao
# --------------------------------------------------------------------------- #


def carregar_silver(engine: Engine, completo: bool = False) -> dict[str, int]:
    """Bronze -> silver numa transacao. `completo` ignora a marca d'agua e reprocessa tudo."""
    totais: dict[str, int] = {}
    with engine.begin() as conn:
        ate = int(
            conn.execute(
                text("select coalesce(max(id_resposta), 0) from bronze.resposta_api")
            ).scalar_one()
        )
        inicio = time.perf_counter()
        totais["dim_calendario"] = gravar(
            conn, "dim_calendario", COLUNAS_CALENDARIO, ("data",), gerar_calendario()
        )
        logger.info(
            "silver <- calendario | %s a %s | %d linhas novas | %.1fs",
            CALENDARIO_INICIO,
            CALENDARIO_FIM,
            totais["dim_calendario"],
            time.perf_counter() - inicio,
        )

        for destino in DESTINOS:
            inicio = time.perf_counter()
            depois_de = 0 if completo else ler_marca_dagua(conn, destino.tabela)
            respostas = [
                r for r in ler_respostas_vigentes(conn, depois_de, ate) if destino.seleciona(r)
            ]
            linhas: list[Linha] = []
            for resposta in respostas:
                linhas.extend(destino.gerar(resposta, ler_payload(conn, resposta.id_resposta)))
            indices_chave = [destino.colunas.index(c) for c in destino.chave]
            indice_id = (
                destino.colunas.index("id_resposta_bronze") if destino.tem_linhagem else None
            )
            linhas = deduplicar(linhas, indices_chave, indice_id)
            if destino.tabela == "fato_indicador_municipal":
                checar_orfaos(conn, linhas)

            totais[destino.tabela] = gravar(
                conn, destino.tabela, destino.colunas, destino.chave, linhas
            )
            gravar_marca_dagua(conn, destino.tabela, ate)
            logger.info(
                "silver <- %s | bronze id_resposta %d a %d (%d respostas) | "
                "%d linhas lidas, %d gravadas | %.1fs",
                destino.tabela,
                depois_de + 1,
                ate,
                len(respostas),
                len(linhas),
                totais[destino.tabela],
                time.perf_counter() - inicio,
            )

        checar_qualidade(conn)
    return totais
