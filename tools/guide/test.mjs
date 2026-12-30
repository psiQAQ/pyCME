import test from 'node:test';
import { validate, validatePair } from './validate.mjs';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';
import { bibliography } from './references.mjs';
import { journalFigure, figureIndex } from './papers.mjs';

const root = fileURLToPath(new URL('../../', import.meta.url));
const builder = fileURLToPath(new URL('build.mjs', import.meta.url));
const run = (...args) => spawnSync(process.execPath, [builder, ...args], { cwd: root, encoding: 'utf8' });

test('journal figures require the corresponding attribution, licence page and source version', () => {
  const source = join(root, 'examples/guide');
  const book = JSON.parse(readFileSync(join(source, 'book.json'), 'utf8'));
  const papers = JSON.parse(readFileSync(join(source, book.papers), 'utf8'));
  const refs = bibliography(source, book.references);
  const key = 'guo-2017-fig4';
  const context = { source, book, papers, refs, english: true, figures: new Map([[key, '20.1']]) };
  const html = journalFigure(context, key, '20', '20.1');
  assert.ok(html.includes('https://journals.aps.org/prx/pdf/10.1103/PhysRevX.7.041055#page=6'));
  assert.ok(html.includes('Physical Review X, 7, 041055 (2017)'));
  assert.ok(html.includes('Hairun Guo') && html.includes('CC BY 4.0') && html.includes('PDF'));
  assert.match(figureIndex(context), /Guo.*2017/);
  const invalid = [
    { authors: '' }, { credit: ' ' }, { license: 'free to read' }, { page: 0 }, { figure: -1 },
    { ref: 'sol-yu' }, { licensePage: papers['yu-2017-fig1'].licensePage },
    { file: '../guo-2017-fig4.png' }, { sourceFormat: 'web' }, { ref: 'missing' },
  ];
  for (const change of invalid) {
    const bad = { ...context, papers: { [key]: { ...papers[key], ...change } } };
    assert.throws(() => journalFigure(bad, key, '20', '20.1'), /permission record/);
  }
});

function ringPhysics() {
  const source = readFileSync(join(root, 'examples/guide/interactions/ringPhysics.js'), 'utf8');
  return runInNewContext(source + '\n({ pulseSample, ringFieldAt, meanFieldScales })');
}

test('E03 counts both directions of movement even with equal frequencies', () => {
  const code = readFileSync(join(root, 'examples/guide/interactions/pairing.js'), 'utf8');
  const controls = {
    'data-seed-transitions': { textContent: '[[1,1,2],[1,3,1],[3,1,1],[3,3,4]]' },
    pairCount: { value: '1' }, pairSummary: {}, pairFlows: {},
  };
  const document = { getElementById: id => controls[id], documentElement: { lang: 'en' } };
  runInNewContext(code, {document});
  assert.match(controls.pairSummary.textContent, /2 of 3/);
  assert.match(controls.pairSummary.textContent, /1 left.*1 entered/);
  assert.match(controls.pairSummary.textContent, /6 of 8/);
  assert.equal((controls.pairFlows.innerHTML.match(/<tr/g) || []).length, 2);
  controls.pairCount.value = '3';
  controls.pairCount.onchange();
  assert.match(controls.pairSummary.textContent, /4 of 5/);
});

function close(actual, expected) {
  assert.ok(Math.abs(actual - expected) < 1e-12, actual + ' vs ' + expected);
}

test('three-mode exchange conserves photon number and the locked phase gives the modal gain', () => {
  const code = readFileSync(join(root, 'examples/guide/interactions/mixing.js'), 'utf8');
  const controls = { 'kerr-power': {value:159}, 'mix-angle': {value:90}, 'mirror-mode': {value:8} };
  const element = id => controls[id] ??= {};
  const document = { getElementById: element, documentElement: { lang: 'en' } };
  const graphs = {};
  const guideChart = (id, y, xLabel, yLabel, xRange, yRange, options) => {
    graphs[id] = { y, xRange, options };
  };
  runInNewContext(code, {document, guideChart});
  // Independent frequency form with the group index in the denominator.
  close(graphs['kerr-detuning'].options.cursor[0], -193e6 * 2.4e-19 * .159 / 1e-12 / 2);
  for (const angle of [-90, -30, 0, 30, 90, 180]) {
    controls['mix-angle'].value = angle;
    controls['mix-angle'].oninput();
    const [left, pump, right] = graphs['mix-flux'].y;
    close(left, Math.sin(Math.PI*angle/180));
    close(right, left);
    close(left + pump + right, 0);
  }
  for (let m=5; m<=12; m++) {
    const mode = controls['mirror-mode'];
    mode.value = m;
    mode.oninput();
    const h = 1 + .02*m*m - 2.4;
    const gain = -1+Math.sqrt(Math.max(0,1.44-h*h));
    const [index, value] = graphs['mirror-gain'].options.cursor;
    close(m, index);
    close(value, gain);
    const lock = graphs['mirror-phase'].options.cursor;
    if (Math.abs(h)>1.2) assert.ok(!lock);
    else {
      const angle = lock[0] * Math.PI/180;
      close(1.2*Math.cos(angle), h);
      close(-1+1.2*Math.sin(angle), gain);
      close(lock[1], 0);
    }
  }
});

