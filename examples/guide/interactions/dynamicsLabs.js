(() => {
  'use strict';
  const get = id => document.getElementById(id);
  const en = document.documentElement.lang === 'en';
  const t = (zh, english) => en ? english : zh;
  const data = JSON.parse(get('data-dynamics').textContent);
  const percent = n => (100*n).toFixed(2) + '%';
  const unresolved = t('未分辨', 'unresolved');
  const fixed = (v, digits = 3) => v == null ? unresolved : v.toFixed(digits);
  const draw = guideChart;

  function waveform(id, samples, top) {
    draw(id, [...samples, samples[0]], 'θ / 2π', '|ψ|²', [-.5, .5], [0, top], { half: true });
  }

  function spectrum(id, db, half = true) {
    const k = (db.length - 1) / 2;
    draw(id, db, 'μ', t('相对功率 (dB)', 'Relative power (dB)'), [-k, k],
         [-120, Math.max(20, Math.ceil(Math.max(...db)))], { bars: true, half });
  }

  function row(box, label, text, ratio) {
    const line = document.createElement('div');
    const fill = document.createElement('i');
    fill.style.width = (100*ratio) + '%';
    const read = document.createElement('strong');
    read.textContent = text;
    const name = document.createElement('span');
    name.textContent = label;
    line.append(name, fill, read);
    box.append(line);
  }

  // Time, modal spectrum and fast-time samples always come from the same field.
  const frame = get('breath-frame');
  const play = get('breath-toggle');
  let timer;
  function stop() {
    clearInterval(timer);
    timer = undefined;
    play.textContent = t('播放', 'Play');
    play.setAttribute('aria-pressed', 'false');
  }

  function breathing() {
    const key = get('breath-path').value;
    const b = data.breathing[key];
    const i = frame.valueAsNumber;
    const source = get('breath-source').value;
    const paired = source === 'right' || source === 'outer';
    const a = paired ? b.left : b[source];
    const overlay = paired ? b[source] : undefined;
    const all = paired ? [...a, ...overlay] : a;
    const lo = Math.min(...all), hi = Math.max(...all);
    const pad = (hi - lo)*.08;
    const clock = b.time[i];
    get('breath-clock').value = 'T = ' + clock.toFixed(2);
    const measurement = key === 'yu' ? '20–40' : '45–60';
    get('breath-period').textContent = t('非泵强度周期 ', 'Non-pump period ') + fixed(b.period, 5) +
      ' (T = ' + measurement + ')';
    get('breath-window').textContent = t('回放 ', 'Replay ') + 'T = ' + b.time[0] + '–' + b.time.at(-1);
    waveform('breath-wave', b.wave[i], key === 'yu' ? 20 : 50);
    spectrum('breath-lines', b.db[i]);
    draw('breath-trace', a, 'T', paired ? t('谱片强度', 'Band intensity')
      : source === 'peak' ? 'max |ψ|²' : 'Σ (μ ≠ 0) |uμ|²',
      [b.time[0], b.time.at(-1)], [lo-pad, hi+pad], { overlay, cursor: [clock, a[i]] });
    get('breath-read').textContent = paired
      ? t('实线 A ', 'Solid A ') + fixed(a[i], 5) + t('，虚线 B ', ', dashed B ') +
        fixed(overlay[i], 5) + t('。基频相位差 B − A ', '. Fundamental phase B − A ') + '(T = ' + measurement + ') ' +
        fixed(source === 'right' ? b.mirror : b.wing, 4).replace('-0.0000', '0.0000') + ' rad.'
      : t('当前读数 ', 'Reading ') + fixed(a[i], 5) +
        t('。峰值使用完整网格测量。上图只抽取 256 个空间样本。', '. Peak measurements use the full grid. The waveform displays 256 spatial samples.');
  }
  get('breath-path').addEventListener('change', event => {
    stop();
    frame.max = data.breathing[event.target.value].time.length-1;
    frame.value = 0;
    breathing();
  });
  frame.addEventListener('input', () => { stop(); breathing(); });
  get('breath-source').addEventListener('change', breathing);
  play.addEventListener('click', () => {
    if (timer !== undefined) return stop();
    if (frame.value === frame.max) frame.value = 0;
    play.textContent = t('暂停', 'Pause');
    play.setAttribute('aria-pressed', 'true');
    breathing();
    timer = setInterval(() => {
      if (!play.getClientRects().length) return stop();
      frame.stepUp();
      breathing();
      if (frame.value === frame.max) stop();
    }, 75);
  });
  document.addEventListener('visibilitychange', stop);
  window.addEventListener('hashchange', stop);
  window.addEventListener('beforeprint', stop);
  stop();

  function selection() {
    const group = data.selection;
    const key = get('pattern-launch').value;
    const slider = get('pattern-seed');
    const train = key === 'train';
    slider.closest('label').hidden = train;
    slider.disabled = train;
    const seed = train ? 42 : slider.valueAsNumber;
    get('pattern-key').value = seed;
    const pair = group.seeds[seed];
    const p = train ? group.train : pair[key];
    waveform('pattern-wave', p.wave, Math.ceil(Math.max(...p.wave)*1.04));
    spectrum('pattern-lines', p.db);
    get('pattern-time').textContent = train ? 'CPU · T = 80' : group.backend.toUpperCase() + ' · T = 160';
    const spacing = entry => entry.k == null ? unresolved : entry.k + ' FSR';
    get('pattern-read').textContent = [
      t('梳距 ', 'Spacing ') + spacing(p), t('峰数 ', 'Peaks ') + p.peaks,
      t('最强模对 ±', 'Strongest pair ±') + p.pair,
      t('非泵份额 ', 'Comb share ') + percent(p.comb), 'H = ' + fixed(p.harmonic)
    ].join(' · ');
    get('pattern-pair').textContent = train
      ? t('高失谐对照只用种子 42，不计入配对统计。', 'The high-detuning control uses seed 42 only and is excluded from the paired sample.')
      : t('同一种子，自由选态 → 预制 ', 'Same seed, free → seeded ') + spacing(pair.free) + ' → ' + spacing(pair.roll);
    const counts = get('pattern-count');
    counts.replaceChildren();
    counts.hidden = train;
    if (train) return;
    const labels = Object.values(group.seeds).map(s => spacing(s[key]));
    for (const k of new Set(labels)) {
      const count = labels.filter(x => x === k).length;
      row(counts, k, count + ' / ' + labels.length, count / labels.length);
    }
  }
  get('pattern-seed').addEventListener('input', selection);
  get('pattern-launch').addEventListener('change', selection);

  function probes() {
    const p = data.probes[get('probe-window').valueAsNumber-1];
    get('probe-time').value = 'T = ' + p.end;
    const change = series => {
      const mean = series.reduce((a, b) => a+b, 0)/series.length;
      return series.map(v => 100*(v/mean - 1));
    };
    const range = [p.end-10, p.end];
    draw('probe-sites', change(p.even), 'T', t('偶数组 · 奇数组 (%)', 'Even · odd (%)'),
         range, [-25, 25], { half: true, overlay: change(p.odd) });
    const top = get('probe-zoom').checked ? .5 : 25;
    draw('probe-ring', change(p.total), 'T', t('全环平均 (%)', 'Ring average (%)'),
         range, [-top, top], { half: true });
    get('probe-stat').textContent = [
      t('局部周期 ', 'Local period ') + fixed(p.period, 5),
      t('奇−偶相差 ', 'Odd − even ') + (p.phase == null ? unresolved : fixed(p.phase, 4)+' rad'),
      t('偶组极差 ', 'Even span ') + percent(p.span),
      t('全腔极差 ', 'Total span ') + percent(p.meanSpan)
    ].join(' · ');
  }
  get('probe-window').addEventListener('input', probes);
  get('probe-zoom').addEventListener('change', probes);

  const map = get('pump-map');
  const path = get('pump-path');
  const shift = get('pump-s');
  const off = get('pump-off');
  let selected = 40;
  function pointName(p) {
    return 'Δc = ' + p.delta.toFixed(2) + ' · X = ' + p.x.toFixed(3) + ' · s = ' + p.s.toFixed(2) +
      ' · Δp = ' + p.delta_p.toFixed(2);
  }
  function describe(p) {
    const states = {
      cw: t('连续波', 'CW'), single: t('单脉冲候选', 'Single-pulse candidate'),
      unsettled: t('未稳定', 'Unsettled')
    };
    get('pump-point').textContent = pointName(p) + ' · ' + states[p.state] +
      t(' · 峰均比 ', ' · Peak/mean ') + fixed(p.peak_to_mean, 2);
    const shares = get('pump-shares');
    shares.replaceChildren();
    for (const [key, name] of [['external', t('外效率', 'Efficiency')], ['residual_pump', t('泵透射', 'Pump')], ['internal', t('腔内份额', 'In cavity')]]) {
      row(shares, name, percent(p[key]), p[key]/1.1);
    }
    let text = t('储能项 ', 'Storage ') + percent(p.storage) + t('，收支残差 ', ', balance residual ') +
      p.port_residual.toExponential(2) + '.';
    if (p.extended) {
      text += t(' 腔内储能正在释放。T = 120 时外效率 ', ' Stored energy is being released. At T = 120 efficiency is ') +
        percent(p.extended.external) + '.';
    }
    get('pump-budget').textContent = text;
  }

  function selectCell(index, focus) {
    const b = map.querySelector('[data-index="' + index + '"]');
    if (!b) return;
    const old = map.querySelector('[aria-pressed="true"]');
    if (old) {
      old.setAttribute('aria-pressed', 'false');
      old.tabIndex = -1;
    }
    selected = index;
    b.setAttribute('aria-pressed', 'true');
    b.tabIndex = 0;
    if (focus) b.focus();
    describe(data.efficiency[path.value][selected]);
  }

  function matrix(points) {
    map.replaceChildren();
    function label(value) {
      const span = document.createElement('span');
      span.textContent = value;
      map.append(span);
    }
    for (let y = 8; y >= 0; y--) {
      label(y % 2 ? '' : fixed(points[9*y].x));
      for (let x = 0; x < 9; x++) {
        const i = 9*y + x, p = points[i];
        const cell = document.createElement('button');
        cell.type = 'button';
        cell.tabIndex = -1;
        cell.dataset.index = i;
        cell.title = pointName(p) + ' · ' + percent(p.external);
        cell.setAttribute('aria-label', cell.title);
        cell.setAttribute('aria-pressed', 'false');
        cell.style.setProperty('--shade', Math.min(1, p.external));
        if (p.state === 'unsettled') {
          cell.textContent = '●';
          cell.classList.toggle('dy-dark', p.external > .55);
          cell.setAttribute('aria-label', cell.title + t(' · 未稳定', ' · Unsettled'));
        }
        cell.addEventListener('click', () => selectCell(i, false));
        cell.addEventListener('keydown', event => {
          const offsets = { ArrowLeft: x ? -1 : 0, ArrowRight: x < 8 ? 1 : 0, ArrowUp: 9, ArrowDown: -9 };
          if (!Object.hasOwn(offsets, event.key)) return;
          event.preventDefault();
          selectCell(i + offsets[event.key], true);
        });
        map.append(cell);
      }
    }
    label('X / Δc');
    for (let x = 0; x < 9; x++) label(x % 2 ? '' : fixed(points[x].delta, 2));
    selectCell(selected, false);
  }

  function efficiency() {
    const cut = path.value === 'shift';
    get('pump-cut').hidden = !cut;
    get('pump-grid').hidden = cut;
    const points = data.efficiency[path.value];
    if (!cut) return matrix(points);
    const p = points[off.checked ? 21 : shift.valueAsNumber];
    shift.disabled = off.checked;
    get('pump-value').value = 's = ' + fixed(p.s, 2);
    draw('pump-curve', points.slice(0, 21).map(q => 100*q.external), 's',
      t('外效率 (%)', 'Efficiency (%)'), [-5.5, -4.5], [0, 100],
      { cursor: off.checked ? undefined : [p.s, 100*p.external] });
    describe(p);
  }
  path.addEventListener('change', () => { selected = 40; efficiency(); });
  off.addEventListener('change', efficiency);
  shift.addEventListener('input', efficiency);

  function radiation() {
    const d = data.radiation[get('dw-path').value], theory = d.prediction;
    spectrum('dw-lines', d.db, false);
    for (const [name, lo] of [['left', -415], ['right', 395]]) {
      const peak = d[name];
      draw('dw-' + name, d.db.slice(lo+512, lo+533), 'μ', 'dB', [lo, lo+20], [-120, -65],
        { half: true, bars: true, cursor: peak == null ? undefined : [peak, d.db[peak+512]] });
    }
    const line = d.left ?? d.right;
    get('dw-read').textContent = line == null
      ? t('无可分辨的远端峰。显示下限为 −120 dB。', 'No resolved far peak. Display floor −120 dB.')
      : t('零色散 ', 'Zero GVD ') + fixed(d.gvd, 2) + ' · Dint = 0 → ' + Math.round(theory.root) +
        t(' · 预测 ', ' · Predicted ') + fixed(theory.center, 2) + t(' · 实测 ', ' · Computed ') +
        line + ' (' + fixed(d.db[line+512], 2) + ' dB)';
    draw('dw-motion', d.position, 'T', 'Δθ (rad)', [d.time[0], d.time.at(-1)], [-.3, .3], { overlay: d.direct });
    get('dw-drift').textContent = t('角速度，实线环形矩 ', 'Angular speeds, solid circular moment ') +
      fixed(d.speed, 6) + t('，虚线峰位 ', ', dashed peak ') + fixed(d.peakSpeed, 6) +
      t('，解析近似 ', ', asymptotic ') + fixed(theory.speed, 6) +
      t('。全谱平均模号 ', '. Full-spectrum mean mode ') + d.firstMoment.toExponential(2) + '.';
  }
  get('dw-path').addEventListener('change', radiation);

  function refresh() {
    breathing();
    selection();
    probes();
    efficiency();
    radiation();
  }
  window.matchMedia('(max-width: 650px)').addEventListener('change', refresh);
  refresh();
})();
