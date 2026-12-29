(() => {
  'use strict';
  const en = document.documentElement.lang === 'en';
  const t = (zh, english) => en ? english : zh;
  const get = id => document.getElementById(id);
  const data = JSON.parse(get('data-darkCases').textContent);
  const clay = '#a74521';
  const compact = window.matchMedia('(max-width: 650px)');
  const percent = n => (100*n).toFixed(3) + '%';

  const draw = guideChart;

  function roundTrip(id, values, limit, options = {}) {
    const width = options.period || 1;
    const axis = options.period ? options.coordinate : t('圈数', 'round trips');
    draw(id, [...values, values[0]], axis, options.amplitude ? '|ψ|' : '|ψ|²',
      [-width/2, width/2], [0, limit], options);
  }

  function frame(prefix) {
    const path = get(prefix + '-path').value;
    const entry = data[path];
    const slider = get(prefix + '-frame');
    const last = entry.frames.length-1;
    if (!slider.dataset.ready) {
      slider.max = last;
      slider.value = last;
      slider.dataset.ready = 'true';
    } else if (Number(slider.max) !== last) {
      const previous = Number(slider.value)/Number(slider.max);
      slider.max = last;
      slider.value = Math.round(previous*last);
    }
    const current = entry.frames[Number(slider.value)];
    const clock = prefix === 'shift' ? current.time + ' ns' : 'T = ' + current.time;
    get(prefix + '-clock').textContent = clock;
    slider.setAttribute('aria-valuetext', clock);
    return { current, entry, path };
  }

  function front() {
    const { current, entry, path } = frame('front');
    const alternate = entry.coefficient === 0.5;
    const coordinate = alternate ? 'y' : 'τ';
    const period = Math.abs(entry.period - 100/3) < 1e-8 ? '100/3' : +entry.period.toFixed(3);
    get('front-settings').textContent =
      'c = ' + (alternate ? '1/2' : '1') + ' · W = ' + period + ' · N = ' + entry.modes;
    const row = entry.trace[current.traceIndex];
    const level = current.kind === 'notches' ? (current.low+current.high)/2 : undefined;
    const view = get('front-axis');
    get('front-profile').setAttribute('aria-label', view.selectedOptions[0].textContent);
    if (view.value === 'spectrum') {
      draw('front-profile', current.db, 'μ', t('相对泵模 (dB)', 'Relative to pump (dB)'),
        [-60, 60], [-160, 0], { bars: true });
    } else {
      const amplitude = view.value === 'amplitude';
      roundTrip('front-profile', amplitude ? current.wave.map(Math.sqrt) : current.wave,
        amplitude ? 3 : 7, { period: entry.period, coordinate, amplitude,
          level: amplitude && level !== undefined ? Math.sqrt(level) : level });
    }
    const missing = current.kind === 'cw' ? t('连续波', 'CW') : t('未分辨', 'unresolved');
    get('front-values').textContent = [
      t('总宽 ', 'Total width ') + (row[2] === null ? missing : row[2].toFixed(3)),
      t('谷底 ', 'Minimum ') + row[3].toFixed(4),
      t('非泵 ', 'Comb ') + row[1].toFixed(5),
    ].join('  ·  ');
    const column = Number(get('front-signal').value);
    const values = entry.trace.map(r => r[column]);
    const axis = ['', t('非泵强度', 'Comb intensity'), t('总宽', 'Width'), t('谷底', 'Minimum')][column];
    const cut = /detune|drive/.test(path) ? 33 : undefined;
    draw('front-trace', values, 'T', axis, [0, 80],
      [0, Math.max(1, Math.ceil(Math.max(...values)))], { cut, cursor: [row[0], row[column]] });
  }

  function shift() {
    const { current, entry } = frame('shift');
    const list = get('shift-rows');
    list.replaceChildren();
    entry.rows.forEach((row, i) => {
      const line = document.createElement('div');
      if (i === current.row) line.setAttribute('aria-current', 'step');
      const shifts = row.shifts.map(([mu, b]) => 'b(' + mu + ') = ' + b).join(', ');
      line.textContent = row.start + ' ns · ' + shifts + ' MHz · ' +
        t('表中 / 有效失谐 ', 'set / effective detuning ') +
        row.delta.toFixed(2) + ' / ' + row.effective.toFixed(2) + ' MHz';
      list.append(line);
    });
    draw('shift-lines', current.db, 'μ', t('模功率 (dB)', 'Line power (dB)'),
      [-64, 64], [-140, 0], { bars: true });
    roundTrip('shift-wave', current.wave, 10);
    const odd = current.odd === null ? '—' : percent(current.odd);
    get('shift-values').textContent = [
      current.fsr ? current.fsr + ' FSR' : t('间距未确认', 'Spacing unresolved'),
      t('暗谷数 ', 'Notches ') + current.count,
      t('奇数模 / 非泵 ', 'Odd / comb ') + odd,
    ].join('  ·  ');
  }
  function ports() {
    const key = get('port-path').value;
    const bright = data['E08-' + key + 'bright-v1'];
    const dark = data['E08-' + key + 'dark-v1'];
    roundTrip('port-bright', bright.wave, 40, { half: true, color: clay });
    roundTrip('port-dark', dark.wave, 40, { half: true });
    const container = get('port-shares');
    container.replaceChildren();
    for (const [field, name] of [
      ['internal', t('腔内非泵 / 腔内总功率', 'Intracavity comb / total cavity power')],
      ['external', t('直通非泵 / 入射泵功率', 'Through comb / input pump power')],
      ['residual', t('直通残余泵 / 入射泵功率', 'Through pump / input pump power')],
    ]) {
      const block = document.createElement('div');
      block.className = 'dl-share';
      block.textContent = name;
      for (const [label, power] of [[t('亮', 'Bright'), bright[field]], [t('暗', 'Dark'), dark[field]]]) {
        const row = document.createElement('div');
        const scale = document.createElement('i');
        const bar = document.createElement('span');
        const value = document.createElement('strong');
        bar.style.width = (100*power) + '%';
        scale.append(bar);
        value.textContent = percent(power);
        row.append(label, scale, value);
        block.append(row);
      }
      container.append(block);
    }
    const error = item => Math.abs(item.external + item.residual - 1).toExponential(2);
    const note = key === 'wide' ? t('亮初态已回到连续波。', 'The bright preparation returned to CW. ') : '';
    get('port-check').textContent = note + t('输出收支差的绝对值（亮 / 暗） ', 'Absolute balance error (bright / dark) ') +
      error(bright) + ' / ' + error(dark);
  }

  for (const [drawLab, ids] of [
    [front, ['front-path', 'front-frame', 'front-signal', 'front-axis']],
    [shift, ['shift-path', 'shift-frame']],
    [ports, ['port-path']],
  ]) {
    for (const id of ids) get(id).addEventListener('input', drawLab);
    compact.addEventListener('change', drawLab);
    drawLab();
  }
})();
