import json
from pathlib import Path

import pytest

from paranaiba import banco, painel

CONSULTAS = Path(__file__).parent.parent / "consultas"


@pytest.mark.parametrize(
    ("id_", "usina", "nome"),
    [
        ("X", "SERRA DO FACÃO", "Serra do Facão"),
        ("X", "CORUMBÁ IV", "Corumbá IV"),
        ("PREMBO", "THEODOMIRO CARNEIRO SANTIAGO (EMBORCAÇÃO)", "Emborcação"),
    ],
)
def test_nome_legivel(id_, usina, nome):
    assert painel.nome_legivel(id_, usina) == nome


def test_json_do_painel(pasta, tmp_path):
    destino = tmp_path / "dados.json"
    with banco.montar(pasta) as conn:
        painel.gravar(conn, destino)
    dados = json.loads(destino.read_text(encoding="utf-8"))
    (reservatorio,) = dados["reservatorios"]
    assert dados["atualizado_em"] == "2012-06-30" == reservatorio["atual"]["data"]
    assert reservatorio["nome"] == "Serra do Teste"
    assert all(len(valores) == 366 for valores in reservatorio["anos"].values())
    assert reservatorio["anos"]["2011"][59] is None and reservatorio["anos"]["2012"][59] is not None
    assert len(reservatorio["faixa"]) == 366 and reservatorio["faixa"][59] is None
    assert reservatorio["anos_comparados"] == 11
    assert [p["data"] for p in reservatorio["previsao"]] == [
        "2012-07-07",
        "2012-07-30",
        "2012-08-29",
        "2012-09-28",
    ]
    assert sum(linha["total"] for linha in dados["leituras"]) == 4201


@pytest.mark.parametrize("consulta", sorted(CONSULTAS.glob("*.sql")), ids=lambda p: p.stem)
def test_consultas_prontas_rodam(pasta, consulta):
    with banco.montar(pasta) as conn:
        conn.execute(consulta.read_text(encoding="utf-8")).fetchall()
