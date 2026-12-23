"""Monta o banco DuckDB a partir dos arquivos baixados."""

from pathlib import Path

import duckdb

SQL = Path(__file__).parent / "sql"
BACIA = "PARANAIBA"
VOLUME_MINIMO = 500  # hm³ de volume útil
ATRASO_MAXIMO = 10  # dias
SALTO_MAXIMO = 25  # pontos de um dia para o outro; o maior desde 2000 foi 10


class DadosInvalidos(Exception):
    pass


def montar(pasta, banco=":memory:"):
    pasta = Path(pasta)
    parametros = {
        "cadastro": str(pasta / "reservatorios.csv"),
        "medicoes": [str(p) for p in sorted(pasta.glob("hidrologia_*.parquet"))],
        "bacia": BACIA,
        "volume_minimo": VOLUME_MINIMO,
    }
    conn = duckdb.connect(str(banco))
    for arquivo in sorted(SQL.glob("*.sql")):
        comando = arquivo.read_text(encoding="utf-8")
        usados = {nome: valor for nome, valor in parametros.items() if f"${nome}" in comando}
        conn.execute(comando, usados)
    conferir(conn)
    return conn


def conferir(conn):
    """Para tudo se o ONS mudar o formato: é melhor falhar do que publicar número errado."""
    reservatorios = conn.execute("SELECT count(*) FROM reservatorio").fetchone()[0]
    if not reservatorios:
        raise DadosInvalidos("Nenhum reservatório da bacia no cadastro.")
    sem_dados = conn.execute("SELECT usina FROM reservatorio ANTI JOIN volume USING (id)").fetchall()
    if sem_dados:
        raise DadosInvalidos(f"Sem leituras válidas: {', '.join(u for (u,) in sem_dados)}.")
    buracos = conn.execute("""
        SELECT usina, count(*) FROM leitura JOIN reservatorio USING (id)
        WHERE data >= inicio_operacao AND descarte IS NOT NULL
        GROUP BY usina
        HAVING count(*) > 0.05 * (SELECT count(*) FROM volume WHERE volume.id = any_value(leitura.id))
    """).fetchall()
    if buracos:
        raise DadosInvalidos(f"Mais de 5% das leituras descartadas: {buracos}.")
    parados = conn.execute(
        """
        SELECT usina, max(volume.data) AS ultima FROM volume JOIN reservatorio USING (id)
        GROUP BY usina
        HAVING ultima < (SELECT max(data) FROM leitura) - $1::INTEGER
        """,
        [ATRASO_MAXIMO],
    ).fetchall()
    if parados:
        raise DadosInvalidos(f"Sem leitura recente: {parados}.")
    saltos = conn.execute(
        """
        SELECT usina, data FROM volume JOIN reservatorio USING (id)
        WINDOW serie AS (PARTITION BY id ORDER BY data)
        QUALIFY data - lag(data) OVER serie = 1 AND abs(volume_pct - lag(volume_pct) OVER serie) > $1
        """,
        [SALTO_MAXIMO],
    ).fetchall()
    if saltos:
        raise DadosInvalidos(f"Salto maior que {SALTO_MAXIMO} pontos em um dia: {saltos[:5]}.")


def linhas(conn, sql, parametros=None):
    resultado = conn.execute(sql, parametros or [])
    colunas = [c[0] for c in resultado.description]
    return [dict(zip(colunas, valores, strict=True)) for valores in resultado.fetchall()]
