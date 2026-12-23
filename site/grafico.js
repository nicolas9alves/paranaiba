// Gráfico de linhas em SVG com eixo de 0 a 100%.

const SVG = 'http://www.w3.org/2000/svg';
const MARGEM = { topo: 12, direita: 56, base: 26, esquerda: 40 };

const dica = document.getElementById('dica');

export function elemento(nome, atributos = {}, texto) {
  const no = document.createElement(nome);
  for (const [chave, valor] of Object.entries(atributos)) no.setAttribute(chave, valor);
  if (texto !== undefined) no.textContent = texto;
  return no;
}

function svg(nome, atributos, texto) {
  const no = document.createElementNS(SVG, nome);
  for (const [chave, valor] of Object.entries(atributos)) no.setAttribute(chave, valor);
  if (texto !== undefined) no.textContent = texto;
  return no;
}

export function porcento(valor) {
  return valor == null ? 'sem dado' : `${valor.toLocaleString('pt-BR', { maximumFractionDigits: 1 })}%`;
}

export function legenda(lista, itens) {
  lista.replaceChildren(
    ...itens.map(({ nome, cor, estilo = '' }) => {
      const item = elemento('li');
      item.append(elemento('span', { class: `chave ${estilo}`, style: `--cor: ${cor}` }), nome);
      return item;
    }),
  );
}

function mostrarDica(evento, titulo, linhas) {
  dica.replaceChildren(
    elemento('p', { class: 'quando' }, titulo),
    ...linhas.map(({ nome, cor, estilo = '', texto }) => {
      const linha = elemento('p');
      const chave = elemento('span', { class: `chave ${estilo}`, style: `--cor: ${cor}` });
      linha.append(chave, elemento('strong', {}, texto), nome);
      return linha;
    }),
  );
  dica.hidden = false;
  const { width, height } = dica.getBoundingClientRect();
  const x = evento.clientX + 16 + width > innerWidth ? evento.clientX - width - 16 : evento.clientX + 16;
  dica.style.left = `${Math.max(8, x)}px`;
  dica.style.top = `${Math.max(8, evento.clientY - height - 12)}px`;
}

/** Um dia sem valor não corta a linha (29 de fevereiro falta em três de cada quatro anos); dois cortam. */
function caminho(valores, x, y) {
  let anterior = -Infinity;
  let d = '';
  valores.forEach((valor, i) => {
    if (valor == null) return;
    d += `${i - anterior <= 2 ? 'L' : 'M'}${x(i).toFixed(1)},${y(valor).toFixed(1)}`;
    anterior = i;
  });
  return d;
}

function area(faixa, x, y) {
  const pontos = faixa.map((f, i) => f && [x(i), y(f.baixo), y(f.alto)]).filter(Boolean);
  const cima = pontos.map(([px, , alto]) => `${px.toFixed(1)},${alto.toFixed(1)}`);
  const baixo = pontos.map(([px, base]) => `${px.toFixed(1)},${base.toFixed(1)}`).reverse();
  return `M${[...cima, ...baixo].join('L')}Z`;
}

/**
 * series: [{ nome, cor, valores, estilo?, rotulo? }]; faixa: { nome, cor, valores: [{ baixo, alto }] }.
 * marcas: [[posição, texto]] do eixo horizontal; titulo(i): cabeçalho da dica.
 */
export function linhas(caixa, { series, faixa, marcas, titulo, descricao }) {
  const total = faixa.valores.length;
  const largura = Math.max(300, caixa.clientWidth);
  const altura = Math.min(340, Math.max(240, largura * 0.45));
  const direita = largura - MARGEM.direita;
  const base = altura - MARGEM.base;
  const x = (i) => MARGEM.esquerda + (i / (total - 1)) * (direita - MARGEM.esquerda);
  const y = (v) => base - (v / 100) * (base - MARGEM.topo);

  const desenho = svg('svg', {
    viewBox: `0 0 ${largura} ${altura}`,
    height: altura,
    role: 'img',
    tabindex: 0,
    'aria-label': descricao,
  });
  desenho.append(svg('path', { class: 'area', d: area(faixa.valores, x, y), style: `--cor: ${faixa.cor}` }));
  for (const v of [0, 25, 50, 75, 100]) {
    desenho.append(svg('line', { class: 'grade', x1: MARGEM.esquerda, x2: direita, y1: y(v), y2: y(v) }));
    desenho.append(svg('text', { x: MARGEM.esquerda - 6, y: y(v) + 4, 'text-anchor': 'end' }, `${v}%`));
  }
  for (const [i, texto] of marcas) desenho.append(svg('text', { x: x(i), y: altura - 6 }, texto));

  for (const { valores, cor, estilo = '', rotulo } of series) {
    desenho.append(
      svg('path', { class: `serie ${estilo}`, d: caminho(valores, x, y), style: `--cor: ${cor}` }),
    );
    const fim = valores.findLastIndex((v) => v != null);
    if (!rotulo || fim < 0) continue;
    desenho.append(
      svg('circle', { class: 'ponto', cx: x(fim), cy: y(valores[fim]), r: 5, style: `--cor: ${cor}` }),
      svg('text', { class: 'rotulo', x: x(fim) + 9, y: y(valores[fim]) + 4 }, porcento(valores[fim])),
    );
  }

  const mira = svg('line', { class: 'mira', y1: MARGEM.topo, y2: base, visibility: 'hidden' });
  desenho.append(mira);
  let atual = total - 1;

  function apontar(i, evento) {
    atual = Math.min(total - 1, Math.max(0, i));
    mira.setAttribute('x1', x(atual));
    mira.setAttribute('x2', x(atual));
    mira.setAttribute('visibility', 'visible');
    const comum = faixa.valores[atual];
    const itens = series
      .filter(({ valores }) => valores[atual] != null)
      .map((s) => ({ ...s, texto: porcento(s.valores[atual]) }));
    if (comum)
      itens.push({ ...faixa, estilo: 'area', texto: `${porcento(comum.baixo)} a ${porcento(comum.alto)}` });
    mostrarDica(evento, titulo(atual), itens);
  }

  function esconder() {
    mira.setAttribute('visibility', 'hidden');
    dica.hidden = true;
  }

  function seguir(evento) {
    const caixaSvg = desenho.getBoundingClientRect();
    const px = ((evento.clientX - caixaSvg.left) / caixaSvg.width) * largura;
    const fracao = (px - MARGEM.esquerda) / (direita - MARGEM.esquerda);
    apontar(Math.round(fracao * (total - 1)), evento);
  }
  desenho.addEventListener('pointermove', seguir);
  desenho.addEventListener('pointerdown', seguir);
  // No toque, levantar o dedo também dispara pointerleave; a dica fica até tocar em outro lugar.
  desenho.addEventListener('pointerleave', (evento) => evento.pointerType === 'mouse' && esconder());
  desenho.addEventListener('blur', esconder);
  desenho.addEventListener('keydown', (evento) => {
    const passo = { ArrowLeft: -1, ArrowRight: 1, PageUp: -30, PageDown: 30 }[evento.key];
    if (evento.key === 'Escape') esconder();
    if (!passo) return;
    evento.preventDefault();
    const caixaSvg = desenho.getBoundingClientRect();
    const destino = Math.min(total - 1, Math.max(0, atual + passo));
    const clientX = caixaSvg.left + (x(destino) / largura) * caixaSvg.width;
    apontar(destino, { clientX, clientY: caixaSvg.top + altura / 2 });
  });
  caixa.replaceChildren(desenho);
}
