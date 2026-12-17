CREATE OR REPLACE VIEW gold.historico_populacao AS

SELECT
    id_municipio,
    ano,
    valor::bigint AS populacao

FROM silver.fato_indicador_municipal

WHERE indicador = 'populacao'
    AND ano >= 2024
    AND valor IS NOT NULL
    AND valor >= 0;

GRANT SELECT ON gold.historico_populacao
TO app_leitura;