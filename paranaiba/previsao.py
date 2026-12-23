"""Três previsões simples do volume e a comparação entre elas em datas passadas.

As séries são dicionários {data: volume em %}. Cada previsão usa só o que já se sabia no dia em que foi feita.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from statistics import mean, median, quantiles

HORIZONTES = (7, 30, 60, 90)
ANOS_MINIMOS = 5
DIAS_TENDENCIA = 30


@dataclass(frozen=True)
class Previsao:
    volume: float
    minimo: float | None = None
    maximo: float | None = None


def limitar(volume):
    return min(100.0, max(0.0, volume))


def variacao_relativa(antes, depois):
    """Enchendo, a parte do espaço livre que foi ocupada (0 a 1). Esvaziando, a parte da água que saiu (-1 a 0)."""
    antes, depois = limitar(antes), limitar(depois)
    if depois > antes:
        return (depois - antes) / (100 - antes)
    return (depois - antes) / antes if antes else 0.0


def aplicar(volume, variacao):
    volume = limitar(volume)
    return volume + variacao * (100 - volume if variacao > 0 else volume)


def mesmo_dia(data, ano):
    """A data em outro ano; 29 de fevereiro vira 28 quando não existe."""
    try:
        return data.replace(year=ano)
    except ValueError:
        return date(ano, 2, 28)


def variacoes_passadas(serie, origem, horizonte):
    """Quanto o volume mudou, em cada ano anterior, no mesmo trecho do calendário."""
    variacoes = []
    for ano in range(min(serie).year, origem.year):
        inicio = mesmo_dia(origem, ano)
        fim = inicio + timedelta(days=horizonte)
        if fim <= origem and inicio in serie and fim in serie:
            variacoes.append(variacao_relativa(serie[inicio], serie[fim]))
    return variacoes


def persistencia(serie, origem, horizonte):
    return Previsao(serie[origem])


def tendencia(serie, origem, horizonte):
    antes = origem - timedelta(days=DIAS_TENDENCIA)
    if antes not in serie:
        return None
    por_dia = (serie[origem] - serie[antes]) / DIAS_TENDENCIA
    return Previsao(limitar(serie[origem] + por_dia * horizonte))


def sazonal(serie, origem, horizonte):
    variacoes = variacoes_passadas(serie, origem, horizonte)
    if len(variacoes) < ANOS_MINIMOS:
        return None
    decis = quantiles(variacoes, n=10, method="inclusive")
    atual = serie[origem]
    return Previsao(aplicar(atual, median(variacoes)), aplicar(atual, decis[0]), aplicar(atual, decis[-1]))


MODELOS = {"persistencia": persistencia, "tendencia": tendencia, "sazonal": sazonal}


def origens(serie, de, passo_dias=15):
    dia = max(de, min(serie))
    while dia <= max(serie):
        if dia in serie:
            yield dia
        dia += timedelta(days=passo_dias)


def avaliar(series, de):
    """Erro absoluto médio, em pontos percentuais, de cada modelo e horizonte.

    Só entram as datas em que os três modelos conseguem prever, para a comparação ser justa.
    """
    erros = {(modelo, h): [] for modelo in MODELOS for h in HORIZONTES}
    dentro = {h: [] for h in HORIZONTES}
    for serie in series:
        for origem in origens(serie, de):
            for h in HORIZONTES:
                real = serie.get(origem + timedelta(days=h))
                previsoes = {nome: modelo(serie, origem, h) for nome, modelo in MODELOS.items()}
                if real is None or None in previsoes.values():
                    continue
                for nome, previsao in previsoes.items():
                    erros[nome, h].append(abs(previsao.volume - real))
                faixa = previsoes["sazonal"]
                dentro[h].append(faixa.minimo <= real <= faixa.maximo)
    return {
        "erros": [
            {"modelo": modelo, "dias": h, "erro": mean(valores), "casos": len(valores)}
            for (modelo, h), valores in erros.items()
            if valores
        ],
        "cobertura": [{"dias": h, "dentro": mean(casos)} for h, casos in dentro.items() if casos],
    }


def prever(serie):
    origem = max(serie)
    saida = []
    for h in HORIZONTES:
        previsao = sazonal(serie, origem, h)
        if previsao:
            data = origem + timedelta(days=h)
            saida.append(
                {
                    "data": data.isoformat(),
                    "volume": round(previsao.volume, 1),
                    "minimo": round(previsao.minimo, 1),
                    "maximo": round(previsao.maximo, 1),
                }
            )
    return saida
