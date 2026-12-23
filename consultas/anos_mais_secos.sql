-- Em que dia de cada ano Itumbiara chegou ao ponto mais baixo, do ano mais seco ao mais cheio?
SELECT
    ano,
    arg_min(data, volume_pct) AS dia_mais_baixo,
    round(min(volume_pct), 1) AS volume_pct,
    round(min(nivel_m), 2) AS nivel_m
FROM volume
WHERE id = 'PRITUM'
GROUP BY ano
ORDER BY volume_pct
LIMIT 10;
