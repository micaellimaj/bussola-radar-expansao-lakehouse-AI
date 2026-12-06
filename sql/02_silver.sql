-- Etapa 4: camada silver em modelo estrela. Idempotente: pode rodar mais de uma vez.
-- Spec: secao 3.2. Rodar primeiro na branch dev do Neon, depois na production.

create schema if not exists silver;

create table if not exists silver.dim_regiao (
    id_regiao     smallint primary key,
    sigla_regiao  text not null,
    nome_regiao   text not null
);

create table if not exists silver.dim_uf (
    id_uf      smallint primary key,
    sigla_uf   char(2) not null unique,
    nome_uf    text not null,
    id_regiao  smallint not null references silver.dim_regiao (id_regiao)
);

create table if not exists silver.dim_municipio (
    id_municipio               integer primary key,
    nome_municipio             text not null,
    id_uf                      smallint not null references silver.dim_uf (id_uf),
    id_regiao_imediata         integer not null,
    nome_regiao_imediata       text not null,
    id_regiao_intermediaria    integer not null,
    nome_regiao_intermediaria  text not null,
    id_resposta_bronze         bigint not null,
    carregado_em               timestamptz not null default now()
);

-- Gerada por codigo, de 01/01/2001 a 31/12/2030.
create table if not exists silver.dim_calendario (
    data            date primary key,
    ano             smallint not null,
    trimestre       smallint not null,
    mes             smallint not null,
    ano_mes         integer not null,
    nome_mes        text not null,
    dia_semana_iso  smallint not null,
    eh_dia_util     boolean not null
);

-- Formato longo: uma linha por municipio, ano e indicador.
create table if not exists silver.fato_indicador_municipal (
    id_municipio        integer not null references silver.dim_municipio (id_municipio),
    ano                 smallint not null,
    data_referencia     date not null references silver.dim_calendario (data),
    indicador           text not null check (indicador in ('populacao', 'pib', 'area_km2')),
    -- 3 casas: a area do IBGE vem com 3 decimais (ex.: 7067.127 km2).
    valor               numeric(20, 3),
    unidade             text not null,
    id_agregado         integer not null,
    id_variavel         integer not null,
    id_resposta_bronze  bigint not null,
    carregado_em        timestamptz not null default now(),
    primary key (id_municipio, ano, indicador)
);

create table if not exists silver.fato_indicador_macro (
    data                date not null references silver.dim_calendario (data),
    indicador           text not null
                        check (indicador in ('selic_meta', 'cambio_dolar', 'ipca_mensal')),
    valor               numeric(12, 4),
    unidade             text not null,
    fonte               text not null check (fonte in ('IBGE', 'BCB')),
    codigo_origem       text not null,
    id_resposta_bronze  bigint not null,
    carregado_em        timestamptz not null default now(),
    primary key (data, indicador)
);

-- Marca d'agua da carga incremental: uma linha por tabela de destino.
create table if not exists silver.controle_carga (
    tabela_destino      text primary key,
    ultimo_id_resposta  bigint not null,
    atualizado_em       timestamptz not null default now()
);
