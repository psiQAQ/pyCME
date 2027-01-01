/** Build a complete book without a web server or network access. Node 24. */
import { closeSync, mkdirSync, openSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { formula, mathAssets } from './math.mjs';
import { annotateTerms } from './terms.mjs';
import { layout } from './layout.mjs';
import { experimentIndex, lessonRows } from './lessons.mjs';
import { scriptCatalog, pythonExample } from './scripts.mjs';
import { figureIndex, journalFigure } from './papers.mjs';
import { validate, validatePair } from './validate.mjs';
import { bibliography, escapeHtml as esc } from './references.mjs';

const require = createRequire(import.meta.url);
const root = fileURLToPath(new URL('../../examples/guide/', import.meta.url));
const read = path => readFileSync(path, 'utf8').replace(/\r\n/g, '\n');
const { unified } = require('unified');
const markdown = unified().use(require('remark-parse').default).use(require('remark-gfm').default)
  .use(require('remark-rehype').default).use(require('rehype-stringify').default);

// Keep TeX out of Markdown emphasis, backslash escapes and GFM table delimiters.
// Fenced examples and inline code are always literal.

function directives(chapter, context, take) {
  const { id, label, file } = chapter;
  const { book, folder, english } = context;
  const source = chapter.body.replace(/^<!-- solutions -->$/gm, () =>
    read(join(folder, 'appendices', 'answers.md'))
  ).replace(/^<!-- experiment:(E0[1-9]|E1[0-2]) -->$/gm, (_, key) => {
    if (key !== id) throw Error('Incorrect example ' + key);
    return read(join(dirname(file), key + '-lab.md'));
  });
  let depth = 0;
  let figure = 0;
  let pendingEquation = '';
  let equation = 0;
  function display(tex) {
    if (!tex) throw Error('Empty equation');
    const n = label + '.' + ++equation;
    const key = pendingEquation || id + '-' + equation;
    pendingEquation = '';
    if (context.equations.has(key)) throw Error('Duplicate equation ' + key);
    context.equations.set(key, n);
    return take('<div class="equation" id="eq-' + key + '"><div class="math">' +
      formula(tex, true) + '</div><a class="number" href="#eq-' + key + '">(' + n + ')</a>' +
      '<button type="button" class="copy" aria-label="' +
      (english ? 'Copy LaTeX for equation ' + n + '">Copy' : '复制公式 ' + n + ' 的 LaTeX">复制') + '</button></div>');
  }
  function command(kind, value) {
    if (kind === 'blind' && label === 'E04' && value) {
      depth++;
      return take('<details class="blind-key"><summary>' + esc(value) + '</summary>');
    }
    if (kind === 'review' && label === 'E04' && depth > 0) return take('<ul id="blind-review"></ul>');
    if (kind === 'open' && value) {
      depth++;
      return take('<details><summary>' + esc(value) + '</summary>');
    }
    if (kind === 'close' && depth > 0) { depth--; return take('</details>'); }
    if (kind === 'references') return take('<!-- bibliography -->');
    if (kind === 'routes') {
      if (!value?.startsWith(label + '.')) throw Error('Wrong chapter for ' + value);
      return take(lessonRows(context.lessons, value, english, context.catalog));
    }
    if (kind === 'directory') return take(experimentIndex(context.lessons, english, context.catalog));
    if (kind === 'illustrations') return take('<!-- figures -->');
    if (!/^[\w-]+$/.test(value || '')) throw Error('Invalid directive ' + kind);
    if (kind === 'anchor') return take('<span class="anchor" id="' + value + '"></span>');
    if (kind === 'eq' && !pendingEquation) { pendingEquation = value; return ''; }
    if (kind === 'paper') {
      const n = label + '.' + ++figure;
      context.figures.set(value, n);
      return take(journalFigure(context, value, label, n));
    }
    if (kind === 'lab' || kind === 'figure' || kind === 'screen') {
      const caption = book.captions?.[value];
      if (!caption) throw Error('Missing caption ' + value);
      let body, style = '';
      if (kind === 'screen') {
        const file = (english ? 'en-' : 'zh-CN-') + value + '.png';
        const png = readFileSync(join(context.source, 'figures/desktop', file));
        style = ' class="desktop-figure"';
        body = '<img alt="' + esc(caption) + '" src="data:image/png;base64,' + png.toString('base64') + '">';
      } else {
        const path = kind === 'lab' ? 'templates/' + value + '.html.in' : 'figures/' + value + '.svg';
        body = read(join(folder, path));
      }
      const n = label + '.' + ++figure;
      context.figures.set(value, n);
      return take('<figure' + style + ' id="fig-' + value + '">' + body + '<figcaption><b>' + (english ? 'Figure ' : '图 ') + n +
        '</b>　' + esc(caption) + '</figcaption></figure>');
    }
    throw Error('Unknown or unbalanced directive ' + kind);
  }
  const lines = source.split('\n');
  const md = [];
  const snippets = context.catalog?.snippets.filter(s => s.chapter === id);
  let piece = 0;
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (line.startsWith('~~~') || line.startsWith('\x60\x60\x60')) {
      const start = i;
      while (++i < lines.length && !lines[i].startsWith(line.slice(0, 3))) {}
      if (i === lines.length) throw Error('Unclosed code fence');
      if (snippets?.length && line.slice(3) === 'python') {
        const code = lines.slice(start+1, i).join('\n') + '\n';
        md.push('', take(pythonExample(snippets[piece++], code, english)), '');
      } else md.push(...lines.slice(start, i+1));
      continue;
    }
    if (line.trim() === '$$') {
      const start = i;
      while (++i < lines.length && lines[i].trim() !== '$$') {}
      if (i === lines.length) throw Error('Unclosed formula on line ' + (start + 2));
      md.push('', display(lines.slice(start + 1, i).join('\n').trim()), '');
      continue;
    }
    const marker = line.trim().match(/^<!-- ([a-z]+)(?::(.+?))? -->$/);
    if (marker) { md.push('', command(marker[1], marker[2]), ''); continue; }
    const safe = line.replace(/\x60[^\x60]*\x60|\$([^$\n]+)\$|\[@([\w-]+)\]/g, (s, tex, citation) => {
      if (citation) return take(context.refs.cite(citation, label));
      if (!tex) return s;
      return take(formula(tex, false));
    });
    if (/\$/.test(safe.replace(/\x60[^\x60]*\x60/g, ''))) throw Error('Unpaired math delimiter at ' + (i+2) + ': ' + line);
    md.push(safe);
  }
  if (piece !== (snippets?.length || 0)) throw Error('Missing Python example');
  if (depth) throw Error('Unclosed details');
  if (pendingEquation) throw Error('Missing formula for ' + pendingEquation);
  return md.join('\n');
}

