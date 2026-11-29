-- Etapa 3: schemas e camada bronze. Idempotente: pode rodar mais de uma vez.
-- Spec: secao 3.1. Rodar primeiro na branch dev do Neon, depois na production.

create schema if not exists bronze;
create schema if not exists silver;
create schema if not exists gold;

-- Uma linha por execucao do pipeline.
create table if not exists bronze.lote_ingestao (
    id_lote          uuid primary key default gen_random_uuid(),
    modo             text not null check (modo in ('completo', 'incremental')),
    origem_disparo   text not null check (origem_disparo in ('manual', 'n8n')),
    iniciado_em      timestamptz not null default now(),
    finalizado_em    timestamptz,
    status           text not null default 'em_andamento'
                     check (status in ('em_andamento', 'sucesso', 'falha')),
    qtd_chamadas     integer not null default 0,
    mensagem_erro    text
);

-- Uma linha por chamada com sucesso. Append-only (trigger abaixo).
create table if not exists bronze.resposta_api (
    id_resposta   bigint generated always as identity primary key,
    id_lote       uuid not null references bronze.lote_ingestao (id_lote),
    fonte         text not null check (fonte in ('IBGE', 'BCB')),
    endpoint      text not null,
    parametros    jsonb not null,
    url           text not null,
    status_http   smallint not null,
    payload       jsonb not null,
    hash_payload  char(64) not null,
    ingerido_em   timestamptz not null default now()
);

create index if not exists ix_resposta_api_lote on bronze.resposta_api (id_lote);
create index if not exists ix_resposta_api_chamada
    on bronze.resposta_api (fonte, endpoint, ingerido_em desc);

-- A bronze so recebe INSERT. UPDATE, DELETE e TRUNCATE sao bloqueados.
create or replace function bronze.bloquear_alteracao() returns trigger
language plpgsql as $$
begin
    raise exception 'bronze.% e append-only: % nao e permitido', tg_table_name, tg_op;
end;
$$;

drop trigger if exists tg_resposta_api_append_only on bronze.resposta_api;
create trigger tg_resposta_api_append_only
    before update or delete on bronze.resposta_api
    for each row execute function bronze.bloquear_alteracao();

drop trigger if exists tg_resposta_api_sem_truncate on bronze.resposta_api;
create trigger tg_resposta_api_sem_truncate
    before truncate on bronze.resposta_api
    for each statement execute function bronze.bloquear_alteracao();
