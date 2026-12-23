import { elemento, legenda, linhas, porcento } from './grafico.js';

const AZUL = 'var(--azul)';
const LARANJA = 'var(--laranja)';
const CINZA = 'var(--faixa)';
const MESES = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
const INICIO_DO_MES = [0, 31, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335, 366];
const DIAS_ANTES = 120;
const DIAS_ATE_AVISAR = 7;
const DIA = 24 * 60 * 60 * 1000;
const METODOS = {
  persistencia: 'Supor que o nível não muda',
  tendencia: 'Seguir o ritmo dos últimos 30 dias',
  sazonal: 'Repetir a variação típica da época (usado aqui)',
};
// Escala de um só tom, do vazio ao cheio: [fundo, texto]
const ESCALA = [
  ['#cce3fd', '#191919'],
  ['#9dc8f7', '#191919'],
  ['#6aabf1', '#191919'],
  ['#2370cd', '#ffffff'],
  ['#0e3d7e', '#ffffff'],
];

const $ = (id) => document.getElementById(id);
const data = (iso) => new Date(`${iso}T00:00:00Z`);
const porExtenso = (d) =>
  d.toLocaleDateString('pt-BR', { day: 'numeric', month: 'long', year: 'numeric', timeZone: 'UTC' });
const curta = (d) => d.toLocaleDateString('pt-BR', { day: 'numeric', month: 'short', timeZone: 'UTC' });

/** Posição de 0 a 365 no ano, com 29 de fevereiro sempre presente. */
const posicao = (d) => INICIO_DO_MES[d.getUTCMonth()] + d.getUTCDate() - 1;

function diaDoAno(i) {
  const mes = INICIO_DO_MES.findLastIndex((inicio) => inicio <= i);
  return `${i - INICIO_DO_MES[mes] + 1} de ${MESES[mes]}`;
}

function volumeEm(r, d) {
  return r.anos[d.getUTCFullYear()]?.[posicao(d)] ?? null;
}

function mostrarTitulo(r) {
  const { volume } = r.atual;
  $('titulo').textContent = `${r.nome} está com ${porcento(volume)} do volume útil`;
  const frases = [`Medição de ${porExtenso(data(r.atual.data))}.`];
  if (Date.now() - data(r.atual.data) > DIAS_ATE_AVISAR * DIA)
    frases.push('Atenção: o painel parou de receber dados novos desde então.');
  if (r.ano_passado != null) {
    const diferenca = Math.round((volume - r.ano_passado) * 10) / 10;
    const texto = Math.abs(diferenca).toLocaleString('pt-BR');
    frases.push(
      diferenca === 0
        ? 'É o mesmo nível de um ano atrás.'
        : `São ${texto} pontos a ${diferenca > 0 ? 'mais' : 'menos'} que um ano atrás.`,
    );
  }
  const { anos_acima: acima, anos_comparados: total } = r;
  frases.push(
    acima === 0
      ? `É o maior nível para esta data em ${total + 1} anos de medição.`
      : `Dos ${total} anos anteriores, ${acima} ${acima === 1 ? 'estava' : 'estavam'} mais ${acima === 1 ? 'cheio' : 'cheios'} nesta data.`,
  );
  frases.push(`O ponto mais baixo foi ${porcento(r.minimo.volume)}, em ${porExtenso(data(r.minimo.data))}.`);
  $('resumo').textContent = frases.join(' ');
}

function mostrarAno(r, anoComparado) {
  const anoAtual = r.atual.data.slice(0, 4);
  const series = [
    { nome: anoComparado, cor: LARANJA, valores: r.anos[anoComparado] },
    { nome: anoAtual, cor: AZUL, valores: r.anos[anoAtual], rotulo: true },
  ];
  const faixa = { nome: 'comum para a época', cor: CINZA, valores: r.faixa };
  legenda($('legenda-ano'), [...series.toReversed(), { ...faixa, estilo: 'area' }]);
  linhas($('grafico-ano'), {
    series,
    faixa,
    marcas: MESES.map((mes, i) => [INICIO_DO_MES[i], mes]).filter((_, i) => innerWidth > 600 || i % 2 === 0),
    titulo: diaDoAno,
    descricao: `Volume de ${r.nome} em ${anoAtual}, comparado com ${anoComparado} e com a faixa comum. Use as setas para ler os valores.`,
  });
}