test('the two Fourier axes agree with the analytic field and the desktop slow-time spectrum', () => {
  const controls = { 'dual-frame': {value:0}, 'dual-count': {}, 'dual-spacing': {} };
  const document = {getElementById: id => controls[id] ??= {}, documentElement: {lang:'zh-CN'}};
  const plots = {};
  const guideChart = (id, y, xLabel, yLabel, xRange) => { plots[id] = {y, xRange}; };
  const code = readFileSync(join(root, 'examples/guide/interactions/twoAxes.js'), 'utf8');
  controls['dual-count'].value = 64;
  controls['dual-spacing'].value = .125;
  runInNewContext(code, {document, guideChart});
  // pycme.oscillations.slow_spectrum on y = 1 + .4 cos(2π·.75 T).
  for (const [count, spacing, bin, amplitude] of [
    [64,.125,6,.40003562145293714], [48,.125,4,.3420203353436986], [32,1,8,.4],
  ]) {
    controls['dual-count'].value = count;
    controls['dual-spacing'].value = spacing;
    controls['dual-spacing'].oninput();
    const {y, xRange} = plots['dual-bins'];
    assert.equal(y.length,count/2+1);
    close(y[0],0);
    close(xRange[1],.5/spacing);
    assert.equal(y.indexOf(Math.max(...y)),bin);
    close(y[bin],amplitude);
    close(plots['dual-wave'].y[0],(1+Math.sqrt(1.4))**2);
    close(plots['dual-trace'].xRange[1],(count-1)*spacing);
  }
});

test('E05 rescales both axes of each stored pulse at the same detuning to drive ratio', () => {
  const data = readFileSync(join(root, 'examples/guide/data/scaling.json'), 'utf8');
  const controls = {'data-scaling': {textContent:data}, 'collapse-ratio': {value:'1'}};
  const document = {getElementById:id=>controls[id] ??= {}, documentElement:{lang:'en'}};
  const plots = {};
  const guideChart = (id, y, xLabel, yLabel, xRange, yRange, options) => {
    plots[id] = {y, xRange, ...options};
  };
  const code = readFileSync(join(root, 'examples/guide/interactions/collapse.js'), 'utf8');
  runInNewContext(code, {document, guideChart});
  for (const r of [.8,1,1.1]) {
    controls['collapse-ratio'].value = String(r);
    controls['collapse-ratio'].onchange();
    const raw = plots['collapse-raw'], scaled = plots['collapse-shape'];
    assert.deepEqual(Array.from(raw.xRange), [-1,1]);
    for (const [drive, key] of [[10,'y'],[30,'overlay']]) {
      const pulse = JSON.parse(data).rows.find(row=>row.x===drive && row.delta===drive*r);
      assert.deepEqual(Array.from(raw[key]), pulse.profile);
      const middle = (scaled[key].length-1)/2;
      close(scaled[key][middle], pulse.profile[200]/pulse.delta);
      close(scaled.baseline[middle], 2);
      const right = scaled.xRange[1]/Math.sqrt(pulse.delta);
      const grid = 200*(1+right), i = Math.floor(grid), frac = grid-i;
      close(scaled[key].at(-1), (pulse.profile[i]*(1-frac)+pulse.profile[i+1]*frac)/pulse.delta);
      close(scaled[key][0], scaled[key].at(-1));
    }
  }
});

