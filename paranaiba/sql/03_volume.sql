-- Leituras válidas. `dia` vai de 1 a 366 e é o mesmo em todos os anos (1º de março é sempre 61).
CREATE OR REPLACE TABLE volume AS
SELECT
    id,
    data,
    year(data) AS ano,
    dayofyear(make_date(2000, month(data), day(data))) AS dia,
    volume_pct,
    nivel_m,
    afluente_m3s,
    defluente_m3s
FROM leitura
WHERE descarte IS NULL
ORDER BY id, data;