/** Liga os pontos previstos por retas, dia a dia. */
function interpolar(pontos, campo) {
  const valores = [];
  for (let p = 1; p < pontos.length; p += 1) {
    const [a, b] = [pontos[p - 1], pontos[p]];
    for (let dia = a.dia; dia < b.dia; dia += 1)
      valores.push(a[campo] + ((b[campo] - a[campo]) * (dia - a.dia)) / (b.dia - a.dia));
  }
  valores.push(pontos.at(-1)[campo]);
  return valores;
}

function mostrarPrevisao(r) {
  $('previsao').hidden = !r.previsao.length;
  if (!r.previsao.length) return;
  const hoje = data(r.atual.data);
  const { volume } = r.atual;
  const pontos = [
    { dia: 0, volume, minimo: volume, maximo: volume },
    ...r.previsao.map((p) => ({ ...p, dia: Math.round((data(p.data) - hoje) / DIA) })),
  ];
  const vazio = Array(DIAS_ANTES).fill(null);
  const minimos = interpolar(pontos, 'minimo');
  const maximos = interpolar(pontos, 'maximo');
  const dias = (i) => new Date(hoje.getTime() + (i - DIAS_ANTES) * DIA);
  const medidos = Array.from({ length: DIAS_ANTES + 1 }, (_, i) => volumeEm(r, dias(i)));
  const series = [
    { nome: 'medido', cor: AZUL, valores: medidos },
    {
      nome: 'previsto',
      cor: AZUL,
      estilo: 'tracejada',
      valores: [...vazio, ...interpolar(pontos, 'volume')],
      rotulo: true,
    },
  ];
  const faixa = {
    nome: 'faixa provável',
    cor: 'var(--trilho)',
    valores: [...vazio, ...minimos.map((baixo, i) => ({ baixo, alto: maximos[i] }))],
  };
  const fim = r.previsao.at(-1);
  $('nota-previsao').textContent =
    `Se a chuva vier como de costume, ${r.nome} chega a ${porExtenso(data(fim.data))} perto de ` +
    `${porcento(fim.volume)}. A faixa vai de ${porcento(fim.minimo)} a ${porcento(fim.maximo)}.`;
  legenda($('legenda-previsao'), [...series, { ...faixa, estilo: 'area' }]);
  linhas($('grafico-previsao'), {
    series,
    faixa,
    marcas: faixa.valores
      .map((_, i) => [i, dias(i)])
      .filter(([, d]) => d.getUTCDate() === 1)
      .map(([i, d]) => [i, MESES[d.getUTCMonth()]]),
    titulo: (i) => curta(dias(i)),
    descricao: `Volume medido e previsto de ${r.nome}. Use as setas para ler os valores.`,
  });
}

function mediaDoMes(valores, mes) {
  const doMes = valores.slice(INICIO_DO_MES[mes], INICIO_DO_MES[mes + 1]).filter((v) => v != null);
  return doMes.length ? doMes.reduce((a, b) => a + b, 0) / doMes.length : null;
}

function mostrarMapa(r) {
  const cabecalho = elemento('tr');
  cabecalho.append(
    elemento('th', { scope: 'col' }, 'Ano'),
    ...MESES.map((m) => elemento('th', { scope: 'col' }, m)),
  );
  const corpo = Object.keys(r.anos)
    .toReversed()
    .map((ano) => {
      const linha = elemento('tr');
      linha.append(elemento('th', { scope: 'row' }, ano));
      MESES.forEach((_, mes) => {
        const media = mediaDoMes(r.anos[ano], mes);
        if (media == null) {
          linha.append(elemento('td', {}, '–'));
          return;
        }
        const [fundo, texto] = ESCALA[Math.min(ESCALA.length - 1, Math.floor(media / 20))];
        linha.append(elemento('td', { style: `background: ${fundo}; color: ${texto}` }, Math.round(media)));
      });
      return linha;
    });
  $('mapa').replaceChildren(cabecalho, ...corpo);
}

