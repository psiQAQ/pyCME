/** Build a complete book without a web server or network access. Node 24. */
import { closeSync, mkdirSync, openSync, readFileSync, renameSync, rmSync, writeFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { basename, dirname, join, resolve } from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs } from 'node:util';

import { layout } from './layout.mjs';
import { validate } from './validate.mjs';
import { bibliography, escapeHtml as esc } from './references.mjs';

const require = createRequire(import.meta.url);
const root = fileURLToPath(new URL('../../examples/guide/', import.meta.url));
const read = path => readFileSync(path, 'utf8').replace(/\r\n/g, '\n');
const { unified } = require('unified');
const katex = require('katex');
const katexDir = dirname(require.resolve('katex'));
const markdown = unified().use(require('remark-parse').default).use(require('remark-gfm').default)
  .use(require('remark-rehype').default).use(require('rehype-stringify').default);

function mathAssets() {
  const families = new Set();
  const css = read(join(katexDir, 'katex.min.css')).replace(
    /src:url\((fonts\/(KaTeX_\w+)-\w+\.woff2)\)[^}]+/g, (_, path, name) => {
      families.add(name);
      const data = readFileSync(join(katexDir, path)).toString('base64');
      return 'src:url(data:font/woff2;base64,' + data + ') format("woff2")';
    });
  if (!families.size || /url\((?!data:)/.test(css)) throw Error('Incomplete offline math fonts');
  const license = read(join(katexDir, '..', 'LICENSE'));
  const fonts = 'Copyright (c) 2009-2010 Design Science, Inc.\nCopyright (c) 2014-2018 Khan Academy\n' +
    'Reserved Font Names: ' + [...families].join(', ') + '\n\n' + read(join(root, 'OFL-1.1.txt'));
  return { css, notices: '<details class="licenses"><summary>数学排版与字体许可</summary><h3>KaTeX ' +
    esc(katex.version) + '</h3><pre>' + esc(license) + '</pre><h3>KaTeX fonts</h3><pre>' + esc(fonts) + '</pre></details>' };
}

function formula(tex, displayMode) {
  return katex.renderToString(tex, {
    displayMode, output: 'htmlAndMathml', throwOnError: true, trust: false,
    strict: 'error', maxSize: 30,
  });
}

// Keep TeX out of Markdown emphasis, backslash escapes and GFM table delimiters.
// Fenced examples and inline code are always literal.

function directives(chapter, context, take) {
  const { id, label, file } = chapter;
  const { book, folder } = context;
  const source = chapter.body.replace(/^<!-- solutions -->$/gm, () =>
    read(join(folder, 'appendices', 'answers.md'))
  ).replace(/^<!-- experiment:(E0[1-5]) -->$/gm, (_, key) => {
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
      '<button type="button" class="copy" aria-label="复制公式 ' + n + ' 的 LaTeX">复制</button></div>');
  }
  function command(kind, value) {
    if (kind === 'open' && value) {
      depth++;
      return take('<details><summary>' + esc(value) + '</summary>');
    }
    if (kind === 'close' && depth > 0) { depth--; return take('</details>'); }
    if (kind === 'references') return take(context.refs.list());
    if (!/^[\w-]+$/.test(value || '')) throw Error('Invalid directive ' + kind);
    if (kind === 'anchor') return take('<span class="anchor" id="' + value + '"></span>');
    if (kind === 'eq' && !pendingEquation) { pendingEquation = value; return ''; }
    if (kind === 'lab' || kind === 'figure') {
      const caption = book.captions?.[value];
      if (!caption) throw Error('Missing caption ' + value);
      const path = kind === 'lab' ? 'templates/' + value + '.html.in' : 'figures/' + value + '.svg';
      const body = read(join(folder, path));
      const n = label + '.' + ++figure;
      context.figures.set(value, n);
      return take('<figure id="fig-' + value + '">' + body + '<figcaption><b>图 ' + n +
        '</b>　' + esc(caption) + '</figcaption></figure>');
    }
    throw Error('Unknown or unbalanced directive ' + kind);
  }
  const lines = source.split('\n');
  const md = [];
  for (let i = 0; i < lines.length; i++) {
    const line = lines[i];
    if (line.startsWith('~~~') || line.startsWith('\x60\x60\x60')) {
      md.push(line);
      while (++i < lines.length && !lines[i].startsWith(line.slice(0, 3))) md.push(lines[i]);
      if (i === lines.length) throw Error('Unclosed code fence');
      md.push(lines[i]);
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
      if (first?.type === 'text' && first.value.startsWith('例题　')) {
        const key = chapter.id + '-' + ++example;
        const number = chapter.label + '.' + example;
        context.examples.set(key, number);
        node.data = { hProperties: { id: 'ex-' + key, className: ['example-heading'] } };
        first.value = '例题 ' + number + '　' + first.value.slice(3);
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
      '<div class="table-wrap"><table id="table-' + key + '"><caption>表 ' +
      context.tables.get(key) + '</caption>' + inside + '</table></div>');
}

function build(bookPath, book) {
  const folder = dirname(bookPath);
  const pages = book.parts.flatMap(part => part.chapters.map(c => {
    const file = resolve(folder, c.file);
    const [, title, body] = read(file).match(/^# (.+)\n([\s\S]*)$/) || [];
    if (!title) throw Error('Missing title in ' + file);
    return { ...c, title: title.trim(), file, body, part: part.title };
  }));
  const context = { files: new Map(pages.map(c => [c.file, c.id])), equations: new Map(),
    book, folder, figures: new Map(), examples: new Map(), tables: new Map(), refs: bibliography(folder, book.references) };
  let article = '';
  for (const page of pages) {
    try {
      const html = render(page, context);
      article += '<section id="' + page.id + '"><h2><small>' + esc(page.part) + '　/　' + (/^\d+$/.test(page.label) ? '第 ' + page.label + ' 章' : esc(page.label)) + '</small>' +
        esc(page.title) + '</h2>' + html + '</section>\n';
    } catch (e) {
      throw Error(basename(page.file) + ' ' + e.message);
    }
  }
  article = article.replace(/\[\[(eq|fig|table|ex):([\w-]+)\]\]/g, (_, type, key) => {
    const [map, display] = type === 'eq' ? [context.equations, '式'] :
      type === 'fig' ? [context.figures, '图'] : type === 'ex' ? [context.examples, '例题'] : [context.tables, '表'];
    if (!map.has(key)) throw Error('Unknown ' + type + ' ' + key);
    return '<a href="#' + type + '-' + key + '">' + display + '（' + map.get(key) + '）</a>';
  });
  return layout(folder, book, pages, article, mathAssets());
}

const { values } = parseArgs({ options: { book: { type: 'string' }, out: { type: 'string' } } });
const bookPath = resolve(values.book || join(root, 'book.json'));
const output = resolve(values.out || join(dirname(bookPath), 'index.html'));
if (basename(output) !== 'index.html') throw Error('Output must be named index.html');
const book = JSON.parse(read(bookPath));
const html = build(bookPath, book);
console.log(validate(html, book));
mkdirSync(dirname(output), { recursive: true });
const temp = output + '.' + process.pid + '.tmp';
const fd = openSync(temp, 'wx');
try {
  try {
    writeFileSync(fd, html);
  } finally {
    closeSync(fd);
  }
  renameSync(temp, output);
} catch (error) {
  rmSync(temp, { force: true });
  throw error;
}
console.log('Guide · ' + Buffer.byteLength(html) + ' bytes · ' + output);
