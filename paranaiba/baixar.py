"""Baixa os arquivos do ONS e guarda em disco, sem repetir o que já veio."""

import logging
import os
import time
import urllib.request
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path

BASE = "https://ons-aws-prod-opendata.s3.amazonaws.com/dataset"
PRIMEIRO_ANO = 2000
VALIDADE = 12 * 3600  # o ONS revisa o ano corrente ao longo do dia
ASSINATURA_PARQUET = b"PAR1"

registro = logging.getLogger(__name__)


class DownloadInvalido(Exception):
    pass


def arquivos(ano_atual):
    """Nome local -> endereço de cada arquivo."""
    lista = {"reservatorios.csv": f"{BASE}/reservatorio/RESERVATORIOS.csv"}
    for ano in range(PRIMEIRO_ANO, ano_atual + 1):
        lista[f"hidrologia_{ano}.parquet"] = (
            f"{BASE}/dados_hidrologicos_di/DADOS_HIDROLOGICOS_RES_{ano}.parquet"
        )
    return lista


def precisa_baixar(destino, ano_atual, agora):
    if not destino.exists():
        return True
    muda_sempre = destino.stem.endswith(str(ano_atual)) or destino.suffix == ".csv"
    return muda_sempre and agora - destino.stat().st_mtime > VALIDADE


def ler_url(url):
    with urllib.request.urlopen(url, timeout=60) as resposta:
        return resposta.read()


def baixar(url, destino, ler=ler_url):
    conteudo = ler(url)
    if destino.suffix == ".parquet" and not (
        conteudo.startswith(ASSINATURA_PARQUET) and conteudo.endswith(ASSINATURA_PARQUET)
    ):
        raise DownloadInvalido(f"{destino.name} veio incompleto ou não é um Parquet")
    parcial = destino.with_suffix(destino.suffix + ".parcial")
    parcial.write_bytes(conteudo)
    os.replace(parcial, destino)
    registro.info("baixado %s (%.1f MB)", destino.name, len(conteudo) / 1e6)


def atualizar(pasta, ano_atual=None, ler=ler_url):
    """Deixa a pasta em dia e devolve os arquivos que foram baixados."""
    pasta = Path(pasta)
    pasta.mkdir(parents=True, exist_ok=True)
    ano_atual = ano_atual or date.today().year
    agora = time.time()
    faltam = [
        (url, pasta / nome)
        for nome, url in arquivos(ano_atual).items()
        if precisa_baixar(pasta / nome, ano_atual, agora)
    ]
    with ThreadPoolExecutor(max_workers=4) as executor:
        list(executor.map(lambda item: baixar(*item, ler=ler), faltam))
    return [destino.name for _, destino in faltam]
