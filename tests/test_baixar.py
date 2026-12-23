import os
import urllib.error

import pytest

from paranaiba import baixar

PARQUET = b"PAR1 conteudo PAR1"


CADASTRO = b"nom_usina;res_id\n"


def falso(chamadas, conteudo=PARQUET):
    def ler(url):
        chamadas.append(url)
        return CADASTRO if url.endswith(".csv") else conteudo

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


def test_so_os_dois_ultimos_anos_e_o_cadastro_envelhecem(tmp_path):
    baixar.atualizar(tmp_path, 2002, falso([]))
    for arquivo in tmp_path.iterdir():
        os.utime(arquivo, (0, 0))
    assert sorted(baixar.atualizar(tmp_path, 2002, falso([]))) == [
        "hidrologia_2001.parquet",
        "hidrologia_2002.parquet",
        "reservatorios.csv",
    ]


def test_arquivo_cortado_nao_substitui_o_bom(tmp_path):
    destino = tmp_path / "hidrologia_2002.parquet"
    destino.write_bytes(PARQUET)
    with pytest.raises(baixar.DownloadInvalido):
        baixar.baixar("url", destino, falso([], b"PAR1 cortado"))
    assert destino.read_bytes() == PARQUET


def sem_o_ano(ano, codigo):
    def ler(url):
        if str(ano) in url:
            raise urllib.error.HTTPError(url, codigo, "", {}, None)
        return falso([])(url)

    return ler


def test_ano_novo_sem_arquivo_ainda_nao_para_o_painel(tmp_path):
    assert "hidrologia_2002.parquet" not in baixar.atualizar(tmp_path, 2002, sem_o_ano(2002, 404))
    assert (tmp_path / "hidrologia_2001.parquet").exists()


@pytest.mark.parametrize(("ano", "codigo"), [(2001, 404), (2002, 500)])
def test_outras_falhas_de_download_param(tmp_path, ano, codigo):
    with pytest.raises(urllib.error.HTTPError):
        baixar.atualizar(tmp_path, 2002, sem_o_ano(ano, codigo))


def test_pagina_de_erro_nao_substitui_o_cadastro(tmp_path):
    destino = tmp_path / "reservatorios.csv"
    destino.write_bytes(CADASTRO)
    with pytest.raises(baixar.DownloadInvalido):
        baixar.baixar("url", destino, lambda _: b"<html>erro</html>")
    assert destino.read_bytes() == CADASTRO
