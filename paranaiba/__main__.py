"""Linha de comando: python -m paranaiba [atualizar | consulta NOME | ver]."""

import argparse
import functools
import http.server
import logging
import sys
from pathlib import Path

from . import baixar, banco, painel

RAIZ = Path(__file__).resolve().parent.parent
BRUTOS = RAIZ / "dados" / "brutos"
BANCO = RAIZ / "dados" / "paranaiba.duckdb"
SITE = RAIZ / "site"
CONSULTAS = RAIZ / "consultas"


def atualizar():
    novos = baixar.atualizar(BRUTOS)
    with banco.montar(BRUTOS, BANCO) as conn:
        dados = painel.gravar(conn, SITE / "dados.json")
    print(f"{len(novos)} arquivos baixados. Dados até {dados['atualizado_em']}.")


def consultar(nome):
    with banco.duckdb.connect(str(BANCO), read_only=True) as conn:
        conn.sql((CONSULTAS / f"{nome}.sql").read_text(encoding="utf-8")).show(max_rows=60)


def ver(porta):
    servidor = functools.partial(http.server.SimpleHTTPRequestHandler, directory=SITE)
    print(f"http://127.0.0.1:{porta}")
    http.server.ThreadingHTTPServer(("127.0.0.1", porta), servidor).serve_forever()


def main():
    sys.stdout.reconfigure(encoding="utf-8")
    logging.basicConfig(level=logging.INFO, format="%(message)s")
    leitor = argparse.ArgumentParser(prog="paranaiba")
    comandos = leitor.add_subparsers(dest="comando", required=True)
    comandos.add_parser("atualizar", help="baixa os dados, monta o banco e gera o painel")
    consulta = comandos.add_parser("consulta", help="roda uma das consultas prontas")
    consulta.add_argument("nome", choices=sorted(p.stem for p in CONSULTAS.glob("*.sql")))
    comandos.add_parser("ver", help="abre o painel neste computador").add_argument(
        "--porta", type=int, default=8080
    )
    args = leitor.parse_args()
    if args.comando == "atualizar":
        atualizar()
    elif args.comando == "consulta":
        consultar(args.nome)
    else:
        ver(args.porta)


if __name__ == "__main__":
    main()
