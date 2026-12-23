from datetime import date, timedelta

import pytest

from paranaiba import previsao


def serie(de, ate, volume):
    dias = (ate - de).days + 1
    return {de + timedelta(days=i): volume(de + timedelta(days=i)) for i in range(dias)}


@pytest.mark.parametrize(
    ("antes", "depois", "variacao"),
    [(50, 75, 0.5), (50, 25, -0.5), (0, 0, 0), (100, 100, 0), (0, 100, 1), (99, 105, 1)],
)
def test_variacao_relativa(antes, depois, variacao):
    assert previsao.variacao_relativa(antes, depois) == pytest.approx(variacao)


@pytest.mark.parametrize("volume", [0, 3, 50, 97, 100])
@pytest.mark.parametrize("variacao", [-1, -0.4, 0, 0.4, 1])
def test_previsao_nunca_sai_de_0_a_100(volume, variacao):
    assert 0 <= previsao.aplicar(volume, variacao) <= 100


def test_sazonal_acerta_quando_todo_ano_e_igual():
    anual = serie(date(2000, 1, 1), date(2010, 12, 31), lambda d: 20 + d.month * 5)
    prevista = previsao.sazonal(anual, date(2009, 3, 10), 60)
    assert prevista.volume == pytest.approx(anual[date(2009, 5, 9)])
    assert prevista.minimo == pytest.approx(prevista.maximo)


def test_sazonal_nao_olha_o_futuro():
    origem = date(2009, 3, 10)
    normal = serie(date(2000, 1, 1), date(2010, 12, 31), lambda d: 20 + d.month * 5)
    mudada = {d: v if d <= origem else 1.0 for d, v in normal.items()}
    assert previsao.sazonal(normal, origem, 90) == previsao.sazonal(mudada, origem, 90)


def test_sazonal_exige_anos_suficientes():
    curta = serie(date(2005, 1, 1), date(2009, 12, 31), lambda d: 50.0)
    assert previsao.sazonal(curta, date(2008, 6, 1), 30) is None


def test_tendencia_segue_o_ritmo_e_para_no_teto():
    subindo = serie(date(2020, 1, 1), date(2020, 3, 1), lambda d: float((d - date(2020, 1, 1)).days))
    assert previsao.tendencia(subindo, date(2020, 2, 20), 10).volume == pytest.approx(60)
    assert previsao.tendencia(subindo, date(2020, 2, 20), 90).volume == 100


def test_variacoes_em_29_de_fevereiro():
    anual = serie(date(2000, 1, 1), date(2008, 12, 31), lambda d: 50.0)
    assert previsao.variacoes_passadas(anual, date(2008, 2, 29), 30) == [0.0] * 8


def test_avaliacao_compara_os_modelos_nas_mesmas_datas():
    anual = serie(date(2000, 1, 1), date(2010, 12, 31), lambda d: 20 + d.month * 5)
    resultado = previsao.avaliar([anual], date(2001, 1, 1))
    casos = {}
    for linha in resultado["erros"]:
        casos.setdefault(linha["dias"], set()).add(linha["casos"])
    assert all(len(quantidades) == 1 for quantidades in casos.values())
    erros = {(e["modelo"], e["dias"]): e["erro"] for e in resultado["erros"]}
    assert erros["sazonal", 90] < 1 < erros["persistencia", 90]
