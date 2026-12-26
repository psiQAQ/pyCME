(() => {
  'use strict';
  const en = document.documentElement.lang === 'en';
  const get = id => document.getElementById('mf-' + id);
  const inputs = Array.from(get('inputs').querySelectorAll('input'));
  const scale = get('limit');
  const rows = Array.from(get('scales').children);
  for (const row of rows) {
    const bar = document.createElement('span');
    bar.className = 'mf-bar';
    bar.setAttribute('aria-hidden', 'true');
    row.append(bar, document.createElement('strong'));
  }
  const actions = {
    intrinsic: en ? 'Check distributed loss per pass.' : '核对沿波导传播一圈的功率损耗。',
    coupling: en ? 'Check the weak-coupling expansion.' : '检查弱耦合展开是否适用。',
    detuning: en ? 'Check proximity to the chosen resonance.' : '核对泵浦与所选共振的距离。',
    dispersion: en ? 'Inspect occupied lines and higher dispersion orders.' : '检查带边梳齿的功率和高阶色散。',
    nonlinear: en ? 'Check the highest peak reached during the scan.' : '检查扫频途中出现过的最高峰值。',
    drive: en ? 'Compare the injected field with a representative cavity field.' : '核对每次注入量与典型腔内场的比值。',
  };
  function number(value) {
    if (value === 0) return '0';
    if (Math.abs(value) < 1e-4 || Math.abs(value) >= 1e5) return value.toExponential(4);
    return String(Number(value.toPrecision(5)));
  }

  function check() {
    const parameters = {};
    const messages = [];
    for (const input of inputs) {
      const value = input.valueAsNumber;
      parameters[input.name] = value;
      let reason = '';
      if (!Number.isFinite(value)) reason = en ? 'enter a number' : '请填入数值';
      else if (input.min === '0' && value < 0) reason = en ? 'must be ≥ 0' : '须为非负数';
      else if (input.hasAttribute('data-positive') && value <= 0) reason = en ? 'must be > 0' : '须大于零';
      input.setAttribute('aria-invalid', String(Boolean(reason)));
      if (reason) messages.push(input.parentElement.textContent.trim() + ' ' + reason);
    }
    const values = meanFieldScales(parameters);
    get('results').hidden = !values;
    if (!values) {
      get('warning').textContent = messages.join(' · ') ||
        (en ? 'Check the magnitude and units of the inputs.' : '数值超出计算范围，请核对量级与单位。');
      return;
    }
    get('warning').textContent = values.checkResonance ?
      (en ? 'At or beyond half an FSR. Check the resonance index before interpreting the phase estimate.'
        : '频偏已达到或超过半个 FSR，解释失谐相位前请核对所选纵模。') : '';
    get('period').textContent = number(values.periodPs);
    get('loss').textContent = number(values.loss);
    get('log').textContent = number(values.logLoss);
    get('delta').textContent = number(values.detuning);
    get('trips').textContent = values.logLoss === 0 ? '∞' : number(1 / values.logLoss);

    const limit = Number(scale.value);
    let largest = rows[0];
    let count = 0;
    for (const row of rows) {
      const magnitude = Math.abs(values[row.dataset.key]);
      const ratio = magnitude / limit;
      row.querySelector('strong').textContent = number(magnitude);
      row.querySelector('.mf-bar').style.setProperty('--length', Math.min(100, 50 * ratio) + '%');
      row.classList.toggle('mf-over', ratio >= 1);
      if (ratio >= 1) ++count;
      if (magnitude > Math.abs(values[largest.dataset.key])) largest = row;
    }
    const key = largest.dataset.key;
    const label = largest.firstElementChild.textContent;
    get('comparison').textContent = (en ? count + ' of 6 terms reach ' + scale.value + '. Largest term — '
      : '达到或超过 ' + scale.value + ' 的有 ' + count + ' 项。最大项为') + label +
      (en ? '. ' : '。') + actions[key];
    get('linear').textContent = values.linearError === null ?
      (en ? 'Undefined without coupling' : '外耦合为零，相对误差无定义') : number(100 * values.linearError) + '%';
  }

  get('inputs').oninput = check;
  scale.onchange = check;
  get('reset').onclick = () => {
    for (const input of inputs) input.value = input.defaultValue;
    scale.value = '0.10';
    check();
  };
  get('wide').onclick = () => {
    get('inputs').querySelector('[name=maxOffsetTHz]').value = 20;
    check();
  };
  get('strong').onclick = () => {
    get('inputs').querySelector('[name=peakW]').value = 900;
    check();
  };
  check();
})();
