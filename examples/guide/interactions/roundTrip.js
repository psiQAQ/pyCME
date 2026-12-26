(() => {
  'use strict';
  const en = document.documentElement.lang === 'en';
  const get = id => document.getElementById('rt-' + id);
  const trip = get('trip'), position = get('position'), fast = get('fast'), phase = get('phase');
  const last = Number(trip.max);
  const play = get('play'), step = get('step');
  const pointX = ps => 34 + ps * 26.4;
  const baseline = m => 42 + m * 23.5;
  const pointY = (m, field) => baseline(m) - field * 4.2;
  const ps = value => Number(value.toFixed(1)) + ' ps';
  const reduced = matchMedia('(prefers-reduced-motion: reduce)');
  let frame = 0;

  // The two radii at the top of the ring are the two sides of the coupler.
  function drawSnapshot(labPs, sign) {
    const edge = [];
    for (let i = 0; i <= 180; i++) {
      const z = i / 180;
      const angle = 2 * Math.PI * z;
      const radius = 100 + 3.7 * ringFieldAt(labPs, z, sign);
      edge.push((140 + radius * Math.sin(angle)).toFixed(2) + ' ' +
        (149 - radius * Math.cos(angle)).toFixed(2));
    }
    get('pulse').setAttribute('d', 'M140 49L' + edge.join('L') +
      'L140 49A100 100 0 1 0 140 249A100 100 0 1 0 140 49Z');
  }

  // The waveforms depend on the drive phase only. Never rescale individual rows.
  function drawRows() {
    const rows = [];
    for (let m = 0; m <= last; m++) {
      const y = baseline(m);
      let path = 'M34 ' + y;
      for (let i = 1; i <= 80; i++) {
        const field = pulseSample(m, 0, i / 20, Number(phase.value)).entrance;
        path += ' L' + pointX(i / 20).toFixed(2) + ' ' + pointY(m, field).toFixed(2);
      }
      rows.push('<text x="15" y="' + (y - 3) + '" text-anchor="middle">' + m + '</text>',
        '<path d="M34 ' + y + 'H298" stroke="#abc1c3"/>',
        '<path d="' + path + '" stroke="#006965" stroke-width="1.8" fill="#78b9ac" fill-opacity=".45"/>');
    }
    for (let x = 0; x <= 10; x += 2) {
      rows.push('<text x="' + pointX(x) + '" y="245" text-anchor="middle">' + x + '</text>');
    }
    get('traces').innerHTML = rows.join('');
  }

  function render() {
    const m = trip.valueAsNumber;
    const z = position.valueAsNumber / 100;
    const tau = fast.valueAsNumber;
    const sign = Number(phase.value);
    const sample = pulseSample(m, z, tau, sign);
    const returned = pulseSample(m, 1, tau, sign).field;
    const next = pulseSample(m + 1, 0, tau, sign).entrance;
    const angle = 2 * Math.PI * z;
    drawSnapshot(sample.labPs, sign);
    get('marker').setAttribute('cx', 140 + 93 * Math.sin(angle));
    get('marker').setAttribute('cy', 149 - 93 * Math.cos(angle));
    get('arc').setAttribute('stroke-dasharray', position.value + ' 100');
    get('coupler').setAttribute('fill-opacity', z === 0 || z === 1 ? '.6' : '.13');
    get('active').setAttribute('y', baseline(m) - 20.5);
    get('probe').setAttribute('d', 'M' + pointX(tau) + ' 22V232');
    get('point').setAttribute('cx', pointX(tau));
    get('point').setAttribute('cy', pointY(m, sample.entrance));
    get('stage').textContent = z === 0 ? (en ? 'After coupling' : '刚离开耦合器')
      : z === 1 ? (en ? 'Before coupling' : '即将回注') : (en ? 'In transit' : '沿环传播');
    get('row').textContent = 'm = ' + m;
    get('field').textContent = sample.field.toFixed(4);
    get('lab').textContent = ps(sample.labPs);
    get('slow').textContent = ps(sample.slowPs);
    get('delay').textContent = ps(z * 10);
    get('trip-value').textContent = m;
    get('position-value').textContent = position.value + '%';
    get('fast-value').textContent = ps(tau);
    get('boundary').textContent = 'U' + '₀₁₂₃₄₅₆₇₈₉'[m + 1] + ' = ' + sample.drive.toFixed(4) +
      (sign === 1 ? ' + ' : ' − ') + '0.9 × ' + returned.toFixed(4) + ' ≈ ' + next.toFixed(4);
    step.textContent = z < 1 ? (en ? 'To coupler' : '到耦合器前') : (en ? 'Cross coupler' : '经过耦合器');
    step.disabled = z === 1 && m === last;
    play.textContent = frame ? (en ? 'Pause' : '暂停') :
      step.disabled ? (en ? 'Replay' : '重播') : (en ? 'Play' : '播放');
  }

  function pause() {
    if (frame) cancelAnimationFrame(frame);
    frame = 0;
    render();
  }

  function advance() {
    if (position.valueAsNumber === 100) {
      trip.valueAsNumber++;
      position.value = 0;
    } else {
      position.value = 100;
    }
  }

  play.onclick = () => {
    if (frame) return pause();
    if (step.disabled) trip.value = position.value = 0;
    let due = performance.now();
    function tick(now) {
      frame = requestAnimationFrame(tick);
      if (now < due) return;
      if (document.hidden || !play.getClientRects().length || step.disabled) return pause();
      if (reduced.matches || position.valueAsNumber === 100) advance();
      else position.valueAsNumber++;
      render();
      // Hold the two sides of an instantaneous coupling event for inspection.
      due = now + (reduced.matches ? 1300 : position.valueAsNumber % 100 === 0 ? 720 : 32);
    }
    frame = requestAnimationFrame(tick);
    render();
  };
  step.onclick = () => { advance(); pause(); };
  get('restart').onclick = () => { trip.value = position.value = 0; pause(); };
  for (const control of [trip, position, fast, phase]) {
    control.oninput = () => {
      if (control === phase) drawRows();
      pause();
    };
  }
  for (const event of ['pagehide', 'hashchange', 'beforeprint']) window.addEventListener(event, pause);
  document.addEventListener('visibilitychange', () => { if (document.hidden) pause(); });
  new IntersectionObserver(([entry]) => {
    if (frame && !entry.isIntersecting) pause();
  }).observe(document.getElementById('fig-roundTrip'));
  drawRows();
  render();
})();
