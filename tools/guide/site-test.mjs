/** Run after the bilingual site build. No browser or network needed. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { Script } from 'node:vm';
import { parse } from 'parse5';
import { formation } from '../../site/plots.mjs';

const output = fileURLToPath(new URL('../../build/site/', import.meta.url));
const read = file => readFileSync(resolve(output, file), 'utf8');
const solver = JSON.parse(read('../sweep.json'));

test('ring animation follows the solver from a CW state to the held pulse', () => {
  assert.equal(solver.algorithm, 'PCG64-center-out-v2');
  assert.equal(solver.seed, 42);
  assert.equal(solver.regions[406] === 1, false);
  assert.ok(solver.regions.slice(407).every(n => n === 1));
  for (const [index, expected] of [[120, 0], [240, 5], [640, 1]]) {
    const frame = formation(solver, index);
    assert.equal(solver.regions[index], expected);
    assert.equal(frame.core.length / 2, expected);
    assert.equal(frame.lines.length, 97);
    assert.equal(frame.lines.filter(v => v > 0).length, solver.db[index].filter(v => v > 0).length);
    if (expected) assert.ok(Math.abs(frame.core.reduce((a,b) => a + b, 0) - 1000) < 1e-9);
  }
});

for (const lang of ['en', 'zh']) {
  test('complete offline home, data, case links and book · ' + lang, () => {
    const file = lang === 'en' ? 'index.html' : 'zh/index.html';
    const html = read(file);
    const errors = [];
    const page = parse(html, { onParseError: e => errors.push(e.code + ' at ' + e.startLine) });
    assert.deepEqual(errors, []);
    const ids = new Set(), hrefs = [], math = [], scripts = [];
    function walk(node) {
      const a = Object.fromEntries((node.attrs || []).map(p => [p.name, p.value]));
      if (a.id) {
        assert.ok(!ids.has(a.id), a.id);
        ids.add(a.id);
      }
      if (node.tagName === 'html') assert.equal(a.lang, lang === 'en' ? 'en' : 'zh-CN');
      if (node.tagName === 'math') math.push(node);
      if (node.tagName === 'a') hrefs.push(a.href);
      if (a.src) assert.ok(a.src.startsWith('data:'), a.src.slice(0, 58));
      if (node.tagName === 'script') {
        const val = node.childNodes.map(n => n.value).join('');
        if (a.type === 'application/json') scripts.push(JSON.parse(val));
        else new Script(val);
      }
      node.childNodes?.forEach(walk);
    }
    walk(page);
    assert.ok(math.length >= 5);
    assert.doesNotMatch(html, /(?:localhost|file:\/\/|\.scratch|[a-z]:[\\/]Users|@import|https:\/\/cdn\.)/i);
    for (const id of ['physics', 'sweep', 'theory', 'applications', 'studies', 'download', 'language',
                      'formation', 'hero-time', 'frame', 'play', 'hold', 'spectrum', 'waveform', 'energy'])
      assert.ok(ids.has(id), id);
    for (const href of hrefs) {
      assert.ok(href);
      if (href.startsWith('https://')) continue;
      const [dest, anchor] = href.split('#');
      const target = dest ? read(resolve(output, file, '..', dest)) : html;
      if (anchor) assert.ok(target.includes('id="' + anchor + '"'), href);
    }
    for (const id of ['start', 'panel', 'E01', 'E02', 'E03', 'E04', 'E05'])
      assert.ok(hrefs.some(h => h.endsWith('guide/' + lang + '/index.html#' + id)), id);
    const guide = read('guide/' + lang + '/index.html');
    const sweep = guide.split('<section id="start"')[1].split('</section>')[0];
    assert.ok(sweep.includes('id="step-18-1"') && sweep.includes('id="run-fixed_power"'));
    assert.ok(html.includes(lang === 'zh' ? '12 个文献实验' : '12 experiments'));
    assert.ok(hrefs.includes('https://github.com/psiQAQ/pyCME/releases/latest'));
    const data = scripts.find(value => value.sweep);
    // The embedded JSON rounds signed zero to zero. Compare the exact wire values.
    assert.deepEqual(data.sweep, JSON.parse(JSON.stringify(solver)));
    assert.equal(data.sweep.steps, 32000);
    assert.equal(data.sweep.time.length, 641);
    assert.equal(data.sweep.stop, 240);
    assert.deepEqual(data.stairs.frames.map(({sample, count}) => [sample, count]), [
      [481, 12], [721, 7], [769, 4], [817, 4], [865, 4], [913, 2], [961, 1], [1001, 1],
    ]);
    assert.deepEqual([720, 768, 816].map(i => data.stairs.energy[i].toFixed(2)),
                     ['2937.52', '1858.15', '1972.71']);
    assert.ok(data.stairs.energy[768] < data.stairs.energy[720]);
    assert.ok(data.stairs.energy[816] > data.stairs.energy[768]);
    assert.equal(data.map.length, 289);
    assert.equal(data.map.filter(p => p.x > 0 && p.candidate === '?').length, 69);
    assert.equal(data.histograms['2.00'].counts.reduce((a,b)=>a+b), 1000);
    assert.equal(data.histograms['2.00'].counts[1], 10);
    assert.equal(data.scaling.length, 6);
  });
}
