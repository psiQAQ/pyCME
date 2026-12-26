(() => {
  'use strict';
  const en = document.documentElement?.lang === 'en';
  const el = id => document.getElementById(id);
  const runs = { ...JSON.parse(el('data-staircase').textContent),
                 ...JSON.parse(el('data-staircase-rk4').textContent) };
  const run = el('ramp'), slider = el('step-slider');
  let sample;
  const axis = el("step-axis");
  const ink = '#163b49', teal = '#006d69', rust = '#b3451b';

  function label(x, y, value, anchor = 'middle') {
    return '<text font-size="14" fill="' + ink + '" text-anchor="' + anchor +
      '" x="' + x + '" y="' + y + '">' + value + '</text>';
  }
  function path(coords, color, dashed = false) {
    return '<polyline fill="none" stroke="' + color + '" stroke-width="1.6" ' +
      (dashed ? 'stroke-dasharray="4 4"' : '') + ' points="' +
      coords.map(pair => pair.map(v => v.toFixed(2)).join(',')).join(' ') + '"/>';
  }

  // Modal coefficients are ordered from -50 to +50. Return the intensity
  // with no intensity or phase adjustment, including the closing endpoint.
  function waveform(modes) {
    return Array.from({length: 1025}, (_, j) => {
      const angle = 2 * Math.PI * j / 1024;
      let real = 0, imag = 0;
      modes.forEach(([a, b], k) => {
        const phase = (k - 50) * angle;
        real += a * Math.cos(phase) - b * Math.sin(phase);
        imag += a * Math.sin(phase) + b * Math.cos(phase);
      });
      return real * real + imag * imag;
    });
  }

  function render() {
    const {trace, energy_pj, frames} = runs[run.value];
    const series = runs[run.value][axis.value];
    const frame = frames[Number(slider.value)];
    sample = frame.sample;
    const power = waveform(frame.modes);
    const spectrum = frame.modes.map(([a, b]) => a*a + b*b);
    const peak = Math.max(...power), strongest = Math.max(...spectrum);
    const top = Math.ceil(Math.max(...series));
    const x = i => 44 + i * .60;
    const y = value => 155 - 124 * value / top;
    const cursor = frame.sample - 1;
    let svg = label(44, 19, axis.selectedOptions[0].textContent, 'start') +
      label(32, 37, top, 'end') + label(32, 157, '0', 'end') +
      path([[44, 31], [44, 155], [644, 155]], ink);
    for (let j = 0; j <= 1000; j += 200) svg += label(x(j), 175, j/4);
    svg += label(345, 195, en ? 'Slow time T' : '慢时间 T') +
      path(series.map((p, j) => [x(j), y(p)]), teal) +
      path([[x(960), 31], [x(960), 155]], rust, true) +
      path([[x(cursor), 31], [x(cursor), 155]], ink) +
      '<circle r="4" fill="' + rust + '" cx="' + x(cursor) + '" cy="' + y(series[cursor]) + '"/>';
    svg += label(46, 222, (en ? 'Ring intensity, peak ' : '环上强度，峰值 ') + peak.toFixed(2), 'start') +
      label(376, 222, en ? 'Photon-number spectrum / dB' : '光子数谱 / dB', 'start') +
      path([[44, 234], [44, 350], [310, 350]], ink) +
      path([[376, 234], [376, 350], [644, 350]], ink) +
      path(power.map((p, i) => [44 + 266 * i / 1024, 350 - 116 * p / peak]), teal);
    spectrum.forEach((p, i) => {
      const db = Math.max(-60, 10 * Math.log10(p / strongest));
      const pos = 376 + 2.68 * i;
      svg += path([[pos, 350], [pos, 234 - db * 116 / 60]], rust);
    });
    svg += label(44, 369, '0') + label(310, 369, '1') + label(177, 389, en ? 'Ring position θ / 2π' : '环上位置 θ / 2π') +
      label(368, 239, '0', 'end') + label(368, 354, '−60', 'end') +
      label(376, 369, '−50') + label(510, 369, '0') + label(644, 369, '+50') +
      label(510, 389, en ? 'Mode μ' : '模号 μ');
    el('step-plot').innerHTML = svg;
    el('step-frame').textContent = (en ? 'Sample ' : '样本 ') + frame.sample + (en ? ', T = ' : '，T = ') + cursor/4;
    const average = trace[cursor].toFixed(3), energy = energy_pj[cursor].toFixed(3);
    el('step-readout').textContent = 'ζ₀ = ' + frame.detuning + (en
      ? ', mean intensity ' + average + ', cavity energy ' + energy + ' pJ, regions above half maximum ' + frame.count + '.'
      : '，平均强度 ' + average + '，腔内能量 ' + energy + ' pJ，共 ' + frame.count + ' 个半高峰区。');
    for (const [i, row] of Array.from(el('stairs').rows).entries()) {
      row.classList.toggle('chosen', i === Number(slider.value));
      row.querySelector('button').setAttribute('aria-pressed', String(i === Number(slider.value)));
    }
  }

  function load() {
    const {trace, energy_pj, frames} = runs[run.value];
    slider.max = frames.length - 1;
    // DOP853 has fewer snapshots. Keep the same frame or the preceding stored frame.
    if (sample !== undefined) slider.value = frames.findLastIndex(f => f.sample <= sample);
    el('stairs').innerHTML = frames.map(({sample, detuning, count}, i) =>
      '<tr><td><button type="button" data-index="' + i + '">' + sample +
      '</button><span class="print-only">' + sample + '</span></td><td>' + detuning +
      '</td><td>' + trace[sample-1].toFixed(3) + '</td><td>' + energy_pj[sample-1].toFixed(3) +
      '</td><td>' + count + '</td></tr>').join('');
    render();
  }
  el('stairs').onclick = event => {
    const b = event.target.closest('button');
    if (!b) return;
    slider.value = b.dataset.index;
    render();
  };
  run.onchange = load;
  axis.onchange = render;
  slider.oninput = render;
  load();

  // Resolve the two losses on a common axis. E [pJ] × FSR [Hz] gives circulating power.
  const cursor = el('drop-sample');
  const start = Number(cursor.min), stop = Number(cursor.max);
  const zoom = ['cpu', 'cuda'].map(key => ({
    power: runs[key].energy_pj.slice(start - 1, stop).map(e => e * 1e-12 * 35.2e9),
    count: runs[key].regions_913_961
  }));
  function detail() {
    const j = Number(cursor.value) - start;
    const x = i => 50 + 586 * i / (stop - start);
    const top = 20 * Math.ceil(Math.max(...zoom.flatMap(z => z.power)) / 20);
    const y = p => 145 - 112 * p / top;
    const level = n => 256 - 19 * n;
    let plot = label(50, 18, en ? 'Mean circulating power / W' : '循环平均功率 / W', 'start') +
      label(50, 180, en ? 'Regions above half maximum' : '半高峰区数', 'start') +
      path([[50, 33], [50, 145], [636, 145]], ink) + path([[50, 190], [50, 256], [636, 256]], ink);
    for (let i = 0; i <= 3; i++) plot += label(37, level(i)+4, i, 'end');
    for (let i = 0; i <= top; i += 20) plot += label(37, y(i)+4, i, 'end');
    for (let i = 0; i <= stop - start; i += 6) plot += label(x(i), 276, start+i);
    plot += label(343, 300, en ? 'Frame' : '帧号');
    for (const [k, {power, count}] of zoom.entries()) {
      const color = k ? rust : teal;
      const left = 454 + k*100;
      plot += path([[left, 14], [left+36, 14]], color, k === 1) +
        label(left+44, 18, k ? 'GPU' : 'CPU', 'start');
      const steps = [[x(0), level(count[0])]];
      for (let i = 1; i < count.length; i++) {
        steps.push([x(i), level(count[i-1])], [x(i), level(count[i])]);
      }
      plot += path(power.map((v, i) => [x(i), y(v)]), color, k === 1) + path(steps, color, k === 1);
    }
    plot += path([[x(j), 30], [x(j), 145]], ink) + path([[x(j), 190], [x(j), 256]], ink);
    el('drop-plot').innerHTML = plot;
    el('drop-index').textContent = cursor.value + ' · T = ' + (Number(cursor.value)-1)/4;
    el('drop-readout').innerHTML = zoom.map(({power, count}, k) =>
      '<span>' + (k ? 'GPU' : 'CPU') + ' ' + power[j].toFixed(2) + ' W · ' + count[j] +
      (en ? (count[j] === 1 ? ' region' : ' regions') : ' 个峰区') + '</span>').join('');
  }
  cursor.oninput = detail;
  detail();
})();
