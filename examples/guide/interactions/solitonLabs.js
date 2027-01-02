// Display the measured sweep. The classifier never runs on the quantized images.
(() => {
  const get = id => document.getElementById(id);
  const tr = document.documentElement.lang === 'en' ? (_, en) => en : zh => zh;
  const data = JSON.parse(get('data-soliton').textContent);
  const stageNames = [...get('path-jump').querySelectorAll('button')];
  const slider = get('path-frame');
  const canvas = get('path-map');
  const context = canvas.getContext('2d');
  const palette = [[13,31,66],[21,69,116],[3,124,146],[34,177,162],[242,206,99],[255,244,196]];
  const stops = [0, .08, .28, .55, .8, 1];
  function colors(exponent) {
    return Array.from({length: 256}, (_, i) => {
      const value = (i/255)**exponent;
      const b = stops.findIndex((s, k) => k && value <= s);
      const f = (value-stops[b-1])/(stops[b]-stops[b-1]);
      return palette[b-1].map((x, j) => x + f*(palette[b][j]-x));
    });
  }
  // The stored waveform is an amplitude. Apply the desktop scale to intensity.
  const waveColors = colors(2), spectrumColors = colors(1);
  let run, intensity, spectrum;

  function map() {
    const wave = get('path-kind').value === 'intensity';
    const image = wave ? intensity : spectrum;
    const table = wave ? waveColors : spectrumColors;
    const n = wave ? data.angles : data.modes;
    canvas.height = n;
    const pixels = context.createImageData(canvas.width, n);
    for (let i=0; i<canvas.width; ++i) {
      for (let j=0; j<n; ++j) {
        const offset = 4*((n-1-j)*canvas.width+i);
        const color = table[image.charCodeAt(i*n+j)];
        pixels.data[offset] = color[0];
        pixels.data[offset+1] = color[1];
        pixels.data[offset+2] = color[2];
        pixels.data[offset+3] = 255;
      }
    }
    context.putImageData(pixels, 0, 0);
    get('path-axis').textContent = wave ? 'θ / 2π   −0.5 ↑ 0.5' : 'μ   −48 ↑ 48';
    get('path-levels').textContent = wave ? '|u|²  0 – '+run.top : '−80 – 0 dB';
  }

  function frame() {
    const i = Number(slider.value)-1;
    const t = i*data.dt;
    get('path-cursor').style.left = (100*i/(run.total.length-1)) + '%';
    get('path-values').textContent = '#' + (i+1) + '   T = ' + t.toFixed(2) + '   α = ' + run.alpha[i];
    stageNames.forEach((button, k) => {
      const stage = run.stages[k];
      button.setAttribute('aria-pressed', String(i >= stage.first && i <= stage.last));
    });
    const wave = Array.from({length:data.angles}, (_, j) =>
      run.top*(intensity.charCodeAt(i*data.angles+j)/255)**2);
    wave.push(wave[0]);
    const lines = Array.from({length:data.modes}, (_, j) =>
      80*(spectrum.charCodeAt(i*data.modes+j)/255-1));
    guideChart('path-lines', lines, 'μ', 'dB', [-48,48], [-80,0], {bars:true, half:true});
    guideChart('path-pulse', wave, 'θ / 2π', '|u|²', [-.5,.5], [0,run.top], {half:true});
    guideChart('path-power', run.total, 'T', 'Σ |uμ|²', [0,238], [0,6],
      {overlay:run.side, cursor:[t,run.total[i]]});
    get('path-meter').textContent = tr('含泵 ', 'Total ') + run.total[i] + tr('   ·   去泵 ', '   ·   Sidebands ') +
      run.side[i] + tr('   ·   非泵占比 ', '   ·   Sideband fraction ') + (run.side[i]/run.total[i]).toPrecision(4);
  }

  function switchRun() {
    run = data[get('path-device').value];
    intensity = atob(run.intensity);
    spectrum = atob(run.spectrum);
    map();
    frame();
  }

  stageNames.forEach((button, k) => button.onclick = () => {
    slider.value = run.stages[k].frame+1;
    frame();
  });
  canvas.onclick = e => {
    const rect = canvas.getBoundingClientRect();
    slider.value = 1 + Math.round((e.clientX-rect.left)*(run.total.length-1)/rect.width);
    slider.focus({preventScroll:true});
    frame();
  };
  slider.oninput = frame;
  get('path-device').onchange = switchRun;
  get('path-kind').onchange = map;

  // Reuse the full-precision CSV in §18.8. The images in §18.6 are quantized.
  const traceFile = document.querySelector('a[download="trajectory.csv"]');
  const trace = atob(traceFile.href.split(',')[1]).trim().split(/\r?\n/).slice(1)
    .map(row => row.split(',').map(cell => cell === '' ? null : Number(cell)));
  const index = get('trace-index');
  const crossing = trace.findIndex(row => row[1] > 1e-6);
  const maximum = trace.reduce((best, row, i) => row[1] > trace[best][1] ? i : best, 0);
  const number = value => value === 0 ? '0' : value.toExponential(4);
  function inspect() {
    const i = Number(index.value)-1;
    const [t, raw, modal, energy, aligned] = trace[i];
    const start = Math.max(0, Math.min(i-40, trace.length-81));
    const local = trace.slice(start, start+81);
    const logs = col => local.map(row => Math.log10(Math.max(row[col], 1e-16)));
    const field = logs(1), cavity = logs(3);
    const lower = Math.floor(Math.min(...field, ...cavity));
    const upper = Math.max(lower+1, Math.ceil(Math.max(...field, ...cavity)));
    guideChart('trace-local', field, 'T', tr('log₁₀ 相对差','log₁₀ relative difference'),
      [local[0][0], local.at(-1)[0]], [lower,upper],
      {overlay:cavity, cursor:[t,field[i-start]], ticks:[local[0][0],local[40][0],local[80][0]]});
    get('trace-values').textContent = '#' + (i+1) + '   T = ' + t.toFixed(2);
    get('trace-meter').textContent = tr('复场 ', 'Field ') + number(raw) +
      tr('   ·   腔能量 ', '   ·   Energy ') + number(energy) +
      tr('   ·   逐模光子数 ', '   ·   Modal populations ') + number(modal) +
      (aligned === null ? '' : tr('   ·   固定平移后 ', '   ·   Fixed shift ') + number(aligned));
  }
  function jump(i) {
    index.value = i+1;
    inspect();
    index.focus({preventScroll:true});
  }
  get('trace-first').onclick = () => jump(crossing);
  get('trace-peak').onclick = () => jump(maximum);
  get('trace-pulse').onclick = () => jump(data.cpu.target);
  index.oninput = inspect;
  get('trace-compare').onclick = () => {
    slider.value = index.value;
    frame();
  };
  index.value = crossing+1;
  inspect();

  function recovery() {
    const profiles = data[get('recover-device').value].profiles;
    const e = Number(get('recover-level').value);
    const row = profiles.find(r => r.kind === get('recover-kind').value && r.e === e);
    const logarithm = v => v > 0 ? Math.log10(v) : null;
    guideChart('recover-plot', row.aligned.map(logarithm), 'T', tr('log₁₀ 相对误差','log₁₀ relative error'),
      [0,30], [-18,0], {overlay:row.raw.map(logarithm), cut:20, level:Math.log10(Math.abs(e)*.1)});
    get('recover-values').textContent = tr('末窗最大误差除以 ε，原始 ', 'Maximum tail error divided by ε. Raw ') +
      (row.rawMax/Math.abs(e)).toPrecision(4) + tr('，对齐后 ', ', aligned ') +
      (row.alignedMax/Math.abs(e)).toPrecision(4) + tr('。末帧位移 ', '. Final shift ') +
      row.shift.toPrecision(4) + ' rad · ' + (row.outcome === 'detected' ? tr('已恢复','Recovered') : tr('未通过','Not recovered'));
  }

  const names = {amplitude:tr('振幅','Amplitude'), phase:tr('相位','Phase'), broadband:tr('宽带噪声','Broadband')};
  const status = {detected:tr('检出','yes'), absent:tr('未通过','no'), unresolved:tr('未定','unresolved')};
  const reasons = {
    mi:tr('不规则起伏未达判据','irregularity criteria unmet'),
    unresolved_peak:tr('交流主峰分辨不足','AC peak unresolved'),
    irregular:tr('峰间隔不规则','irregular peak intervals'),
    low_signal:tr('调制幅度不足','weak modulation'),
    transient:tr('振荡衰减','decaying oscillations'),
    few_cycles:tr('完整周期不足','too few complete cycles'),
    pulse_count:tr('半高峰区数或宽度未达要求','pulse count or width inconsistent with one pulse')
  };
  let active = 0;
  function capture() {
    const seed = get('capture-group').value === 'seed';
    const key = get('capture-test').value;
    const rows = data.cpu.trials.map((a, i) => [a, data.cuda.trials[i]])
      .filter(([a]) => a.kind !== 'control' && (a.kind === 'seed') === seed);
    active = Math.min(active, rows.length-1);
    const counts = [0,0,0,0,0];
    const cells = get('capture-cells');
    cells.replaceChildren();
    const describe = row => {
      const states = row.stages.map((value,k) => stageNames[k].textContent + ' ' + status[value]);
      if (row.reason) {
        for (const entry of row.reason.split(', ')) {
          const [name, key] = entry.split('/');
          const index = data.cpu.stages.findIndex(s => s.name === name);
          if (index >= 0 && reasons[key]) states[index] += ' (' + reasons[key] + ')';
        }
      }
      return states.join(' · ');
    };
    const select = index => {
      active = index;
      const [cpu, cuda] = rows[index];
      const label = cells.children[index].title;
      get('capture-trial').textContent = seed ? tr('种子 ', 'Seed ')+cpu.seed :
        '#' + (index+1) + '  ' + names[cpu.kind] + '  ' + (cpu.e>0?'+':'') + cpu.e;
      get('capture-trial').textContent += '   ·   ' + label;
      get('capture-cpu').textContent = 'CPU   ·   ' + describe(cpu);
      get('capture-cuda').textContent = 'CUDA   ·   ' + describe(cuda);
      [...cells.children].forEach((button,k) => button.setAttribute('aria-pressed', String(k === index)));
    };
    rows.forEach(([a,b],i) => {
      const state = [a[key], b[key]].includes('unresolved') ? 4 :
        (a[key] === 'detected' ? 0 : 2) + (b[key] === 'detected' ? 0 : 1);
      counts[state]++;
      const button = document.createElement('button');
      button.type = 'button';
      button.dataset.state = state;
      button.textContent = seed ? a.seed : i+1;
      const label = document.querySelectorAll('.capture-key span')[state].textContent;
      button.setAttribute('aria-label', button.textContent+' · '+label);
      button.title = label;
      button.onclick = () => select(i);
      cells.append(button);
    });
    const hits = j => rows.filter(pair => pair[j][key] === 'detected').length + '/' + rows.length;
    get('capture-stats').textContent = 'CPU '+hits(0)+'   ·   CUDA '+hits(1)+
      tr('   ·   同过 ', '   ·   Both ')+counts[0]+tr('，仅 CPU ', ', CPU only ')+counts[1]+
      tr('，仅 CUDA ', ', CUDA only ')+counts[2]+tr('，均未通过 ', ', neither ')+counts[3]+
      tr('，未定 ', ', unresolved ')+counts[4];
    select(active);
  }
  for (const id of ['recover-level','recover-kind','recover-device']) get(id).onchange = recovery;
  get('capture-group').onchange = () => { active=0; capture(); };
  get('capture-test').onchange = capture;
  switchRun();
  recovery();
  capture();
})();