test('a trip ends and the next one starts at the same event, with coherent field addition', () => {
  const { pulseSample } = ringPhysics();
  for (const sign of [1, -1]) {
    for (const fast of [0, 1, 2, 3, 4, 9.9]) {
      const drive = ({ 1: 0.5, 2: 1, 3: 0.5 })[fast] ?? 0;
      let entrance = drive;
      for (let m = 0; m <= 8; ++m) {
        const mid = pulseSample(m, 0.5, fast, sign);
        const end = pulseSample(m, 1, fast, sign);
        const next = pulseSample(m + 1, 0, fast, sign);
        close(mid.slowPs, 10 * m);
        close(mid.labPs, 10 * m + 5 + fast);
        close(end.labPs, next.labPs);
        close(mid.field, entrance * Math.sqrt(8 / 9));
        close(end.field, entrance * 8 / 9);
        entrance = drive + sign * 0.9 * end.field;
        close(next.field, entrance);
      }
    }
  }
});

test('a laboratory snapshot can contain parts of two different rows on either side of the coupler', () => {
  const { ringFieldAt } = ringPhysics();
  assert.equal(ringFieldAt(2, 0.9, 1), 0);
  for (const sign of [1, -1]) {
    const peak = 1 + sign * 0.8;
    close(ringFieldAt(12, 0, sign), peak);
    assert.equal(ringFieldAt(12, 1, sign), 8 / 9);
    close(ringFieldAt(12, 0.1, sign), peak * 0.5 * (8 / 9) ** 0.1);
    close(ringFieldAt(12, 0.9, sign), 0.5 * (8 / 9) ** 0.9);
    assert.equal(ringFieldAt(12, 0.5, sign), 0);
  }
});

test('the mean-field diagnostics recover the GHz example and the exact linear fixed point', () => {
  const { meanFieldScales } = ringPhysics();
  const standard = { fsrGHz: 100, intrinsicMHz: 100, externalMHz: 100, detuningMHz: 300,
    lengthMm: 1.499, beta2: -100, gamma: 0.971, peakW: 2, inputMw: 20, maxOffsetTHz: 2 };
  const narrow = meanFieldScales(standard);
  close(narrow.periodPs, 10);
  close(narrow.intrinsic, 2 * Math.PI * 1e8 * 1e-11);
  close(narrow.coupling, 1 - Math.exp(-narrow.intrinsic));
  close(narrow.loss, (narrow.intrinsic + narrow.coupling) / 2);
  close(narrow.logLoss, 2 * Math.PI * 1e-3);
  close(narrow.detuning, 6 * Math.PI * 1e-3);
  close(narrow.drive, Math.sqrt(narrow.coupling * 0.020 / 2));
  close(narrow.nonlinear, 0.971 * 1.499e-3 * 2);
  close(narrow.dispersion, 100e-27 * 1.499e-3 * (4e12 * Math.PI) ** 2 / 2);
  const wide = meanFieldScales({ ...standard, maxOffsetTHz: 20, detuningMHz: -300 });
  close(wide.dispersion, narrow.dispersion * 100);
  close(wide.detuning, -narrow.detuning);
  close(wide.linearError, narrow.linearError);
  for (const detuningMHz of [-50001, -50000, -49999, 49999, 50000, 50001]) {
    const check = meanFieldScales({ ...standard, detuningMHz });
    assert.equal(check.checkResonance, Math.abs(detuningMHz) >= 50000);
  }
  for (const [s, percent] of [[0.01, 1.186], [0.005, 0.594], [0.0025, 0.297]]) {
    const units = 1e5 / (2 * Math.PI);
    const row = meanFieldScales({ ...standard, intrinsicMHz: units * s, gamma: 0,
      externalMHz: -units * Math.log(1 - s), detuningMHz: 2 * units * s, maxOffsetTHz: 0 });
    close(row.loss, s);
    close(row.coupling, s);
    close(row.dispersion, 0);
    close(row.nonlinear, 0);
    assert.equal(Number((100 * row.linearError).toFixed(3)), percent);
  }
  for (const intrinsicMHz of [0, 100]) {
    const closed = meanFieldScales({ ...standard, intrinsicMHz, externalMHz: 0, detuningMHz: 0 });
    close(closed.coupling, 0);
    close(closed.drive, 0);
    assert.equal(closed.linearError, null);
  }
  for (const invalid of [{ fsrGHz: 0 }, { lengthMm: -1 }, { externalMHz: -1 }, { peakW: 0 },
    { maxOffsetTHz: 1e280 }, { maxOffsetTHz: -1 }, { intrinsicMHz: -1 }, { detuningMHz: NaN }, { inputMw: -1 }])
    assert.equal(meanFieldScales({ ...standard, ...invalid }), null);
});

