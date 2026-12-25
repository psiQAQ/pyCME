import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { escapeHtml as esc } from './references.mjs';

const read = path => readFileSync(path, 'utf8').replace(/\r\n/g, '\n').trim();

export function layout(root, book, pages, article, assets) {
  const titles = new Map(pages.map(page => [page.id, page.title]));
  function listing(print) {
    return book.parts.map(part => {
      const heading = print ? 'b' : 'h2';
      const links = part.chapters.map(({ id, label }) =>
        '<a href="#' + id + '"><span>' + esc(label) + '</span> ' + esc(titles.get(id)) + '</a>'
      ).join('\n');
      return '<div class="toc-part"><' + heading + '>' + esc(part.title) + '</' + heading + '>\n' + links + '</div>';
    }).join('\n');
  }
  const styles = [assets.css, ...(book.styles || []).map(name => read(join(root, 'styles', name + '.css')))];
  const datasets = (book.datasets || []).map(name => {
    const data = JSON.parse(read(join(root, 'data', name + '.json')));
    return '<script type="application/json" id="data-' + name + '">' +
      JSON.stringify(data).replace(/</g, '\\u003c') + '</script>';
  });
  const scripts = (book.scripts || []).map(name => {
    const js = read(join(root, 'interactions', name + '.js'));
    if (/<\/script/i.test(js)) throw Error('Script end tag in ' + name);
    return '<script id="' + name + '">\n' + js + '\n</script>';
  });
  const fields = {
    title: esc(book.title || 'pyCME'), subtitle: esc(book.subtitle || ''), styles: styles.join('\n'),
    nav: listing(false), toc: listing(true), article, notices: assets.notices, scripts: [...datasets, ...scripts].join('\n'),
  };
  const template = new URL('../../examples/guide/templates/layout.html.in', import.meta.url);
  return read(template).replace(/\{\{(\w+)\}\}/g, (_, key) => {
    if (!Object.hasOwn(fields, key)) throw Error('Unknown layout field ' + key);
    return fields[key];
  }) + '\n';
}
