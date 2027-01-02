import test from 'node:test';
import { validate, validatePair } from './validate.mjs';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';
import { createRequire } from 'node:module';
import { annotateTerms, termDefinitions } from './terms.mjs';
import { bibliography } from './references.mjs';
import { journalFigure, figureIndex } from './papers.mjs';

const root = fileURLToPath(new URL('../../', import.meta.url));
const { parse } = createRequire(import.meta.url)('parse5');
const builder = fileURLToPath(new URL('build.mjs', import.meta.url));
const run = (...args) => spawnSync(process.execPath, [builder, ...args], { cwd: root, encoding: 'utf8' });

test('reading aids explain physical terms and abbreviations without rewriting scientific material', () => {
  for (const [english,words] of [[true,'detuning and FFT'],[false,'失谐与 FFT']]) {
    const untouched = `<a href="#example">${words}</a><pre><code>FFT</code></pre>` +
      '<span class="katex"><math><mi>FFT</mi></math></span><button>FFT</button>' +
      '<svg><text>FFT</text></svg><input value="FFT"><script>const tool="FFT"</script>';
    const text = `<p>${words} · pyCME &amp; FFT_length</p>`;
    const html = annotateTerms(text+untouched,english);
    assert.ok(html.endsWith(untouched));
    assert.equal(html.match(/data-term=/g).length,2);
    assert.equal(html.slice(0,-untouched.length).replace(/<\/?span[^>]*>/g,''),text);
    const identifiers = '<p>hdf5, cuda, cme, fsr, id, GHz.json, sweep.csv</p>';
    assert.equal(annotateTerms(identifiers, english), identifiers);
    const defs = termDefinitions(english);
    for (const [,id] of html.matchAll(/aria-describedby="([^"]+)"/g)) assert.ok(defs.includes(`id="${id}"`));
    assert.match(defs, /fast Fourier transform/i);
    if (!english) assert.match(defs, /快速傅里叶变换/);
  }
});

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
  const tmp = join(root, process.env.PYCME_GUIDE_TEST_DIR || 'build/guide-tests');
  assert.ok(tmp.startsWith(root));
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

function downloads(html) {
  const files = [];
  const sources = [];
  function visit(node) {
    const attrs = Object.fromEntries((node.attrs || []).map(a => [a.name, a.value]));
    if (node.tagName === 'a' && attrs.download) {
      assert.match(attrs.href, /^data:(?:text\/x-python|text\/csv|application\/json);charset=utf-8;base64,/);
      files.push([attrs.download, Buffer.from(attrs.href.split(',')[1], 'base64')]);
    }
    if (node.tagName === 'code' && attrs.class === 'script-source') {
      assert.equal(node.childNodes.length, 1);
      sources.push(Buffer.from(node.childNodes[0].value));
    }
    node.childNodes?.forEach(visit);
  }
  visit(parse(html));
  return { files, sources };
}