function fixture(t) {
  const tmp = join(root, 'build', 'guide-tests');
  mkdirSync(tmp, { recursive: true });
  const dir = mkdtempSync(join(tmp, '光梳 test-'));
  t.after(() => rmSync(dir, { recursive: true, force: true }));
  const input = join(dir, 'book.json');
  const output = join(dir, 'index.html');
  writeFileSync(input, JSON.stringify({ parts: [{ title: '试读', chapters: [
    { id: 'wave', label: '1', file: 'a.md' }, { id: 'ring', label: '2', file: 'b.md' }
  ] }] }));
  writeFileSync(join(dir, 'a.md'), '# 光波\n\n[第二章](b.md)\n\n<!-- eq:wave -->\n\n$$\nA=e^{i\\mu\\theta}\n$$\n');
  writeFileSync(join(dir, 'b.md'), '# 腔模\n\n见 [[eq:wave]]，$\\mu=1$。\n');
  return { dir, output, build: () => run('--book', input, '--out', output) };
}

test('a clean offline book has readable mathematics, cross-links and embedded fonts', t => {
  const f = fixture(t);
  const result = f.build();
  assert.equal(result.status, 0, result.stderr);
  const html = readFileSync(f.output, 'utf8');
  assert.match(html, /<math\b/);
  assert.match(html, /data:font\/woff2;base64,/);
  assert.match(html, /href="#ring"/);
  assert.match(html, /href="#eq-wave"/);
  assert.match(html, /id="eq-wave"/);
  assert.doesNotMatch(html, /(?:src|href)="(?:https?:|file:)|\[\[eq:|\.md"/);
  assert.equal(f.build().status, 0);
  assert.equal(readFileSync(f.output, 'utf8'), html);
});

test('a broken reference, duplicated identifier or bad formula never replaces a working book', t => {
  const f = fixture(t);
  writeFileSync(f.output, 'previous');
  for (const [input, reason] of [
    ['[未写的实验](#missing)', /missing/],
    ['<!-- eq:wave -->\n\n$$\nx\n$$', /wave/],
    ['$$\n\\badformula{x}\n$$', /badformula/],
    ['[@unknown]', /unknown/],
    ['<!-- lab:not-found -->', /not-found/],
    ['<!-- open:解答 -->', /unclosed/i],
    ['现场 $x + y', /delimiter/i],
    ['![missing](https://example.org/x.png)', /image/i],
  ]) {
    writeFileSync(join(f.dir, 'b.md'), '# 第二章\n\n' + input);
    const r = f.build();
    assert.notEqual(r.status, 0, input);
    assert.match(r.stderr, reason);
    assert.equal(readFileSync(f.output, 'utf8'), 'previous');
  }
});

