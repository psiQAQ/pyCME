import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { termDefinitions } from './terms.mjs';
import { escapeHtml as esc } from './references.mjs';

const read = path => readFileSync(path, 'utf8').replace(/\r\n/g, '\n').trim();

export function layout(root, book, pages, article, assets, english) {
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
    // The two historical datasets store the GPU name at different depths.
    // Keep the original measurement records intact and publish the series in the book.
    const metadata = name === 'atlas' ? data.device : data;
    if (typeof metadata?.device === 'string') {
      metadata.device = metadata.device.replace(/^NVIDIA GeForce RTX (\d{2})\d{2}\b.*$/,
        'NVIDIA GeForce RTX $1 series');
    }
    return '<script type="application/json" id="data-' + name + '">' +
      JSON.stringify(data).replace(/</g, '\\u003c') + '</script>';
  });
  const scripts = (book.scripts || []).map(name => {
    const js = read(join(root, 'interactions', name + '.js'));
    if (/<\/script/i.test(js)) throw Error('Script end tag in ' + name);
    return '<script id="' + name + '">\n' + js + '\n</script>';
  });
  const fields = {
    ...(english ? {
      lang: 'en', alternate: 'zh', otherLang: 'zh-CN', otherName: '简体中文',
      skip: 'Skip to text', menu: 'Contents', expand: 'Full book', print: 'Print',
      search: 'Search the book', hint: 'Equations, terms, authors', chapters: 'Chapters',
      scale: 'Original size', close: 'Close',
    } : {
      lang: 'zh-CN', alternate: 'en', otherLang: 'en', otherName: 'English',
      skip: '跳到正文', menu: '目录与搜索', expand: '展开全书', print: '打印整书',
      search: '搜索教材', hint: '章节、公式、术语、作者', chapters: '章节',
      scale: '原始尺寸', close: '关闭',
    }),
    title: esc(book.title || 'pyCME'), subtitle: esc(book.subtitle || ''),
    styles: styles.join('\n').replace('{{runningTitle}}',
      english ? 'Coupled-mode theory and numerical experiments' : '耦合模方程理论与数值实验'),
    nav: listing(false), toc: listing(true), article, notices: assets.notices, scripts: [book.scripts?.includes('terms') ? termDefinitions(english) : '', ...datasets, ...scripts].join('\n'),
  };
  const template = new URL('../../examples/guide/templates/layout.html.in', import.meta.url);
  return read(template).replace(/\{\{(\w+)\}\}/g, (_, key) => {
    if (!Object.hasOwn(fields, key)) throw Error('Unknown layout field ' + key);
    return fields[key];
  }) + '\n';
}
