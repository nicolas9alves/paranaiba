-- Toda leitura entra com um motivo de descarte (ou nulo, quando vale). Nada some sem explicação.
-- Acima de 100% é possível em cheia, com água sobre o nível máximo normal; por isso a folga até 110%.
CREATE OR REPLACE TABLE leitura AS
WITH bruta AS (
    SELECT
        trim(id_reservatorio) AS id,
        CAST(din_instante AS DATE) AS data,
        CAST(val_volumeutilcon AS DOUBLE) AS volume_pct,
        CAST(val_nivelmontante AS DOUBLE) AS nivel_m,
        CAST(val_vazaoafluente AS DOUBLE) AS afluente_m3s,
        CAST(val_vazaodefluente AS DOUBLE) AS defluente_m3s
    FROM read_parquet($medicoes, union_by_name = true)
),
unica AS (
    SELECT *
    FROM bruta
    QUALIFY row_number() OVER (PARTITION BY id, data ORDER BY volume_pct DESC NULLS LAST) = 1
)
SELECT
    unica.*,
    CASE
        WHEN data < inicio_operacao THEN 'antes de operar'
        WHEN volume_pct IS NULL THEN 'sem leitura'
        WHEN volume_pct < 0 THEN 'abaixo de 0%'
        WHEN volume_pct > 110 THEN 'acima de 110%'
    END AS descarte
FROM unica
JOIN reservatorio USING (id);
