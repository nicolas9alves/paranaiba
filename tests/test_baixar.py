import os

import pytest

from paranaiba import baixar

PARQUET = b"PAR1 conteudo PAR1"


def falso(chamadas, conteudo=PARQUET):
    def ler(url):
        chamadas.append(url)
        return conteudo

    return ler


def test_baixa_tudo_uma_vez_so(tmp_path):
    chamadas = []
    novos = baixar.atualizar(tmp_path, 2002, falso(chamadas))
    assert sorted(novos) == [
        "hidrologia_2000.parquet",
        "hidrologia_2001.parquet",
        "hidrologia_2002.parquet",
        "reservatorios.csv",
    ]
    assert baixar.atualizar(tmp_path, 2002, falso(chamadas)) == []
    assert len(chamadas) == 4


def test_so_o_ano_corrente_e_o_cadastro_envelhecem(tmp_path):
    baixar.atualizar(tmp_path, 2002, falso([]))
    for arquivo in tmp_path.iterdir():
        os.utime(arquivo, (0, 0))
    assert sorted(baixar.atualizar(tmp_path, 2002, falso([]))) == [
        "hidrologia_2002.parquet",
        "reservatorios.csv",
    ]


def test_arquivo_cortado_nao_substitui_o_bom(tmp_path):
    destino = tmp_path / "hidrologia_2002.parquet"
    destino.write_bytes(PARQUET)
    with pytest.raises(baixar.DownloadInvalido):
        baixar.baixar("url", destino, falso([], b"PAR1 cortado"))
    assert destino.read_bytes() == PARQUET
