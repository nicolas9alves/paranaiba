import shutil
from datetime import date, timedelta

import duckdb
import pytest

CADASTRO = """nom_reservatorio;tip_reservatorio;nom_usina;nom_bacia;nom_rio;dat_entrada;val_volutiltot;res_id
GRANDE;RESERVATÓRIO COM USINA;SERRA DO TESTE;PARANAIBA;PARANAÍBA;2001-01-01;1000.000;GRANDE
PEQUENO;RESERVATÓRIO COM USINA;PEQUENO;PARANAIBA;CLARO;2001-01-01;12.000;PEQUEN
FIO;FIO DAGUA;A FIO;PARANAIBA;CLARO;2001-01-01;900.000;FIODAG
LONGE;RESERVATÓRIO COM USINA;LONGE;AMAZONAS;XINGU;2001-01-01;9000.000;LONGEE
"""


def gravar_medicoes(destino, leituras):
    """leituras: [(id, data, volume)]"""
    texto = "\n".join(f"{id_},{data},{'' if volume is None else volume}" for id_, data, volume in leituras)
    csv = destino.with_suffix(".txt")
    csv.write_text(texto, encoding="utf-8")
    with duckdb.connect() as conn:
        conn.execute(f"""
            COPY (
                SELECT *, 500.0 AS val_nivelmontante, 10.0 AS val_vazaoafluente, 8.0 AS val_vazaodefluente
                FROM read_csv('{csv.as_posix()}', header = false, columns = {{
                    'id_reservatorio': 'VARCHAR', 'din_instante': 'TIMESTAMP', 'val_volumeutilcon': 'DOUBLE'
                }})
            ) TO '{destino.as_posix()}' (FORMAT parquet)
        """)


@pytest.fixture(scope="session")
def pasta_modelo(tmp_path_factory):
    """Doze anos em que o volume sobe de 20% a 80% até julho e volta."""
    pasta = tmp_path_factory.mktemp("brutos")
    (pasta / "reservatorios.csv").write_text(CADASTRO, encoding="utf-8")
    leituras = [("GRANDE  ", date(2000, 12, 30), 5.0), ("GRANDE", date(2000, 12, 31), None)]
    dia = date(2001, 1, 1)
    while dia <= date(2012, 6, 30):
        no_ano = dia.timetuple().tm_yday
        leituras.append(("GRANDE", dia, 20 + 60 * (1 - abs(no_ano - 183) / 183)))
        dia += timedelta(days=1)
    leituras[100] = ("GRANDE", leituras[100][1], -3.0)
    leituras[200] = ("GRANDE", leituras[200][1], 400.0)
    leituras += [("LONGEE", date(2005, 1, 1), 50.0), ("PEQUEN", date(2005, 1, 1), 50.0)]
    gravar_medicoes(pasta / "hidrologia_2001.parquet", leituras)
    return pasta


@pytest.fixture
def pasta(pasta_modelo, tmp_path):
    return shutil.copytree(pasta_modelo, tmp_path / "brutos")
