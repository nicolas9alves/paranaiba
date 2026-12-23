# Reservatórios do Paranaíba

Quanta água há nos reservatórios da bacia do Paranaíba, como isso se compara com os últimos 26 anos e o que esperar dos próximos 90 dias.

O reservatório de Itumbiara chegou a **2,1% do volume útil em 4 de dezembro de 2020**. Em 21 de dezembro de 2026 estava em 66,8%, e só 2 dos 26 anos anteriores estavam mais cheios nessa data. O projeto baixa os dados abertos do ONS, monta um banco, testa três formas simples de previsão e mostra tudo em uma página.

![Painel do reservatório de Itumbiara](docs/painel.png)

## Como rodar

Precisa do [uv](https://docs.astral.sh/uv/), que cuida do Python e das dependências.

```bash
uv run python -m paranaiba atualizar   # baixa cerca de 41 MB na primeira vez
uv run python -m paranaiba ver         # abre o painel em http://127.0.0.1:8080
```

## Como funciona

```
ONS (Parquet por ano) → dados/brutos → DuckDB → site/dados.json → página
```

- `paranaiba/baixar.py`: baixa só o que falta. O ano corrente, o anterior e o cadastro são renovados, porque o ONS revisa os números.
- `paranaiba/sql/`: três etapas em SQL. Seleção dos reservatórios, limpeza com o motivo de cada descarte e volume por dia do ano.
- `paranaiba/previsao.py`: os três métodos e a avaliação deles no passado.
- `paranaiba/painel.py` e `site/`: um JSON e uma página em JavaScript puro, com gráficos em SVG.
- `consultas/`: perguntas respondidas direto em SQL.

```bash
uv run python -m paranaiba consulta anos_mais_secos
```

| Consulta | Pergunta |
| --- | --- |
| `anos_mais_secos` | Em que dia de cada ano Itumbiara chegou ao ponto mais baixo? |
| `recuperacao` | Depois da seca, quantos dias cada reservatório leva para voltar a 50%? |
| `regularizacao` | Quanto Itumbiara segura na cheia e solta na seca? |
| `leituras_descartadas` | O que foi descartado, e por quê? |

## Previsão

Erro médio em pontos percentuais do volume útil. A previsão foi refeita a cada 15 dias desde 2010, nos oito reservatórios, usando só o que se sabia em cada data (2.839 casos no prazo de 90 dias).

| Método | 7 dias | 30 dias | 60 dias | 90 dias |
| --- | ---: | ---: | ---: | ---: |
| Supor que o nível não muda | 2,3 | 8,1 | 14,4 | 19,6 |
| Seguir o ritmo dos últimos 30 dias | **1,8** | 7,1 | 13,5 | 20,1 |
| Repetir a variação típica da época | 2,1 | **6,5** | **9,7** | **11,9** |

- Para uma semana, basta olhar o ritmo recente. A partir de um mês, a época do ano pesa mais.
- A faixa de previsão deveria conter o valor real em 80% das vezes. Em 90 dias, conteve 70%: 66% nas previsões feitas até 2017 e 72% de 2018 em diante, quando já havia mais anos de histórico.
- A variação é medida como parte do espaço livre que encheu, ou da água que saiu. A primeira versão somava pontos percentuais: errava quase o mesmo (12,2 em 90 dias), mas previa 100% com certeza total em reservatório já cheio.

## Cuidados com os dados

- Só entram reservatórios com pelo menos 500 hm³ de volume útil. Nas usinas pequenas o percentual oscila sem relação com a seca, e o ONS chega a registrar valores como −6.088%.
- Leituras de antes da usina operar são descartadas. Também saem as abaixo de 0% e as acima de 110%; um pouco acima de 100% é possível em cheia.
- O processo para, em vez de publicar número errado, se mais de 5% das leituras de um reservatório forem descartadas, se ele ficar mais de 10 dias sem leitura, se o nível saltar mais de 25 pontos em um dia (o maior salto desde 2000 foi de 10) ou se o cadastro mudar de formato.
- Se os dados pararem de chegar, a página avisa. O GitHub desliga as tarefas agendadas de um repositório parado há 60 dias; para religar, rode o fluxo `Painel` na aba Actions.

## Testes

```bash
uv run pytest
```

São 61 testes, com dados inventados e sem internet. Eles conferem os descartes, o ano bissexto, o download interrompido e que a previsão não usa dados do futuro.

## Limitações

- A previsão não usa chuva nem as decisões de operação das usinas, só o histórico do próprio nível.
- Batalha e Serra do Facão começaram a operar depois de 2010 e têm menos anos para comparar.
- É um estudo. Para decisões, consulte o ONS e a ANA.

## Fonte e licença

Dados: [ONS, Dados Hidrológicos de Reservatórios](https://dados.ons.org.br/dataset/dados-hidrologicos-res), licença Creative Commons Atribuição.

Código: Nícolas Alves, licença [MIT](LICENSE).
