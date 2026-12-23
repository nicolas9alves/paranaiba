-- Quantas leituras foram descartadas, por usina e motivo?
SELECT usina, descarte, count(*) AS leituras, min(data) AS primeira, max(data) AS ultima
FROM leitura
JOIN reservatorio USING (id)
WHERE descarte IS NOT NULL
GROUP BY ALL
ORDER BY usina, leituras DESC;
