-- Etapa 5: camada gold. Idempotente: pode rodar mais de uma vez.
-- Spec: secoes 3.3 e 4.2. Rodar primeiro na branch dev do Neon, depois na production.
-- As tres tabelas sao recalculadas inteiras a cada execucao (src/transformacao/gold.py).

create schema if not exists gold;

-- P4 e P5: uma linha por municipio (5.571).
create table if not exists gold.indicadores_municipio (
    id_municipio                    integer primary key,
    nome_municipio                  text not null,
    sigla_uf                        char(2) not null,
    nome_uf                         text not null,
    nome_regiao                     text not null,
    ano_populacao                   smallint,
    populacao                       integer,
    crescimento_pop_aa_pct          numeric(8, 3),
    ano_pib                         smallint,
    pib_mil_reais                   numeric(20, 3),
    ano_populacao_per_capita        smallint,
    pib_per_capita_reais            numeric(14, 2),
    pib_per_capita_media_uf_reais   numeric(14, 2),
    pib_per_capita_acima_media_uf   boolean,
    crescimento_pib_real_aa_pct     numeric(8, 3),
    area_km2                        numeric(12, 3),
    densidade_hab_km2               numeric(12, 2),
    porte                           text check (
                                        porte in (
                                            'ate_50_mil', '50_a_100_mil',
                                            '100_a_500_mil', 'acima_500_mil'
                                        )
                                    ),
    eh_elegivel                     boolean not null,
    id_resposta_populacao           bigint,
    id_resposta_pib                 bigint,
    atualizado_em                   timestamptz not null default now()
);

-- P1, P2, P3 e P6: uma linha por municipio elegivel.
create table if not exists gold.ranking_expansao (
    posicao_brasil                  integer primary key,
    posicao_uf                      integer not null,
    posicao_regiao                  integer not null,
    id_municipio                    integer not null unique,
    nome_municipio                  text not null,
    sigla_uf                        char(2) not null,
    nome_regiao                     text not null,
    pib_per_capita_reais            numeric(14, 2) not null,
    populacao                       integer not null,
    densidade_hab_km2               numeric(12, 2) not null,
    crescimento_pop_aa_pct          numeric(8, 3) not null,
    crescimento_pib_real_aa_pct     numeric(8, 3) not null,
    nota_poder_compra               numeric(5, 1) not null,
    nota_mercado                    numeric(5, 1) not null,
    nota_densidade                  numeric(5, 1) not null,
    nota_crescimento                numeric(5, 1) not null,
    nota_dinamismo                  numeric(5, 1) not null,
    nota_final                      numeric(5, 1) not null
                                    check (nota_final between 0 and 100),
    versao_criterios                text not null,
    calculado_em                    timestamptz not null default now()
);

-- P7 a P10: uma linha por mes, de jan/2020 ate o mes corrente.
create table if not exists gold.contexto_macro (
    mes                     date primary key,
    selic_meta_fim_mes_pct  numeric(6, 2),
    cambio_medio_mes        numeric(10, 4),
    cambio_fim_mes          numeric(10, 4),
    ipca_mensal_pct         numeric(8, 4),
    ipca_12m_pct            numeric(8, 4),
    var_selic_12m_pp        numeric(6, 2),
    var_cambio_12m_pct      numeric(8, 4),
    teste_juros_ok          boolean,
    teste_inflacao_ok       boolean,
    teste_cambio_ok         boolean,
    sinal_momento           text check (sinal_momento in ('favoravel', 'neutro', 'cautela')),
    eh_mes_completo         boolean not null,
    atualizado_em           timestamptz not null default now()
);

-- Leitura para o Streamlit (spec 7). O usuario app_leitura e criado na Etapa 7; se ele
-- ja existir, recebe acesso as tabelas novas. Se nao existir, nada acontece.
do $$
begin
    if exists (select 1 from pg_roles where rolname = 'app_leitura') then
        grant usage on schema gold to app_leitura;
        grant select on all tables in schema gold to app_leitura;
    end if;
end
$$;
