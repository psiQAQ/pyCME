/** Check generated pages before publishing the output. Also usable on an extracted ZIP. */
import { readFileSync, statSync } from 'node:fs';
import { join, resolve } from 'node:path';
import { Script } from 'node:vm';
import { fileURLToPath } from 'node:url';
import { createRequire } from 'node:module';
const { parse } = createRequire(import.meta.url)('parse5');

export function validate(html, book, signature = null) {
  const chapters = book.parts.flatMap(part => part.chapters.map(page => page.id));
  const expectedScripts = [...(book.datasets || []).map(name => 'data-' + name), ...(book.scripts || [])];
  const scripts = [];
  let formulas = 0, math = 0, annotations = 0, families = 0, fonts = 0;
  const ids = new Set();
  const links = new Set();
  const attrs = new Set(['src', 'poster', 'srcset', 'data', 'xlink:href', 'action']);
  const pages = [];
  const errors = [];
  let lang;
  const doc = parse(html, { onParseError: e => errors.push(e.code + ' line ' + e.startLine) });
  const visit = node => {
    const tag = node.tagName;
    if (tag) {
      const a = Object.fromEntries(node.attrs.map(attr => [attr.name, attr.value]));
      if (tag === 'html') {
        lang = a.lang;
        if (!['en', 'zh-CN'].includes(lang)) throw Error('Invalid book language');
        if (signature && signature.lang !== lang) throw Error('Wrong book language');
      }
      if ('id' in a) {
        if (!a.id || ids.has(a.id)) throw Error('Invalid or duplicate id ' + a.id);
        ids.add(a.id);
      }
      if (tag === 'section') pages.push(a.id);
      if (a.class === 'katex') formulas++;
      if (tag === 'math') math++;
      if (tag === 'annotation' && a.encoding === 'application/x-tex') {
        annotations++;
        // Only prose inside \text{…} differs between the two editions.
        const tex = node.childNodes.map(x => x.value).join('');
        signature?.formulas.push(tex.replace(/\\text\{[^{}]*\}/g, ''));
      }
      if (tag === 'script') {
        const body = node.childNodes.map(x => x.value).join('').trim();
        signature?.scripts.push(body);
        if (!a.id || !body) throw Error('Missing script or dataset ' + a.id);
        scripts.push(a.id);
        if (a.type === 'application/json') JSON.parse(body);
        else new Script(body, { filename: a.id + '.js' });
      }
      if (['iframe', 'object', 'embed', 'base'].includes(tag)) throw Error('Unexpected ' + tag);
      if (tag === 'style') {
        const css = node.childNodes.map(x => x.value).join('');
        families += (css.match(/@font-face\b/g) || []).length;
        fonts += (css.match(/url\(data:font\/woff2;base64,d09GM[g-v]/g) || []).length;
        if (/@import|url\(\s*(?!data:)/i.test(css)) throw Error('Non-embedded stylesheet resource');
      }
      for (const [name, url] of Object.entries(a)) {
        if (name === 'href' && url.startsWith('#')) links.add(url.slice(1));
        else if (name === 'href' && tag === 'a' && a.id === 'switch-language'
                 && url === (lang === 'en' ? '../zh/index.html' : '../en/index.html')) continue;
        else if (name === 'href' && tag === 'a' && /^https:\/\//.test(url)) continue;
        else if ((attrs.has(name) || name === 'href') && !/^data:image\//.test(url)) {
          throw Error('External or invalid ' + tag + ' resource ' + url.slice(0, 96));
        }
      }
    }
    node.childNodes?.forEach(visit);
  };
  visit(doc);
  if (errors.length) throw Error('Invalid markup ' + errors.slice(0, 5).join(', '));
  for (const id of [...(book.required || []), ...links]) if (!ids.has(id)) throw Error('Missing target #' + id);
  if (!pages.length || !pages.every((id, i) => id && id === chapters[i]) || pages.length !== chapters.length) {
    throw Error('Chapter list does not match book.json');
  }
  if (scripts.length !== expectedScripts.length || scripts.some((id, i) => id !== expectedScripts[i])) {
    throw Error('Unexpected scripts. Expected ' + expectedScripts.join(', '));
  }
  if (!families || fonts !== families) throw Error('Missing embedded math font');
  if (!ids.has('switch-language')) throw Error('Missing language switch');
  if (signature) {
    signature.ids = [...ids];
    signature.links = [...links].sort();
  }
  if (!formulas || math !== formulas || annotations !== formulas) throw Error('Incomplete KaTeX or MathML');
  if (/[\uE000\uE001]|class="katex-error"|(?:file:\/\/\/|[A-Za-z]:[\\/](?:Users|workspace)[\\/])|zotero:\/\/|\.scratch[\\/]/i.test(html)) {
    throw Error('Unresolved fragment, private link or invalid formula');
  }
  return { pages: pages.length, targets: ids.size, links: links.size, formulas, fonts };
}

export function validatePair(zh, en, book) {
  const left = { lang: 'zh-CN', formulas: [], scripts: [] };
  const right = { lang: 'en', formulas: [], scripts: [] };
  const results = [validate(zh, book, left), validate(en, book, right)];
  for (const field of ['ids', 'links', 'formulas', 'scripts']) {
    const a = left[field], b = right[field];
    const i = a.findIndex((item, i) => item !== b[i]);
    if (i !== -1 || a.length !== b.length) {
      const index = i === -1 ? a.length : i;
      throw Error('Bilingual ' + field + ' mismatch at ' + index + ': ' +
        String(a[index]).slice(0, 115) + ' / ' + String(b[index]).slice(0, 115));
    }
  }
  return results;
}

if (resolve(process.argv[1]) === fileURLToPath(import.meta.url)) {
  const path = process.argv[2];
  const manifest = process.argv[3] || new URL('../../examples/guide/book.json', import.meta.url);
  const book = JSON.parse(readFileSync(manifest, 'utf8'));
  if (statSync(path).isDirectory()) {
    const read = language => readFileSync(join(path, language, 'index.html'), 'utf8');
    console.log(validatePair(read('zh'), read('en'), book));
  } else console.log(validate(readFileSync(path, 'utf8'), book));
}
