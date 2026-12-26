(() => {
  'use strict';
  const en = document.documentElement?.lang === 'en';
  const el = id => document.getElementById('atlas-' + id);
  const { grid, cuts } = JSON.parse(document.getElementById('data-atlas').textContent);
  const view = el('view'), delta = el('delta'), x = el('x'), plot = el('plot');
  const X = [...new Set(grid.map(p => p.x))];
  const D = [...new Set(grid.map(p => p.delta))];
  const categories = {
    CW: ['C', '#e0ecf1'], SMI: ['M', '#84c9c2'], UMI: ['m', '#ffcc93'],
    SCS: ['S', '#116663'], UCS: ['s', '#a64421'], '?': ['?', '#f4f1e9']
  };
  const key = (d, p) => d + ',' + p;
  const data = new Map([...grid, ...cuts].map(p => [key(p.delta, p.x), p]));
  let ds, xs;
  const label = (left, y, name, color = '#163b49', anchor = 'middle') =>
    '<text x="' + left + '" y="' + y + '" text-anchor="' + anchor +
    '" fill="' + color + '" font-size="14">' + name + '</text>';

  function options(select, values) {
    const previous = select.value;
    select.replaceChildren(...values.map(v => new Option(v, v)));
    const nearest = values.reduce((a, b) =>
      Math.abs(a - previous) <= Math.abs(b - previous) ? a : b);
    select.value = String(nearest);
  }

  function describe() {
    const point = data.get(key(delta.value, x.value));
    const i = ds.indexOf(point.delta), j = xs.indexOf(point.x);
    const box = el('cursor');
    box.setAttribute('x', 90 + i * 578 / ds.length);
    box.setAttribute('y', 25 + (xs.length - 1 - j) * 442 / xs.length);
    const span = point.span === 0 ? (en ? 'below 5 × 10⁻⁹' : '小于 5 × 10⁻⁹') : point.span.toPrecision(4);
    const energy = point.x === 0 ? (en ? 'decayed to numerical zero' : '衰减到数值零') : point.energy_pj.toPrecision(5) + ' pJ';
    if (en) {
      el('value').textContent = 'Δ = ' + point.delta + ', X = ' + point.x +
        '. Candidate ' + point.candidate + ', final energy ' + energy +
        (point.x === 0 ? '. No shape assigned to the final field.' : ', regions above half maximum ' +
          point.peaks + ', peak-to-peak energy range divided by the mean in the final window ' + span + '.');
      return;
    }
    el('value').textContent = 'Δ = ' + point.delta + '，X = ' + point.x +
      '。候选 ' + point.candidate + '，末帧能量' + (point.x === 0 ? '' : ' ') + energy +
      (point.x === 0 ? '，不解释末态形态。' : '，半高峰区 ' + point.peaks +
        ' 个，尾窗能量峰峰差与均值之比 ' + span + '。');
  }

  function display() {
    const everyOther = (_, i) => i % 2 === 0;
    ds = view.value === 'cuts' ? [0, 2.5, 3.9, 4.8] :
      (view.value === 'coarse' ? D.filter(everyOther) : D);
    xs = view.value === 'coarse' ? X.filter(everyOther) : X;
    options(delta, ds);
    options(x, xs);
    const w = 578 / ds.length, h = 442 / xs.length;
    const counts = new Map(Object.keys(categories).map(name => [name, 0]));
    const comma = en ? ', ' : '，';
    let marks = label(75, 17, 'X', undefined, 'end') + label(379, 516, en ? 'Detuning Δ' : '失谐 Δ');
    xs.forEach((power, j) => {
      const top = 25 + (xs.length - 1 - j) * h;
      marks += label(78, top + h / 2 + 5, power, undefined, 'end');
      ds.forEach((detuning, i) => {
        const left = 90 + i * w;
        const { candidate } = data.get(key(detuning, power));
        const [symbol, color] = categories[candidate];
        counts.set(candidate, counts.get(candidate) + 1);
        const foreground = ['SCS', 'UCS'].includes(candidate) ? 'white' : '#152c33';
        marks += '<g data-col="' + i + '" data-row="' + j + '"><title>Δ = ' + detuning +
          comma + 'X = ' + power + comma + candidate + '</title><rect x="' + left + '" y="' + top +
          '" width="' + w + '" height="' + h + '" stroke="white" fill="' + color + '"/>' +
          label(left + w / 2, top + h / 2 + 5, ds.length === 4 ? candidate : symbol, foreground) + '</g>';
        if (!j && (ds.length <= 4 || i % (ds.length === 17 ? 4 : 2) === 0)) {
          marks += label(left + w / 2, 487, detuning);
        }
      });
    });
    plot.innerHTML = marks + '<rect id="atlas-cursor" width="' + w + '" height="' + h +
      '" stroke="#111a22" stroke-width="3" pointer-events="none" fill="none"/>';
    el('counts').textContent = view.selectedOptions[0].textContent + (en ? ' · ' : '，共 ') + ds.length * xs.length +
      (en ? ' points including zero drive. ' : ' 个点，含零驱动。') +
      [...counts].map(([name, n]) => name + ' ' + n).join('　');
    describe();
  }
  plot.addEventListener('click', e => {
    const cell = e.target.closest('[data-col]');
    if (cell) {
      delta.selectedIndex = Number(cell.dataset.col);
      x.selectedIndex = Number(cell.dataset.row);
      describe();
    }
  });
  view.onchange = display;
  delta.onchange = x.onchange = describe;
  display();
  delta.value = String(D[8]);
  x.value = String(X[8]);
  describe();
})();