test('complete book preserves the original experiments and can be printed offline', t => {
  const f = fixture(t);
  const r = run('--out', f.dir);
  assert.equal(r.status, 0, r.stderr.slice(-1200));
  const html = readFileSync(join(f.dir, 'zh', 'index.html'), 'utf8');
  const english = readFileSync(join(f.dir, 'en', 'index.html'), 'utf8');
  const book = JSON.parse(readFileSync(join(root, 'examples/guide/book.json'), 'utf8'));
  const [zh, en] = validatePair(html, english, book);
  assert.equal(en.pages, 55);
  assert.deepEqual(en, zh);
  const lessons = JSON.parse(readFileSync(join(root, 'examples/guide', book.lessons), 'utf8'));
  const experiments = Object.values(lessons).flatMap(group => Object.keys(group));
  assert.equal(new Set(experiments).size, 78);
  for (const guide of [html, english]) {
    const pages = [...guide.matchAll(/<section id="([\w-]+)"/g)].map(m => m[1]);
    assert.equal(pages[0], 'welcome');
    // Each case follows the physical question that motivates it.
    const cases = pages.flatMap((id, i) => /^E\d+$/.test(id) ? [[pages[i - 1], id]] : []);
    assert.deepEqual(cases, [
      ['turing', 'E01'], ['pulse', 'E05'], ['stability', 'E09'], ['multiple', 'E02'],
      ['recoil', 'E12'], ['statistics', 'E03'], ['grid', 'E04'], ['E04', 'E10'],
      ['states', 'E06'], ['crossing', 'E07'], ['conversion', 'E08'], ['E08', 'E11'],
    ]);
    const ids = new Set([...guide.matchAll(/ id="([^"]+)"/g)].map(m => m[1]));
    const links = new Set([...guide.matchAll(/ href="#([^"]+)"/g)].map(m => m[1]));
    const checkLink = id => assert.ok(ids.has(id) && links.has(id), id);
    for (const id of experiments) checkLink('run-' + id);
    for (let n = 1; n <= 32; n++) {
      const suffix = String(n).padStart(2, '0');
      checkLink('try-' + suffix);
      checkLink('key-' + suffix);
    }
    for (const id of ids) {
      if (id.startsWith('practice-')) checkLink('answer-' + id.slice(9));
      if (id.startsWith('answer-')) checkLink('practice-' + id.slice(7));
      if (/^(?:fig|cite|ref)-/.test(id)) checkLink(id);
    }
    const citations = [...guide.matchAll(/id="cite-(\d+)-1" href="#ref-([\w-]+)"/g)];
    const sources = [...guide.matchAll(/id="ref-([\w-]+)"/g)].map(m => m[1]);
    assert.deepEqual(citations.map(m => m[2]), sources);
    assert.ok(sources.length >= 66 && citations.every((m, i) => Number(m[1]) === i + 1));
    const figures = [...guide.matchAll(/<figure class="journal-figure"[\s\S]*?<\/figure>/g)];
    assert.ok(figures.length >= 19);
    for (const [figure] of figures) {
      assert.ok(figure.includes('data:image/') && figure.includes('class="credit"') &&
        figure.includes('https://doi.org/') && figure.includes('https://creativecommons.org/licenses/by/4.0/'));
    }
    // A blank line after a Markdown table header can leave both translations as plain text.
    assert.doesNotMatch(guide, /<p>\s*\|(?:\s*:?-{3,}:?\s*\|){2,}/);
  }
  assert.match(english, /<html lang="en">/);
  assert.match(html, /href="\.\.\/en\/index\.html"/);
  assert.match(english, /href="\.\.\/zh\/index\.html"/);
  assert.throws(() => validate(english.replace('../zh/index.html', '../elsewhere/index.html'), book), /resource/);
  assert.throws(() => validatePair(html, english.replace('application/x-tex">', 'application/x-tex">p+'), book), /formula/i);
  assert.throws(() => validatePair(html, english.replace('application/json" id="data-', 'application/json" id="wrong-'), book), /scripts/);
  assert.match(english, /Example 5\.1/);
  assert.match(english, /Copy LaTeX/);
  assert.match(english, /Search the book/);
  const { required } = book;
  assert.ok(required.length >= 107);
  assert.equal(validate(html, book).pages, 55);
  for (const [pattern, replacement, reason] of [
    ['id="resetField"', 'id="wrong"', /resetField/],
    ['data:font/woff2;base64,', 'data:wrong,', /font/i],
    [/<math\b[\s\S]*?<\/math>/, '', /MathML/],
    [/<script id="reader">[\s\S]*?<\/script>/, '', /reader/],
  ]) {
    assert.throws(() => validate(html.replace(pattern, replacement), book), reason);
  }
  for (const name of required) assert.ok(html.includes('id="' + name + '"'), name);
  assert.equal(html.match(/<section id=/g).length, 55);
  assert.ok(html.includes('id="search"') && html.includes('id="printBook"'));
  assert.ok(html.includes('id="fig-causal"') && html.includes('id="fig-waveform"'));
  assert.ok(html.includes('@page') && html.includes('beforeprint'));
  assert.ok(html.includes('id="ref-') && !html.includes('[[eq:'));
  assert.ok((html.match(/class="equation"/g) || []).length > 200);
});

test('book-local datasets and scripts come from the same folder as the chapters', t => {
  const f = fixture(t);
  const manifest = join(f.dir, 'book.json');
  const book = JSON.parse(readFileSync(manifest, 'utf8'));
  for (const name of ['data', 'styles', 'interactions']) mkdirSync(join(f.dir, name));
  writeFileSync(join(f.dir, 'data', 'custom.json'), '{"angle":60}');
  writeFileSync(join(f.dir, 'styles', 'custom.css'), 'h2{font-size:2em}');
  writeFileSync(join(f.dir, 'interactions', 'custom.js'), 'window.localBook = true;');
  writeFileSync(manifest, JSON.stringify({ ...book, datasets: ['custom'], scripts: ['custom'], styles: ['custom'] }));
  const r = f.build();
  assert.equal(r.status, 0, r.stderr);
  const html = readFileSync(f.output, 'utf8');
  assert.match(html, /"angle":60/);
  assert.match(html, /window\.localBook = true/);
  assert.match(html, /h2\{font-size:2em\}/);

  writeFileSync(join(f.dir, 'data', 'custom.json'), '{"angle":');
  const rejected = f.build();
  assert.notEqual(rejected.status, 0);
  assert.match(rejected.stderr, /JSON/);
  assert.equal(readFileSync(f.output, 'utf8'), html);
});

test('refuse a colliding staging file without deleting its contents', t => {
  const f = fixture(t);
  const setup = join(f.dir, 'occupied.cjs');
  writeFileSync(setup, "require('node:fs').writeFileSync('index.html.' + process.pid + '.tmp', 'unrelated');");
  const r = spawnSync(process.execPath, ['--require', setup, builder, '--book', 'book.json'],
    { cwd: f.dir, encoding: 'utf8' });
  assert.notEqual(r.status, 0);
  assert.match(r.stderr, /EEXIST/);
  assert.equal(readFileSync(f.output + '.' + r.pid + '.tmp', 'utf8'), 'unrelated');
});

test('dark-comb examples preserve switch times, spectral evidence and port normalization', () => {
  const data = JSON.parse(readFileSync(join(root, 'examples/guide/data/darkCases.json'), 'utf8'));
  assert.equal(Object.keys(data).length, 32);
  for (const key of Object.keys(data).filter(key => key.startsWith('E06-'))) {
    const { trace, frames } = data[key];
    assert.equal(trace.length, 801);
    assert.equal(frames.length, 31);
    for (const frame of frames) {
      assert.equal(trace[frame.traceIndex][0], frame.time);
      assert.equal(frame.wave.length, data[key].modes === 257 ? 512 : 256);
      assert.equal(frame.db.length, 121);
      assert.equal(frame.db[60], 0);
      assert.ok(frame.db.every(value => value >= -160 && value <= 0));
    }
    assert.ok(frames.some(f => f.time === 33));
  }
  const widths = ['w6-v1', 'extra-8', 'extra-10', 'extra-12'].map(name => {
    const tail = data['E06-' + name].trace.slice(400).map(sample => sample[2]);
    assert.ok(tail.every(value => value !== null && value > 0));
    const mean = tail.reduce((sum, value) => sum + value, 0) / tail.length;
    assert.ok(Math.max(...tail) - Math.min(...tail) <= mean * 0.01);
    return mean.toFixed(3);
  });
  assert.deepEqual(widths, ['5.873', '5.873', '8.678', '11.456']);
  for (const id of ['6', '4', '2', 'detune', 'drive']) {
    const axis = data[`E06-axis${id}-v1`];
    const matched = data[`E06-match${id}-v1`];
    assert.equal(axis.coefficient, 0.5);
    assert.equal(matched.coefficient, 1);
    assert.ok(Math.abs(axis.period - 100/3) < 1e-10);
    assert.ok(Math.abs(matched.period - axis.period) < 1e-10);
    assert.equal(axis.modes, 257);
    assert.equal(matched.modes, 257);
    assert.deepEqual(axis.frames[0].wave, matched.frames[0].wave);
    const tail = axis.trace.slice(565).map(sample => sample[2]);
    assert.ok(tail.every(value => value > 0));
    assert.equal(Math.max(...tail) - Math.min(...tail) > 0.01 * Math.max(...tail), id === '2');
    if (id === 'detune' || id === 'drive') {
      assert.deepEqual(axis.trace.slice(0, 331), data['E06-axis2-v1'].trace.slice(0, 331));
    }
  }
  for (const [width, name] of [[2, ''], [4, 'w4']]) {
    const initial = data[`E06-w${width}-v1`].trace.slice(0, 331);
    for (const intervention of ['detune', 'drive']) {
      const trace = data[`E06-${name}${intervention}-v1`].trace;
      assert.deepEqual(trace.slice(0, 331), initial);
      assert.equal(trace[330][0], 33);
    }
  }
  const paths = { 'E07-one-v1': 1, 'E07-shifted-v1': 1, 'E07-two-v1': 2,
    delayed: 1, laser: null, detuning: null };
  for (const [path, fsr] of Object.entries(paths)) {
    const { rows, frames } = data[path];
    const cuts = fsr === 2 ? [0, 200] : [0, 45, path === 'delayed' ? 120 : 105];
    assert.deepEqual(rows.map(r => r.start), cuts);
    assert.equal(frames.length, fsr === 2 ? 20 : 24);
    for (const t of cuts) assert.equal(frames.filter(f => f.time === t).length, 1);
    for (const frame of frames) {
      assert.equal(frame.row, cuts.filter(t => t <= frame.time).length - 1);
      assert.equal(frame.db.length, 129);
      assert.equal(Math.max(...frame.db), 0);
      assert.equal(frame.wave.length, 256);
    }
    if (fsr === null) assert.ok(rows.every(r => r.shifts.every(([, hz]) => hz === 0)));
    assert.equal(frames.at(-1).fsr, fsr);
    assert.equal(frames.at(-1).count, fsr ?? 0);
  }
  for (const prefix of ['', 'wide', 'sample']) {
    const bright = data[`E08-${prefix}bright-v1`];
    const dark = data[`E08-${prefix}dark-v1`];
    for (const sample of [bright, dark]) {
      assert.equal(sample.wave.length, 512);
      assert.ok(Math.abs(sample.external + sample.residual - 1) <= 1e-4);
    }
    assert.ok(dark.external > bright.external);
    if (prefix === 'wide') assert.ok(bright.external < 1e-8);
    else assert.ok(bright.internal > dark.internal);
  }
});

test('sweep displays retain all frames, measured recovery windows and paired outcomes', () => {
  const data = JSON.parse(readFileSync(join(root, 'examples/guide/data/soliton.json'), 'utf8'));
  assert.deepEqual([data.criteria, data.seed, data.dt, data.modes, data.angles],
    ['sweep-v1', 54, .05, 97, 128]);
  const {cpu, cuda} = data;
  for (const run of [cpu, cuda]) {
    assert.equal(run.steps, 95200);
    assert.deepEqual(run.stages.map(s => s.name), ['primary', 'mi', 'breather', 'single', 'off']);
    for (const [i, s] of run.stages.entries()) {
      assert.ok(s.first <= s.frame && s.frame <= s.last);
      if (i > 0) assert.ok(run.stages[i-1].last < s.first);
    }
    assert.equal(run.stages[3].frame, run.target);
    assert.equal(run.target+1, 3941);
    assert.equal(run.stages[4].frame+1, 4761);
    for (const series of [run.total, run.side, run.alpha]) {
      assert.equal(series.length, 4761);
      assert.ok(series.every(Number.isFinite));
    }
    assert.equal(run.alpha[run.target], 7.5);
    assert.equal(run.alpha.at(-1), 13.5);
    assert.ok(run.total.at(-1) > 0 && run.side.at(-1) < 1e-8*run.total.at(-1));
    assert.equal(Buffer.from(run.intensity, 'base64').length, 4761*data.angles);
    assert.equal(Buffer.from(run.spectrum, 'base64').length, 4761*data.modes);
    assert.equal(run.profiles.length, 18);
    for (const profile of run.profiles) {
      assert.equal(profile.raw.length, 151);
      assert.equal(profile.aligned.length, 151);
      assert.equal(profile.outcome, 'detected');
      assert.ok(profile.alignedMax < .1*Math.abs(profile.e));
    }
    assert.equal(run.trials.length, 83);
    assert.equal(run.trials[0].kind, 'control');
    assert.deepEqual(run.trials.slice(19).map(t => t.seed), Array.from({length:64}, (_, i) => 1000+i));
    for (const t of run.trials) {
      assert.equal(t.stages.length, 5);
      assert.equal(t.capture, t.stages[3]);
      assert.equal(t.complete, t.stages.includes('absent') ? 'absent' :
        t.stages.includes('unresolved') ? 'unresolved' : 'detected');
    }
  }
  const keys = run => run.trials.map(t => [t.kind, t.e, t.seed]);
  assert.deepEqual(keys(cpu), keys(cuda));
  for (const [test, expected] of [['capture', [52,5,6,1,0]], ['complete', [30,10,6,2,16]]]) {
    const tally = [0,0,0,0,0];
    for (let i=19; i<83; ++i) {
      const a = cpu.trials[i][test], b = cuda.trials[i][test];
      if (a === 'unresolved' || b === 'unresolved') tally[4]++;
      else if (a === 'detected') tally[b === 'detected' ? 0 : 1]++;
      else tally[b === 'detected' ? 2 : 3]++;
    }
    assert.deepEqual(tally, expected);
  }
});

test('dynamics labs carry resolved trajectories, paired controls and independent port checks', () => {
  const { breathing, selection, efficiency, radiation } =
    JSON.parse(readFileSync(join(root, 'examples/guide/data/dynamics.json'), 'utf8'));
  const near = (x, y, tol) => assert(Math.abs(x-y) < tol, x + ' vs ' + y);
  for (const b of Object.values(breathing)) {
    assert(b.time.at(-1)-b.time[0] > 2*b.period);
    for (const series of ['peak', 'comb', 'left', 'right', 'outer', 'wave', 'db']) {
      assert.equal(b[series].length, b.time.length);
    }
    for (const [i, wave] of b.wave.entries()) {
      assert.equal(wave.length, 256);
      assert.equal(b.db[i].length, 101);
      assert(Math.max(...wave) <= b.peak[i]+1.e-5);
      assert(b.comb[i] >= b.left[i]+b.right[i]+b.outer[i]-2.e-6);
    }
  }
  assert.equal(breathing.yu.period.toFixed(2), '1.34');
  near(breathing.bao.mirror, 0, 1.e-9);
  near(breathing.bao.wing, 3.04448, 1.e-4);
  const records = Object.values(selection.seeds);
  assert.deepEqual(Object.keys(selection.seeds).map(Number), Array.from({length: 64}, (_, i) => i+42));
  for (const { free, roll } of records) {
    assert.equal(roll.k, 8);
    for (const p of [free, roll]) {
      assert.equal(p.db.length, 65);
      if (p.k !== null) {
        assert.equal(p.k, p.peaks);
        assert.equal(p.k, p.pair);
      }
    }
  }
  assert.deepEqual([null, 9, 10].map(k => records.filter(v => v.free.k === k).length), [45, 13, 6]);
  assert.equal(selection.train.k, 8);
  const { probes } = JSON.parse(readFileSync(join(root, 'examples/guide/data/dynamics.json'), 'utf8'));
  assert.equal(probes.length, 10);
  for (const [i, segment] of probes.entries()) {
    assert.equal(segment.end, (i+1)*200);
    for (const series of [segment.even, segment.odd, segment.total]) {
      assert.equal(series.length, 201);
      assert.ok(series.every(x => Number.isFinite(x) && x > 0));
    }
  }
  const last = probes.at(-1);
  assert.equal(probes[0].period, null);
  near(last.period, 1.53688, 1.e-4);
  near(Math.abs(last.phase), Math.PI, .001);
  assert.ok(last.span > .37 && last.meanSpan < .007);
  assert.ok(last.even.some((x, i) => x > last.odd[i]) && last.even.some((x, i) => x < last.odd[i]));
  assert(selection.train.harmonic > selection.seeds['42'].roll.harmonic);
  for (const [key, points] of Object.entries(efficiency)) {
    assert.equal(points.length, key === 'shift' ? 22 : 81);
    for (const [i, p] of points.entries()) {
      near(p.delta+p.s, p.delta_p, 1.e-12);
      near(1-p.external-p.residual_pump, p.storage, 1.e-12);
      if (p.external > 1) {
        assert(p.storage < 0 && p.extended.external < 1);
        assert.equal(p.state, 'unsettled');
      }
      if (key !== 'shift') {
        near(p.delta, points[0].delta + (i%9)*.05, 1.e-12);
        near(p.x, points[40].x * (.9 + Math.floor(i/9)*.025), 1.e-12);
      }
    }
  }
  near(efficiency.shift[10].external, .806855, 1.e-6);
  near(efficiency.shift.at(-1).external, 0, 1.e-10);
  assert.equal(efficiency['map-a'].filter(p => p.external>1).length, 3);
  const { plus, minus, zero } = radiation;
  assert.equal(plus.left, -405);
  assert.equal(minus.right, 405);
  assert.equal(zero.left, null);
  assert.equal(zero.right, null);
  near(plus.speed, -minus.speed, 1.e-10);
  near(zero.speed, 0, 1.e-10);
  for (const v of Object.values(radiation)) {
    near(v.speed, v.peakSpeed, 2.e-5);
    assert.equal(v.db.length, 1025);
    assert.equal(v.position.length, v.time.length);
    assert.equal(v.direct.length, v.time.length);
  }
});
