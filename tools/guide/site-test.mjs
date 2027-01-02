/** Run after the bilingual site build. No browser or network needed. */
import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { fileURLToPath } from 'node:url';
import { resolve } from 'node:path';
import { Script } from 'node:vm';
import { parse } from 'parse5';
import { formation, decodeSweep, displayFrame } from '../../site/plots.mjs';

const output = fileURLToPath(new URL('../../build/site/', import.meta.url));
const read = file => readFileSync(resolve(output, file), 'utf8');
const solver = JSON.parse(read('../sweep.json'));

test('the five display frames use the same scale and bytes as the textbook', () => {
  const book = JSON.parse(readFileSync(new URL('../../examples/guide/data/soliton.json', import.meta.url)));
  const run = decodeSweep(solver);
  assert.equal(run.seed, 5);
  assert.equal(run.target, 3940);
  assert.equal(run.dt, .05);
  assert.deepEqual(run.stages.map(s => [s.name, s.frame+1]),
    [['primary',474], ['mi',1477], ['breather',3141], ['single',3941], ['off',4761]]);
  for (const key of ['total','side','alpha','stages','intensity','spectrum'])
    assert.deepEqual(solver[key], book.cpu[key], key);
  for (const {frame:i} of run.stages) {
    const {pulse,db} = displayFrame(run,i);
    const {core,lines} = formation(run,i);
    assert.equal(pulse.length, 128);
    assert.ok(pulse.every(v=>v >= 0 && v <= run.top));
    assert.equal(lines.length, 97);
    assert.ok(db.every(v=>v >= -80 && v <= 0));
    assert.equal(lines.filter(v=>v>0).length, db.filter(v=>v>-80).length);
    if(core.length) assert.ok(Math.abs(core.reduce((a,b)=>a+b,0)-1000)<1e-9);
  }
  assert.equal(formation(run,run.target).core.length,2);
  assert.equal(formation(run,4760).core.length,0);
  assert.equal(formation(run,4760).lines.filter(v=>v>0).length,1);
  assert.ok(Math.abs(Math.max(...displayFrame(run,3940).pulse)-16.8262)<.2);
});