function render(chapter, context) {
  const fragments = [];
  const take = html => '\uE000' + (fragments.push(html) - 1) + '\uE001';
  const tree = markdown.parse(directives(chapter, context, take));
  let table = 0;
  let heading = 0;
  let example = 0;
  function rewrite(node) {
    if (node.type === 'link' && /\.md(?:#|$)/.test(node.url)) {
      const [path, anchor] = node.url.split('#');
      const section = context.files.get(resolve(dirname(chapter.file), path));
      if (!section) throw Error('Unknown chapter ' + path);
      node.url = '#' + (anchor || section);
    }
    if (node.type === 'image') throw Error('Use a local figure in place of an image URL');
    if (node.type === 'html') throw Error('Unrecognized Markdown or raw HTML: ' + node.value.slice(0,100));
    if (node.type === 'heading') {
      node.depth = Math.min(6, node.depth + 1);
      const first = node.children[0];
      const prefix = context.english ? 'Example' : '例题';
      const step = node.depth === 3 && first?.type === 'text' &&
        first.value.match(/^(E?\d+|[A-J])\.(\d+)\s/);
      if (step) {
        if (chapter.label !== step[1]) throw Error('Misplaced section ' + step[0]);
        node.data = { hProperties: { id: 'step-' + step[1] + '-' + step[2] } };
      } else if (first?.type === 'text' && first.value.startsWith(prefix + '　')) {
        const key = chapter.id + '-' + ++example;
        const number = chapter.label + '.' + example;
        context.examples.set(key, number);
        node.data = { hProperties: { id: 'ex-' + key, className: ['example-heading'] } };
        first.value = prefix + ' ' + number + '　' + first.value.slice(prefix.length + 1);
      } else {
        node.data = { hProperties: { id: chapter.id + '-s' + ++heading } };
      }
    }
    if (node.type === 'table') {
      const id = chapter.id + '-' + ++table;
      node.data = { hProperties: { id: 'table-' + id } };
      context.tables.set(id, chapter.label + '.' + table);
    }
    node.children?.forEach(rewrite);
  }
  rewrite(tree);
  return String(markdown.stringify(markdown.runSync(tree)))
    .replace(/<p>(\uE000\d+\uE001)<\/p>/g, '$1')
    .replace(/\uE000(\d+)\uE001/g, (_, i) => fragments[i])
    .replace(/<table id="table-([\w-]+)">([\s\S]*?)<\/table>/g, (_, key, inside) =>
      '<div class="table-wrap"><table id="table-' + key + '"><caption>' + (context.english ? 'Table ' : '表 ') +
      context.tables.get(key) + '</caption>' + inside + '</table></div>');
}

function build(source, book, english = false) {
  const folder = english ? join(source, 'en') : source;
  if (english) {
    const labels = JSON.parse(read(join(folder, 'book.json')));
    const parts = book.parts.map(part => {
      const title = labels.parts[part.chapters[0].id];
      if (!title) throw Error('Missing English part title ' + part.title);
      const chapters = part.chapters.map(c => c.id === 'welcome' ? { ...c, label: 'Preface' } : c);
      return { ...part, title, chapters };
    });
    if (Object.keys(book.captions).sort().join() !== Object.keys(labels.captions).sort().join())
      throw Error('Mismatched caption keys');
    book = { ...book, title: labels.title, subtitle: labels.subtitle, captions: labels.captions, parts };
  }
  const pages = book.parts.flatMap(part => part.chapters.map(c => {
    const file = resolve(folder, c.file);
    const [, title, body] = read(file).match(/^# (.+)\n([\s\S]*)$/) || [];
    if (!title) throw Error('Missing title in ' + file);
    return { ...c, title: title.trim(), file, body, part: part.title };
  }));
  const context = { files: new Map(pages.map(c => [c.file, c.id])), equations: new Map(),
    lessons, catalog,
    source, papers: book.papers ? JSON.parse(read(join(source, book.papers))) : {},
    book, folder, english, figures: new Map(), examples: new Map(), tables: new Map(),
    refs: bibliography(source, book.references, english) };
  const sections = [];
  for (const page of pages) {
    try {
      const html = render(page, context);
      const serial = /^\d+$/.test(page.label) ? (english ? 'Chapter ' + page.label : '第 ' + page.label + ' 章') : esc(page.label);
      sections.push('<section id="' + page.id + '"><h2><small>' + esc(page.part) + '　/　' + serial + '</small>' +
        esc(page.title) + '</h2>' + html + '</section>\n');
    } catch (e) {
      throw Error(basename(page.file) + ' ' + e.message);
    }
  }
  function reference(_, type, key) {
    const [map, display] = type === 'eq' ? [context.equations, '式'] :
      type === 'fig' ? [context.figures, '图'] : type === 'ex' ? [context.examples, '例题'] : [context.tables, '表'];
    if (!map.has(key)) throw Error('Unknown ' + type + ' ' + key);
    const words = { eq: 'Eq.', fig: 'Fig.', ex: 'Example', table: 'Table' };
    const text = english ? words[type] + ' ' + map.get(key) : display + '（' + map.get(key) + '）';
    return '<a href="#' + type + '-' + key + '">' + text + '</a>';
  }
  // Resolve forward references before a term like "dispersion" can match part of its identifier.
  let article = sections.map(section => {
    const linked = section.replace(/\[\[(eq|fig|table|ex):([\w-]+)\]\]/g, reference);
    return book.scripts?.includes('terms') ? annotateTerms(linked, english) : linked;
  }).join('');
  article = article.replace('<!-- bibliography -->', () => context.refs.list());
  article = article.replace('<!-- figures -->', () => figureIndex(context));
  return layout(source, book, pages, article, mathAssets(english), english);
}

const { values } = parseArgs({ options: { book: { type: 'string' }, out: { type: 'string' } } });
const bookPath = resolve(values.book || join(root, 'book.json'));
const source = dirname(bookPath);
const book = JSON.parse(read(bookPath));
const lessons = book.lessons ? JSON.parse(read(join(source, book.lessons))) : {};
const catalog = book.lessons ? scriptCatalog(source, lessons, values.book ? null : book) : null;
const books = new Map();
if (values.book) {
  // A standalone fixture has its own manifest and no translation.
  const output = resolve(values.out || join(source, 'index.html'));
  if (basename(output) !== 'index.html') throw Error('Output must be named index.html');
  const html = build(source, book);
  console.log(validate(html, book));
  books.set(output, html);
  if (catalog) books.set(join(dirname(output), 'script-index.json'), catalog.json);
} else {
  const output = resolve(values.out || source);
  if (basename(output).endsWith('.html')) throw Error('Use --out with a directory for both languages');
  const zh = build(source, book);
  const en = build(source, book, true);
  console.log(validatePair(zh, en, book));
  books.set(join(output, 'zh', 'index.html'), zh);
  books.set(join(output, 'en', 'index.html'), en);
  if (catalog) books.set(join(output, 'script-index.json'), catalog.json);
}
const staged = new Map();
try {
  for (const [output, html] of books) {
    mkdirSync(dirname(output), { recursive: true });
    const temp = output + '.' + process.pid + '.tmp';
    const fd = openSync(temp, 'wx');
    staged.set(temp, output);
    try {
      writeFileSync(fd, html);
    } finally {
      closeSync(fd);
    }
  }
  for (const [temp, output] of staged) {
    renameSync(temp, output);
    staged.delete(temp);
    console.log('Guide · ' + Buffer.byteLength(books.get(output)) + ' bytes · ' + output);
  }
} finally {
  for (const temp of staged.keys()) rmSync(temp, { force: true });
}
