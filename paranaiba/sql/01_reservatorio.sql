-- Reservatórios da bacia que guardam água de verdade. As usinas a fio d'água ficam de fora:
-- o "volume útil" delas é tão pequeno que oscila sem dizer nada sobre a seca.
CREATE OR REPLACE TABLE reservatorio AS
SELECT
    trim(res_id) AS id,
    trim(nom_usina) AS usina,
    trim(nom_rio) AS rio,
    CAST(dat_entrada AS DATE) AS inicio_operacao,
    CAST(val_volutiltot AS DOUBLE) AS volume_util_hm3
FROM read_csv($cadastro, delim = ';', header = true, all_varchar = true)
WHERE trim(nom_bacia) = $bacia
  AND trim(tip_reservatorio) = 'RESERVATÓRIO COM USINA'
  AND CAST(val_volutiltot AS DOUBLE) >= $volume_minimo;