test('offline script downloads preserve UTF-8 source, CSV, explicit arguments and local figures', t => {
  const f = fixture(t);
  const manifest = join(f.dir, 'book.json');
  const book = JSON.parse(readFileSync(manifest, 'utf8'));
  writeFileSync(manifest, JSON.stringify({ ...book, lessons: 'lessons.json' }));
  writeFileSync(join(f.dir, 'lessons.json'), JSON.stringify({ '1.1': { seven_modes: ['七模', 'Seven modes'] } }));
  writeFileSync(join(f.dir, 'a.md'), '# 实验\n\n$A$\n\n<!-- routes:1.1 -->\n\n<!-- routes:1.2 -->\n');
  writeFileSync(join(f.dir, 'b.md'), '# 索引\n\n<!-- directory -->\n\n<!-- illustrations -->\n');
  mkdirSync(join(f.dir, 'scripts'));
  mkdirSync(join(f.dir, 'figures/reproduction'), { recursive: true });
  mkdirSync(join(f.dir, 'data/reproduction'), { recursive: true });
  const fields = 'data/reproduction/fields.csv';
  const complex = Buffer.from('mu,re,im\n0,1,-1\n');
  writeFileSync(join(f.dir, fields), complex);
  const trace = 'data/reproduction/trace.csv';
  const residuals = Buffer.from('T,raw_L2\n0,0\n1,1.5\n');
  writeFileSync(join(f.dir, trace), residuals);
  const table = 'data/reproduction/a.csv';
  const csv = Buffer.from('\uFEFF模号,强度\r\n2,0.05\r\n');
  writeFileSync(join(f.dir, table), csv);
  const file = 'trial.py';
  const python = Buffer.from('\uFEFF# 中文 Δμ 🌊\r\ns = "</code></pre><script>bad()</script> & [[eq:fake]]"\r\n');
  writeFileSync(join(f.dir, 'scripts', file), python);
  const figure = 'figures/reproduction/a.svg';
  const svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 40 20"><text>ω</text></svg>';
  writeFileSync(join(f.dir, figure), svg);
  const entry = { id: 'E03-study', step: '1.1', file, title: ['多次复算', 'Repeated trials'],
    purpose: ['检查首个边带', 'Check the first sideband'], args: ['--case', 'E03'],
    outputs: ['生成幅度图', 'Write an amplitude plot'], figure, table, fields, trace, caption: ['首个边带', 'First sideband'] };
  const other = { ...entry, id: 'E04-study', step: '1.2', args: undefined, full: false, figureIndex: false,
    table: undefined, fields: undefined, trace: undefined };
  const catalog = { version: 1, environment: ['已有 CPU 环境', 'Existing CPU environment'], scripts: [entry, other] };
  const save = data => writeFileSync(join(f.dir, 'scripts/catalog.json'), JSON.stringify(data));
  save(catalog);
  const result = f.build();
  assert.equal(result.status, 0, result.stderr);
  const html = readFileSync(f.output, 'utf8');
  const { files, sources } = downloads(html);
  const index = readFileSync(join(f.dir, 'script-index.json'));
  assert.deepEqual(files, [[file, python], ['a.csv', csv], ['fields.csv', complex],
    ['trace.csv', residuals], [file, python], ['script-index.json', index]]);
  const displayed = Buffer.from(python.toString('utf8').replaceAll('\r\n', '\n'));
  assert.deepEqual(sources, [displayed, displayed]);
  assert.ok(!html.includes('<script>bad()'));
  assert.ok(html.includes('href="#script-E04-study"') && html.includes('href="#run-seven_modes"'));
  assert.ok(html.includes('href="#fig-result-E03-study"') && !html.includes('href="#fig-result-E04-study"'));
  assert.ok(html.includes('id="fig-result-E04-study"'));
  assert.equal(html.split('--full').length, 2);
  assert.equal(html.split('默认计算代表点').length, 2);
  assert.ok(html.includes('已有 CPU 环境') && html.includes('trial.py --case E03'));
  assert.ok(html.includes('data:image/svg+xml;base64,' + Buffer.from(svg).toString('base64')));
  const record = JSON.parse(index);
  assert.equal(record.scripts[0].path, 'examples/guide/scripts/trial.py');
  assert.equal(record.scripts[0].figure, 'examples/guide/' + figure);
  assert.equal(record.scripts[0].table, 'examples/guide/' + table);
  assert.equal(record.scripts[0].fields, 'examples/guide/' + fields);
  assert.equal(record.scripts[0].trace, 'examples/guide/' + trace);
  assert.equal(record.scripts[1].table, undefined);
  assert.deepEqual(record.scripts.map(item => item.full), [true, false]);
  assert.deepEqual(record.scripts.map(item => item.figureIndex), [true, false]);
  assert.deepEqual(record.scripts[0].args, entry.args);
  assert.equal(record.scripts[1].anchor, '#script-E04-study');
  assert.equal(record.examples[0].path, 'examples/seven_modes.json');
  assert.throws(() => validate(html.replace(python.toString('base64'), 'eA=='), book), /source/i);
  assert.throws(() => validate(html.replace('text/x-python', 'text/html'), book), /download|resource/i);
  assert.throws(() => validate(html.replace('download="trial.py"', 'download="wrong.py"'), book), /index/i);
  assert.throws(() => validate(html.replace('download="a.csv"', 'download="wrong.csv"'), book), /index/i);
  assert.throws(() => validate(html.replace('download="fields.csv"', 'download="a.csv"'), book), /index/i);
  assert.throws(() => validate(html.replace('text/csv', 'text/x-python'), book), /download/i);
  for (const change of [{ file: '../trial.py' }, { title: ['单语'] }, { caption: undefined },
    { step: '1.8' }, { args: ['--case', 'A;exit'] }, { figure: '../a.svg' },
    { trace: table }, { trace: fields }, { trace: 'data/reproduction/../a.csv' },
    { table: 'data/reproduction/../a.csv' }, { fields: table }, { full: 'false' }, { figureIndex: 1 }, { id: other.id }]) {
    save({ ...catalog, scripts: [{ ...entry, ...change }, other] });
    const bad = f.build();
    assert.notEqual(bad.status, 0, JSON.stringify(change));
    assert.equal(readFileSync(f.output, 'utf8'), html);
    assert.deepEqual(readFileSync(join(f.dir, 'script-index.json')), index);
  }
  save(catalog);
  writeFileSync(join(f.dir, figure), svg.replace('<text>', '<image href="https://example.org" /><text>'));
  assert.notEqual(f.build().status, 0);
  writeFileSync(join(f.dir, figure), svg);
  writeFileSync(join(f.dir, table), Buffer.from([0xff, 0xc0]));
  assert.notEqual(f.build().status, 0);
  writeFileSync(join(f.dir, table), csv);
  writeFileSync(join(f.dir, 'scripts', file), Buffer.from([0xff, 0xc0]));
  assert.notEqual(f.build().status, 0);
});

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
  const index = readFileSync(join(f.dir, 'script-index.json'));
  const { chapters, examples, scripts, snippets } = JSON.parse(index);
  assert.equal(chapters.length, 55);
  for (const chapter of chapters) {
    for (const lang of ['zh-CN', 'en']) {
      for (const path of chapter.files[lang]) assert.ok(readFileSync(join(root, path)).length > 0);
    }
  }
  const comparisons = [
    'controlled-restart', 'controlled-grid', 'sweep-stability', 'sweep-capture', 'E02-steps', 'E03-study', 'E04-study',
    'E09-study-yu', 'E09-study-lucas44', 'E09-study-lucas-fine', 'E09-study-lucas90', 'E09-study-bao',
    'E10-study-selection', 'E10-study-branch', 'E10-study-instability', 'E10-study-alternating',
    'E11-study-shift', 'E11-study-map-a', 'E11-study-map-b',
    'E12-study-radiation', 'E12-study-detuning', 'E12-study-herr',
  ];
  assert.ok(new Set(experiments).size >= 59);
  assert.deepEqual(examples.map(row => row.id), experiments);
  for (const id of comparisons) {
    assert.ok(!experiments.includes(id), id);
    assert.ok(scripts.some(s => s.id === id), id);
  }
  for (const guide of [html, english]) {
    const pages = [...guide.matchAll(/<section id="([\w-]+)"/g)].map(m => m[1]);
    assert.equal(pages[0], 'welcome');
    assert.ok(!/\[\[(?:eq|fig|table|ex):/.test(guide));
    assert.ok(guide.includes('href="#eq-cav-dispersion"') && guide.includes('href="#eq-cav-nlse"'));
    for (const [,id,section] of guide.matchAll(/<section id="([\w-]+)">([\s\S]*?)<\/section>/g))
      assert.ok(section.includes('data-term='), 'No inline definitions in ' + id);
    const prose = guide.slice(guide.indexOf('<article id="book"'),guide.lastIndexOf('</article>'))
      .replace(/<(svg|code|math|pre)\b[^>]*>[\s\S]*?<\/\1>/g,'')
      .replace(/<[^>]*>/g,'').replace(/\s+/g,' ');
    for (const [key,full] of [['CME','coupled-mode equations'],['CPU','central processing unit'],
        ['GPU','graphics processing unit'],['FSR','free spectral range'],['FFT','fast Fourier transform'],
        ['RK4','fourth-order Runge–Kutta method'],['MI','modulation instability'],
        ['SPM','self-phase modulation'],['XPM','cross-phase modulation'],['DKS','dissipative Kerr soliton'],
        ['CDF','cumulative distribution function'],['CSV','comma-separated values'],['ACRE','avoiding chaotic region function']]) {
      const first = prose.search(new RegExp('\\b'+key+'\\b'));
      assert.ok(first>0 && prose.slice(Math.max(0,first-85),first).toLowerCase().includes(full.toLowerCase()),
        key+' first appears in '+prose.slice(first-65,first+20));
    }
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
    for (const row of [...scripts, ...examples]) {
      assert.ok(ids.has(row.chapter) && ids.has(row.section.slice(1)), row.id);
      const chapter = chapters.find(ch => ch.id === row.chapter);
      for (const lang of ['zh-CN', 'en']) {
        const files = chapter.files[lang].map(path => readFileSync(join(root, path), 'utf8'));
        assert.ok(files.some(text => text.includes('<!-- routes:' + row.step + ' -->')), row.id);
      }
    }
    const files = new Map(downloads(guide).files);
    assert.deepEqual(files.get('script-index.json'), index);
    assert.equal(snippets.length, 16);
    for (const snippet of snippets) {
      assert.ok(ids.has(snippet.anchor.slice(1)), snippet.file);
      assert.deepEqual(files.get(snippet.file), Buffer.from(snippet.source));
      const chapter = chapters.find(ch => ch.id === snippet.chapter);
      for (const lang of ['zh-CN', 'en']) {
        const sources = chapter.files[lang].map(path => readFileSync(join(root, path), 'utf8').replaceAll('\r\n', '\n'));
        assert.ok(sources.some(text => text.includes(snippet.source)), snippet.file);
      }
    }
    for (const script of scripts) {
      checkLink('script-' + script.id);
      assert.ok(!ids.has('run-' + script.id));
      assert.match(script.path, /^examples\/guide\/scripts\/[\w-]+\.py$/);
      assert.deepEqual(files.get(script.path.split('/').at(-1)), readFileSync(join(root, script.path)));
      if (script.figure) {
        assert.ok(ids.has('fig-result-' + script.id));
        if (script.figureIndex) checkLink('fig-result-' + script.id);
        const bytes = readFileSync(join(root, script.figure));
        assert.ok(guide.includes('data:image/svg+xml;base64,' + bytes.toString('base64')));
      }
      if (script.trace) {
        assert.deepEqual(files.get(script.trace.split('/').at(-1)), readFileSync(join(root, script.trace)));
      }
      if (script.fields) {
        assert.deepEqual(files.get(script.fields.split('/').at(-1)), readFileSync(join(root, script.fields)));
      }
      if (script.table) {
        assert.match(script.table, /^examples\/guide\/data\/reproduction\/[\w-]+\.csv$/);
        assert.deepEqual(files.get(script.table.split('/').at(-1)), readFileSync(join(root, script.table)));
      }
    }
    for (let n = 1; n <= 32; n++) {
      const suffix = String(n).padStart(2, '0');
      checkLink('try-' + suffix);
      checkLink('key-' + suffix);
    }
    for (const id of ids) {
      if (id.startsWith('practice-')) checkLink('answer-' + id.slice(9));
      if (id.startsWith('answer-')) checkLink('practice-' + id.slice(7));
      // Script plots can be omitted from the figure list and are checked above.
      if (/^(?:fig|cite|ref)-/.test(id) && !id.startsWith('fig-result-')) checkLink(id);
    }
    const citations = [...guide.matchAll(/id="cite-(\d+)-1" href="#ref-([\w-]+)"/g)];
    const sources = [...guide.matchAll(/id="ref-([\w-]+)"/g)].map(m => m[1]);
    assert.deepEqual(citations.map(m => m[2]), sources);
    assert.ok(sources.length >= 66 && citations.every((m, i) => Number(m[1]) === i + 1));
    for (const key of ['two-sources', 'two-crossings']) {
      checkLink('fig-' + key);
      const file = (guide === english ? 'en-' : 'zh-CN-') + key + '.png';
      const screen = readFileSync(join(root, 'examples/guide/figures/desktop', file));
      assert.ok(guide.includes('data:image/png;base64,' + screen.toString('base64')));
    }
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
      // The RK4 stage at exactly T=33 already sees the new drive.
      const baseline = data['E06-axis2-v1'].trace;
      assert.deepEqual(axis.trace.slice(0, 330), baseline.slice(0, 330));
      assert.notDeepEqual(axis.trace[330], baseline[330]);
    }
  }
  for (const [width, name] of [[2, ''], [4, 'w4']]) {
    const initial = data[`E06-w${width}-v1`].trace;
    for (const intervention of ['detune', 'drive']) {
      const trace = data[`E06-${name}${intervention}-v1`].trace;
      assert.deepEqual(trace.slice(0, 330), initial.slice(0, 330));
      if (width === 4) assert.notDeepEqual(trace[330], initial[330]);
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
    ['sweep-v1', 5, .05, 97, 128]);
  for (const file of ['book.json', 'en/book.json']) {
    const book = JSON.parse(readFileSync(join(root, 'examples/guide', file), 'utf8'));
    assert.equal(Number(book.captions.solitonPath.match(/\d+/)[0]), data.seed);
  }
  const trace = readFileSync(join(root, 'examples/guide/data/reproduction/trajectory.csv'), 'utf8')
    .trim().split(/\r?\n/);
  assert.equal(trace.shift(), 'T,raw_L2,modal_L2,relative_energy,aligned_L2');
  assert.equal(trace.length, data.cpu.total.length);
  for (const [i, row] of trace.entries()) {
    const [time, raw, modal, energy, aligned] = row.split(',');
    assert.ok(Math.abs(Number(time)-i*data.dt) < 1e-12);
    assert.ok([raw, modal, energy].every(x => x !== '' && Number.isFinite(Number(x))));
    const {first, last} = data.cpu.stages[3];
    assert.equal(aligned !== '', i >= first && i <= last);
  }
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
    assert.equal(run.trials.length, 27);
    assert.equal(run.trials[0].kind, 'control');
    assert.deepEqual(run.trials.slice(19).map(t => t.seed), Array.from({length:8}, (_, i) => 1000+i));
    for (const t of run.trials) {
      assert.equal(t.stages.length, 5);
      assert.equal(t.capture, t.stages[3]);
      assert.equal(t.complete, t.stages.includes('absent') ? 'absent' :
        t.stages.includes('unresolved') ? 'unresolved' : 'detected');
    }
  }
  const keys = run => run.trials.map(t => [t.kind, t.e, t.seed]);
  assert.deepEqual(keys(cpu), keys(cuda));
  for (const [test, first, stop, expected] of [
    ['capture', 1, 19, [11,2,4,1,0]], ['complete', 1, 19, [3,3,4,1,7]],
    ['capture', 19, 27, [5,1,2,0,0]], ['complete', 19, 27, [3,1,1,1,2]],
  ]) {
    const tally = [0,0,0,0,0];
    for (let i=first; i<stop; ++i) {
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
