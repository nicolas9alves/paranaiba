-- Depois do ponto mais baixo da seca, quantos dias cada reservatório levou para voltar a 50%?
-- A estação hidrológica vai de julho a junho, para a seca e a cheia seguinte ficarem juntas.
WITH estacao AS (
    SELECT *, year(data - INTERVAL 6 MONTH) AS temporada
    FROM volume
),
fundo AS (
    SELECT id, temporada, arg_min(data, volume_pct) AS data_fundo, min(volume_pct) AS volume_fundo
    FROM estacao
    GROUP BY ALL
    HAVING volume_fundo < 50
),
volta AS (
    SELECT fundo.*, min(volume.data) AS data_volta
    FROM fundo
    LEFT JOIN volume ON volume.id = fundo.id AND volume.data > data_fundo AND volume.volume_pct >= 50
    GROUP BY ALL
)
SELECT
    usina,
    count(*) AS secas_abaixo_de_50,
    round(median(data_volta - data_fundo)) AS mediana_dias,
    max(data_volta - data_fundo) AS maior_espera_dias
FROM volta
JOIN reservatorio USING (id)
GROUP BY usina
ORDER BY mediana_dias DESC;