for (const lang of ['en', 'zh']) {
  test('complete offline home, data, case links and book · ' + lang, () => {
    const file = lang === 'en' ? 'index.html' : 'zh/index.html';
    const html = read(file);
    const errors = [];
    const page = parse(html, { onParseError: e => errors.push(e.code + ' at ' + e.startLine) });
    assert.deepEqual(errors, []);
    const ids = new Set(), hrefs = [], math = [], scripts = [], gpuRows = [];
    function text(node) {
      return node.value ?? node.childNodes.map(text).join(' ');
    }
    function walk(node, inGpu = false) {
      const a = Object.fromEntries((node.attrs || []).map(p => [p.name, p.value]));
      if (a.id) {
        assert.ok(!ids.has(a.id), a.id);
        ids.add(a.id);
      }
      if (node.tagName === 'html') assert.equal(a.lang, lang === 'en' ? 'en' : 'zh-CN');
      const gpu = inGpu || a.id === 'gpu-requirements';
      if (gpu && node.tagName === 'tr' && node.childNodes.some(child => child.tagName === 'td')) {
        gpuRows.push(node.childNodes.filter(child => child.tagName).map(text));
      }
      if (node.tagName === 'math') math.push(node);
      if (node.tagName === 'a') hrefs.push(a.href);
      if (a.src) assert.ok(a.src.startsWith('data:'), a.src.slice(0, 58));
      if (node.tagName === 'script') {
        const val = node.childNodes.map(n => n.value).join('');
        if (a.type === 'application/json') scripts.push(JSON.parse(val));
        else new Script(val);
      }
      node.childNodes?.forEach(child => walk(child, gpu));
    }
    walk(page);
    assert.ok(math.length >= 5);
    assert.doesNotMatch(html, /(?:localhost|file:\/\/|\.scratch|[a-z]:[\\/]Users|@import|https:\/\/cdn\.)/i);
    for (const id of ['physics', 'sweep', 'theory', 'applications', 'studies', 'download', 'language',
                      'formation', 'hero-time', 'frame', 'play', 'stages', 'previous', 'next', 'evolution', 'spectrum', 'waveform', 'energy'])
      assert.ok(ids.has(id), id);
    for (const href of hrefs) {
      assert.ok(href);
      if (href.startsWith('https://')) continue;
      const [dest, anchor] = href.split('#');
      const target = dest ? read(resolve(output, file, '..', dest)) : html;
      if (anchor) assert.ok(target.includes('id="' + anchor + '"'), href);
    }
    for (const id of ['fig-solitonPath', 'panel', ...Array.from({length:12}, (_,i)=>'E'+String(i+1).padStart(2,'0'))])
      assert.ok(hrefs.some(h => h.endsWith('guide/' + lang + '/index.html#' + id)), id);
    const guide = read('guide/' + lang + '/index.html');
    const sweep = guide.split('<section id="start"')[1].split('</section>')[0];
    assert.ok(sweep.includes('id="step-18-1"') && sweep.includes('id="run-fixed_power"'));
    assert.ok(html.includes(lang === 'zh' ? '12 个文献实验' : '12 experiments'));
    assert.ok(hrefs.includes('https://github.com/psiQAQ/pyCME/releases/latest'));
    assert.ok(ids.has('gpu-requirements'));
    assert.ok(hrefs.includes('https://github.com/psiQAQ/pyCME/blob/main/docs/'+(lang==='en'?'en/':'')+'cuda.md'));
    const exactModel = /\bRTX\s+\d{4}\b/i;
    assert.ok(!exactModel.test(html), 'Group consumer GPUs by series on the home page');
    assert.ok(!exactModel.test(guide), 'Group consumer GPUs by series in the textbook');
    assert.ok(html.includes('GeForce RTX') && html.includes('8.9'));
    assert.ok(html.includes('1.1.0'));
    assert.doesNotMatch(html, /Release 1\.0\.0 has two builds|已发布的 1\.0\.0 有两个程序包|Pending|待验收/);
    assert.equal(gpuRows.length, 4);
    const passed = lang === 'en' ? /^Passed$/ : /^通过$/;
    for (const [i, [series, capability, source, zip]] of [
      ['20', '7.5', passed, passed],
      ['30', '8.6', /No hardware test|尚未实卡测试/, /Awaiting hardware|待有实卡后补测/],
      ['40', '8.9', passed, passed],
      ['50', '12.0', passed, /^Not tested$|^未测试$/],
    ].entries()) {
      const [device, sourceTest, zipTest] = gpuRows[i];
      assert.ok(device.includes('RTX ' + series) && device.includes(capability));
      assert.match(sourceTest, source);
      assert.match(zipTest, zip);
    }
    assert.doesNotMatch(html, /The current build requires exactly 8\.9|当前版本要求首个可见设备/);
    const counts = JSON.parse(readFileSync(new URL('../../examples/guide/data/windows.json', import.meta.url)));
    assert.ok(html.includes(counts.map(row=>row.n).join(lang==='en'?', ':'、')));
    const data = scripts.find(value => value.sweep);
    // The embedded JSON rounds signed zero to zero. Compare the exact wire values.
    assert.deepEqual(data.sweep, JSON.parse(JSON.stringify(solver)));
    assert.equal(data.sweep.steps, 95200);
    assert.equal(data.sweep.total.length, 4761);
    assert.ok(html.includes('3941 / 4761'));
    assert.equal(html.match(/data-stage-frame="/g).length, 5);
    assert.doesNotMatch(html,/95\.49 ns|641 \/ 641|batch supported RK4|在 CUDA 上批量计算/);
    assert.ok(sweep.includes('id="fig-solitonPath"'));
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
