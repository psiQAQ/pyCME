/** Annotate ordinary prose without serializing the equation, plot or source markup again. */
import { parseFragment } from 'parse5';
import { escapeHtml as escape } from './references.mjs';
import { abbreviations, concepts, units } from './vocabulary.mjs';

const excluded = new Set(['a','script','style','svg','math','code','pre','samp','kbd','button',
  'select','textarea','input','output','label','summary','h1','h2','h3','h4','h5','h6','canvas','template']);
const prose = new Set(['p','li','dd','dt','td','th','figcaption','caption','small']);
const escapePattern = word => word.replace(/[.*+?^${}()|[\]\\]/g, '\\$&');

function language(english) {
  const words = new Map();
  const descriptions = [];
  const exact = new Map();
  function add(names, description) {
    const id = 'meaning-' + descriptions.length;
    descriptions.push(`<span id="${id}">${escape(description)}</span>`);
    for (const name of names) words.set(name.toLowerCase(), id);
  }
  for (const [short, full, zh, detail, explanation] of [...abbreviations,...units]) {
    const names = [short];
    if (['FFT','FSR','CPU','GPU','ID','CSV'].includes(short)) names.push(short+'s');
    if (short === 'µs') names.push('μs');
    for (const name of names) exact.set(name.toLowerCase(), name);
    add(names, english ? `${full} (${short}) — ${detail}` : `${zh}（${full}，${short}）${explanation}`);
  }
  for (const [enNames, zhNames, en, zh] of concepts) {
    add(english ? enNames : zhNames, english ? en : zh);
  }
  const alternatives = [...words.keys()].sort((a,b)=>b.length-a.length).map(name => {
    const pattern = escapePattern(name);
    // English words and units must not match inside identifiers. Chinese prose has no word spacing.
    return /[a-z]/i.test(name) ? `(?<![a-z0-9_])${pattern}(?![a-z0-9_])` : pattern;
  });
  return {words, exact, pattern:new RegExp(alternatives.join('|'),'giu'),
    definitions:`<div id="term-definitions" hidden>${descriptions.join('')}</div>`};
}

const languages = {en:language(true), zh:language(false)};

export function termDefinitions(english) {
  return languages[english?'en':'zh'].definitions;
}

export function annotateTerms(html, english) {
  const {words,exact,pattern} = languages[english?'en':'zh'];
  const seen = new Set();
  const parts = [];
  let pos = 0;
  function annotate(node) {
    const {startOffset:start,endOffset:end} = node.sourceCodeLocation;
    const source = node.value;
    let offset = 0;
    const pieces = [];
    for (const match of source.matchAll(pattern)) {
      const word = match[0], key = word.toLowerCase(), id = words.get(key);
      // Keep "id", "in", names, URLs, file extensions and source identifiers intact.
      if (!id || (exact.has(key) && exact.get(key) !== word) ||
          /[./#]$/.test(source.slice(0,match.index)) ||
          /^[-_.][a-z0-9]/i.test(source.slice(match.index+word.length))) continue;
      const first = !seen.has(id);
      seen.add(id);
      pieces.push(escape(source.slice(offset,match.index)),
        `<span class="term${first?' term-first':''}" data-term="${id}" role="button" ` +
        `tabindex="${first?0:-1}" aria-describedby="${id}">${escape(word)}</span>`);
      offset = match.index+word.length;
    }
    if (!offset) return;
    parts.push(html.slice(pos,start), ...pieces, escape(source.slice(offset)));
    pos = end;
  }
  function visit(node,eligible=false) {
    if (node.nodeName === '#text') {
      if (eligible && node.value.trim() && node.sourceCodeLocation) annotate(node);
      return;
    }
    const tag = node.tagName;
    if (tag==='h2' || tag==='h3') seen.clear();
    if (excluded.has(tag)) return;
    const classes = node.attrs?.find(a=>a.name==='class')?.value || '';
    if (/\b(katex|equation|number|references|bibliography|copy|term|selectors|interactive|telemetry|eyebrow)\b/.test(classes)) return;
    for (const child of node.childNodes || []) visit(child, eligible || prose.has(tag));
  }
  visit(parseFragment(html,{sourceCodeLocationInfo:true}));
  parts.push(html.slice(pos));
  return parts.join('');
}
