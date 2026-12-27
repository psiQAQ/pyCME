import test from 'node:test';
import { validate, validatePair } from './validate.mjs';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { runInNewContext } from 'node:vm';

const root = fileURLToPath(new URL('../../', import.meta.url));
const builder = fileURLToPath(new URL('build.mjs', import.meta.url));
const run = (...args) => spawnSync(process.execPath, [builder, ...args], { cwd: root, encoding: 'utf8' });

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
  assert.equal(en.pages, 47);
  assert.deepEqual(en, zh);
  // A blank line after a Markdown table header can leave both translations as plain text.
  for (const guide of [html, english]) {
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
  assert.equal(validate(html, book).pages, 47);
  for (const [pattern, replacement, reason] of [
    ['id="resetField"', 'id="wrong"', /resetField/],
    ['data:font/woff2;base64,', 'data:wrong,', /font/i],
    [/<math\b[\s\S]*?<\/math>/, '', /MathML/],
    [/<script id="reader">[\s\S]*?<\/script>/, '', /reader/],
  ]) {
    assert.throws(() => validate(html.replace(pattern, replacement), book), reason);
  }
  for (const name of required) assert.ok(html.includes('id="' + name + '"'), name);
  assert.equal(html.match(/<section id=/g).length, 47);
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
