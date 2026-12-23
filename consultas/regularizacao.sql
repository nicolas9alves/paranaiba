-- Quanto Itumbiara segura na cheia e solta na seca? Média mensal da água que entra e da que sai.
SELECT
    month(data) AS mes,
    round(avg(afluente_m3s)) AS entra_m3s,
    round(avg(defluente_m3s)) AS sai_m3s,
    round(avg(afluente_m3s - defluente_m3s)) AS saldo_m3s
FROM volume
WHERE id = 'PRITUM'
GROUP BY mes
ORDER BY mes;
