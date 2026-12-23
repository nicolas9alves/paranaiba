"""Junta em um JSON tudo que o painel mostra."""

import json
from collections import defaultdict
from datetime import date
from pathlib import Path

from . import previsao
from .banco import linhas

DIAS = 366
INICIO_AVALIACAO = date(2010, 1, 1)
NOMES = {"PREMBO": "Emborcação"}  # no cadastro vem o nome do homenageado
MINUSCULAS = {"da", "de", "do", "das", "dos"}
ROMANOS = {"II", "III", "IV"}


def nome_legivel(id_, usina):
    if id_ in NOMES:
        return NOMES[id_]
    palavras = [
        p if p in ROMANOS else p.lower() if p.lower() in MINUSCULAS else p.capitalize() for p in usina.split()
    ]
    return " ".join(palavras)


def ler_series(conn):
    series = defaultdict(dict)
    for id_, data, volume in conn.execute("SELECT id, data, volume_pct FROM volume ORDER BY data").fetchall():
        series[id_][data] = volume
    return series


def anos_do_reservatorio(conn, id_):
    """{ano: 366 posições}, com None onde não há leitura."""
    anos = {}
    consulta = "SELECT ano, dia, round(volume_pct, 1) FROM volume WHERE id = ?"
    for ano, dia, volume in conn.execute(consulta, [id_]).fetchall():
        anos.setdefault(ano, [None] * DIAS)[dia - 1] = volume
    return anos


def faixa_historica(conn, id_, ano_atual):
    """Para cada dia: um em cada dez anos fica abaixo de `baixo` e um em cada dez acima de `alto`.

    Fica de fora 29 de fevereiro, que tem poucos anos para comparar.
    """
    faixa = [None] * DIAS
    consulta = """
        SELECT dia, quantile_cont(volume_pct, [0.1, 0.5, 0.9])
        FROM volume
        WHERE id = ? AND ano < ? AND dia <> 60
        GROUP BY dia
    """
    for dia, valores in conn.execute(consulta, [id_, ano_atual]).fetchall():
        baixo, meio, alto = (round(v, 1) for v in valores)
        faixa[dia - 1] = {"baixo": baixo, "meio": meio, "alto": alto}
    return faixa


def montar_reservatorio(conn, cadastro, serie):
    id_ = cadastro["id"]
    ultima = max(serie)
    minimo = min(serie, key=serie.get)
    ha_um_ano = serie.get(previsao.mesmo_dia(ultima, ultima.year - 1))
    anteriores = [
        v for d, v in serie.items() if (d.month, d.day) == (ultima.month, ultima.day) and d != ultima
    ]
    return {
        "id": id_,
        "nome": nome_legivel(id_, cadastro["usina"]),
        "volume_util_hm3": cadastro["volume_util_hm3"],
        "atual": {"data": ultima.isoformat(), "volume": round(serie[ultima], 1)},
        "ano_passado": None if ha_um_ano is None else round(ha_um_ano, 1),
        "minimo": {"data": minimo.isoformat(), "volume": round(serie[minimo], 1)},
        "anos_acima": sum(v > serie[ultima] for v in anteriores),
        "anos_comparados": len(anteriores),
        "anos": anos_do_reservatorio(conn, id_),
        "faixa": faixa_historica(conn, id_, ultima.year),
        "previsao": previsao.prever(serie),
    }


def montar(conn):
    series = ler_series(conn)
    cadastros = linhas(conn, "SELECT * FROM reservatorio ORDER BY volume_util_hm3 DESC")
    avaliacao = previsao.avaliar(series.values(), INICIO_AVALIACAO)
    return {
        "atualizado_em": max(max(s) for s in series.values()).isoformat(),
        "reservatorios": [montar_reservatorio(conn, c, series[c["id"]]) for c in cadastros],
        "avaliacao": avaliacao,
        "leituras": linhas(
            conn,
            "SELECT coalesce(descarte, 'válida') AS tipo, count(*) AS total FROM leitura "
            "GROUP BY ALL ORDER BY total DESC",
        ),
    }


def gravar(conn, destino):
    dados = montar(conn)
    Path(destino).write_text(json.dumps(dados, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    return dados
