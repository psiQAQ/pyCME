(() => {
  'use strict';
  const en = document.documentElement?.lang === 'en';
  const byId = id => document.getElementById(id);
  const data = JSON.parse(byId('data-sidebands').textContent);
  const time = byId('pair-time'), line = byId('pair-line');
  const readout = byId('sideband-values');
  const x = mu => 360 + 6.25 * mu;
  const label = (left, y, value, anchor = 'middle') =>
    '<text font-size="14" fill="#153b49" x="' + left + '" y="' + y +
      '" text-anchor="' + anchor + '">' + value + '</text>';

  function redraw() {
    const mu = line.valueAsNumber;
    const valid = line.value !== '' && line.validity.valid;
    line.setAttribute('aria-invalid', String(!valid));
    const top = data.pair[Math.min(4, Number(time.value))];
    const bottom = data.noise[time.value];
    function spectrum(labelText, row, offset, color) {
      const y = db => offset + 41 - db * .8;
      let marks = label(57, offset + 17, labelText, 'start');
      for (const db of [0, -60, -120, -160]) {
        marks += label(49, y(db) + 5, db, 'end') +
          '<path d="M56 ' + y(db) + 'H664" stroke="' + (db === -60 ? '#ab491f' : '#becacb') +
          '" stroke-dasharray="' + (db === -60 ? '5 4' : '1 0') + '"/>';
      }
      if (valid) marks += '<path d="M' + x(mu) + ' ' + y(10) + 'V' + y(-160) +
        '" stroke="#ffd185" stroke-width="6"/>';
      row.forEach((p, k) => {
        if (p <= 1e-16) return;
        marks += '<path stroke-width="3" stroke="' + color + '" d="M' + x(k-48) +
          ' ' + y(-160) + 'V' + y(10 * Math.log10(p)) + '"/>';
      });
      return marks;
    }
    let marks = spectrum((en ? 'Controlled sidebands · T = ' : '受控边带　T = ') + Math.min(4, Number(time.value)), top, 0, '#146461') +
      spectrum((en ? 'Weak noise · T = ' : '小噪声　T = ') + time.value, bottom, 193, '#ae451c');
    for (let k = -48; k <= 48; k += 8) marks += label(x(k), 385, k);
    byId('sideband-spectra').innerHTML = marks + label(360, 409, en ? 'Mode μ' : '模号 μ');
    const series = data.max_nonpump_power.map(p => 10 * Math.log10(p));
    const t = Number(time.value);
    guideChart('onset-history', series, 'T', en ? 'Max. nonpump (dB)' : '最强非泵线 (dB)',
      [0, 100], [-140, 20], {level: -60, cursor: [t, series[2*t]]});
    const amplitude = row => Math.sqrt(row[mu + 48]).toExponential(7);
    const power = row => row[mu + 48].toExponential(9);
    if (!valid) {
      readout.textContent = en ? 'Enter an integer mode index from −48 to 48.' : '请输入 −48 到 48 之间的整数模号。';
      return;
    }
    readout.textContent = en
      ? 'Normalized field at μ = ' + mu + ' · Controlled |u| = ' + amplitude(top) + ', |u|² = ' + power(top) +
        '. Weak noise |u| = ' + amplitude(bottom) + ', |u|² = ' + power(bottom) + '.'
      : 'μ = ' + mu + ' 的归一化读数　受控 |u| = ' + amplitude(top) + '，|u|² = ' + power(top) +
        '。小噪声 |u| = ' + amplitude(bottom) + '，|u|² = ' + power(bottom) + '。';
  }
  time.onchange = line.oninput = redraw;
  redraw();
})();
