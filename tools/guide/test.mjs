import test from 'node:test';
import { validate, validatePair } from './validate.mjs';
import assert from 'node:assert/strict';
import { mkdtempSync, mkdirSync, readFileSync, writeFileSync, rmSync } from 'node:fs';
import { spawnSync } from 'node:child_process';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';

const root = fileURLToPath(new URL('../../', import.meta.url));
const builder = fileURLToPath(new URL('build.mjs', import.meta.url));
const run = (...args) => spawnSync(process.execPath, [builder, ...args], { cwd: root, encoding: 'utf8' });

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
