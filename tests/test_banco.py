from datetime import date, timedelta

import pytest
from conftest import CADASTRO, gravar_medicoes

from paranaiba import banco


def test_so_ficam_reservatorios_grandes_da_bacia(pasta):
    with banco.montar(pasta) as conn:
        assert conn.execute("SELECT id FROM reservatorio").fetchall() == [("GRANDE",)]


def test_leitura_descartada_guarda_o_motivo(pasta):
    with banco.montar(pasta) as conn:
        motivos = dict(
            conn.execute(
                "SELECT descarte, count(*) FROM leitura WHERE descarte IS NOT NULL GROUP BY 1"
            ).fetchall()
        )
        assert motivos == {"antes de operar": 2, "abaixo de 0%": 1, "acima de 110%": 1}
        assert conn.execute("SELECT min(volume_pct) >= 0, max(volume_pct) <= 110 FROM volume").fetchone() == (
            True,
            True,
        )


def test_dia_do_ano_nao_desloca_em_ano_bissexto(pasta):
    with banco.montar(pasta) as conn:
        dias = conn.execute(
            "SELECT DISTINCT dia FROM volume WHERE month(data) = 3 AND day(data) = 1"
        ).fetchall()
        assert dias == [(61,)]


def test_leitura_repetida_conta_uma_vez(pasta):
    gravar_medicoes(pasta / "hidrologia_2005.parquet", [("GRANDE", date(2005, 1, 1), None)])
    with banco.montar(pasta) as conn:
        assert conn.execute("SELECT count(*) FROM volume WHERE data = '2005-01-01'").fetchone() == (1,)


def test_para_quando_o_cadastro_muda(pasta):
    (pasta / "reservatorios.csv").write_text(CADASTRO.replace("PARANAIBA", "OUTRA"), encoding="utf-8")
    with pytest.raises(banco.DadosInvalidos, match="Nenhum reservatório"):
        banco.montar(pasta)


def test_para_quando_ha_descarte_demais(pasta):
    ruins = [("GRANDE", date(2013, mes, dia), -1.0) for mes in range(1, 13) for dia in range(1, 29)]
    gravar_medicoes(pasta / "hidrologia_2013.parquet", ruins)
    with pytest.raises(banco.DadosInvalidos, match="Mais de 5%"):
        banco.montar(pasta)


def test_para_quando_as_leituras_recentes_somem(pasta):
    vazias = [("GRANDE", date(2012, 7, 1) + timedelta(days=i), None) for i in range(11)]
    gravar_medicoes(pasta / "hidrologia_2012.parquet", vazias)
    with pytest.raises(banco.DadosInvalidos, match="Sem leitura recente"):
        banco.montar(pasta)


def test_para_quando_a_escala_muda(pasta):
    gravar_medicoes(pasta / "hidrologia_2012.parquet", [("GRANDE", date(2012, 7, 1), 0.8)])
    with pytest.raises(banco.DadosInvalidos, match="Salto maior"):
        banco.montar(pasta)


def test_recuperacao_conta_a_seca_longa_uma_vez(tmp_path):
    (tmp_path / "reservatorios.csv").write_text(CADASTRO, encoding="utf-8")
    niveis = [60] * 10 + [45] * 400 + [30] * 10 + [45] * 400 + [60] * 10 + [40] * 40
    inicio = date(2002, 1, 1)
    leituras = [("GRANDE", inicio + timedelta(days=i), nivel) for i, nivel in enumerate(niveis)]
    gravar_medicoes(tmp_path / "hidrologia_2002.parquet", leituras)
    sql = (banco.SQL.parent.parent / "consultas" / "recuperacao.sql").read_text(encoding="utf-8")
    with banco.montar(tmp_path) as conn:
        assert conn.execute(sql).fetchall() == [("SERRA DO TESTE", 1, 410, 410, True)]