function mostrarLista(reservatorios) {
  $('lista').replaceChildren(
    ...reservatorios.map((r) => {
      const item = elemento('li');
      const trilho = elemento('div', { class: 'trilho', 'aria-hidden': 'true' });
      trilho.append(elemento('div', { class: 'cheio', style: `width: ${Math.min(100, r.atual.volume)}%` }));
      if (r.ano_passado != null)
        trilho.append(elemento('div', { class: 'antes', style: `left: ${Math.min(100, r.ano_passado)}%` }));
      item.append(
        elemento('span', {}, r.nome),
        trilho,
        elemento('span', { class: 'valor' }, porcento(r.atual.volume)),
        elemento(
          'span',
          { class: 'passado' },
          r.ano_passado == null ? '' : `antes, ${porcento(r.ano_passado)}`,
        ),
      );
      return item;
    }),
  );
}

function mostrarAvaliacao({ erros, cobertura }) {
  const dias = cobertura.map((c) => c.dias);
  const erro = (modelo, d) => erros.find((e) => e.modelo === modelo && e.dias === d).erro;
  const cabecalho = elemento('tr');
  cabecalho.append(
    elemento('th', { scope: 'col' }, 'Erro médio, em pontos'),
    ...dias.map((d) => elemento('th', { scope: 'col' }, `${d} dias`)),
  );
  const corpo = Object.entries(METODOS).map(([modelo, nome]) => {
    const linha = elemento('tr');
    linha.append(elemento('th', { scope: 'row' }, nome));
    for (const d of dias) {
      const valor = erro(modelo, d);
      const melhor = Object.keys(METODOS).every((outro) => erro(outro, d) >= valor);
      const texto = valor.toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
      linha.append(elemento('td', { class: melhor ? 'melhor' : '' }, texto));
    }
    return linha;
  });
  $('avaliacao').replaceChildren(cabecalho, ...corpo);
  const dentro = Math.round(cobertura.at(-1).dentro * 100);
  $('nota-avaliacao').textContent =
    'Refizemos a previsão a cada 15 dias desde 2010, só com o que se sabia em cada data, e comparamos com o ' +
    `que aconteceu. A faixa deveria acertar 80% das vezes; em 90 dias, acertou ${dentro}%. ` +
    'Ela é um pouco estreita, então espere surpresas.';
}

function iniciar(dados) {
  const { reservatorios } = dados;
  const escolha = $('reservatorio');
  escolha.append(...reservatorios.map((r) => elemento('option', { value: r.id }, r.nome)));
  escolha.value = reservatorios.find((r) => r.nome === 'Itumbiara')?.id ?? reservatorios[0].id;

  const atual = () => reservatorios.find((r) => r.id === escolha.value);
  const desenhar = () => {
    mostrarAno(atual(), $('ano').value);
    mostrarPrevisao(atual());
  };
  const trocar = () => {
    const r = atual();
    const anos = Object.keys(r.anos).slice(0, -1).toReversed();
    $('ano').replaceChildren(...anos.map((ano) => elemento('option', {}, ano)));
    // Se o recorde é deste ano, ele não está na lista: compara com o ano passado.
    const doMinimo = r.minimo.data.slice(0, 4);
    $('ano').value = anos.includes(doMinimo) ? doMinimo : anos[0];
    mostrarTitulo(r);
    mostrarMapa(r);
    desenhar();
  };

  escolha.addEventListener('change', trocar);
  $('ano').addEventListener('change', desenhar);
  new ResizeObserver(desenhar).observe($('grafico-ano'));
  trocar();
  mostrarLista(reservatorios);
  mostrarAvaliacao(dados.avaliacao);
  const fonte = elemento(
    'a',
    { href: 'https://dados.ons.org.br/dataset/dados-hidrologicos-res' },
    'Dados abertos do ONS',
  );
  $('fonte').append(
    fonte,
    ` (licença Creative Commons Atribuição), até ${porExtenso(data(dados.atualizado_em))}.`,
  );
}

try {
  const resposta = await fetch('dados.json');
  if (!resposta.ok) throw new Error(`HTTP ${resposta.status}`);
  iniciar(await resposta.json());
} catch (erro) {
  console.error(erro);
  $('titulo').textContent = 'Não consegui carregar os dados';
  $('resumo').textContent = 'Rode "python -m paranaiba atualizar" e abra de novo.';
}
