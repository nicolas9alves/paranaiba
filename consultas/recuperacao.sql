-- Depois do ponto mais baixo da seca, quantos dias cada reservatório levou para voltar a 50%?
-- Uma seca é um período seguido de pelo menos 30 dias abaixo de 50%, mesmo que dure vários anos.
WITH marcada AS (
    -- Entre duas leituras de 50% ou mais, a contagem não muda: é ela que identifica o período.
    SELECT *, count(*) FILTER (volume_pct >= 50) OVER (PARTITION BY id ORDER BY data) AS periodo
    FROM volume
),
seca AS (
    SELECT id, arg_min(data, volume_pct) AS fundo, max(data) AS ultimo_dia
    FROM marcada
    WHERE volume_pct < 50
    GROUP BY id, periodo
    HAVING count(*) >= 30
),
espera AS (
    SELECT id, ultimo_dia + 1 - fundo AS dias, ultimo_dia = max(volume.data) AS em_aberto
    FROM seca
    JOIN volume USING (id)
    GROUP BY id, fundo, ultimo_dia
)
SELECT
    usina,
    count(*) FILTER (NOT em_aberto) AS secas_encerradas,
    round(median(dias) FILTER (NOT em_aberto)) AS mediana_dias,
    max(dias) FILTER (NOT em_aberto) AS maior_espera_dias,
    bool_or(em_aberto) AS seca_em_andamento
FROM espera
JOIN reservatorio USING (id)
GROUP BY usina
ORDER BY mediana_dias DESC;
