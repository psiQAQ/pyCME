import { readFileSync } from 'node:fs';
import { join } from 'node:path';

export function escapeHtml(value) {
  return String(value).replaceAll('&', '&amp;').replaceAll('<', '&lt;')
    .replaceAll('>', '&gt;').replaceAll('"', '&quot;');
}

function entry(ref) {
  const authors = ref.author.map(a => a.literal || [a.family, a.given].filter(Boolean).join(' '));
  const title = escapeHtml(ref.title);
  const name = escapeHtml(authors.length > 6 ? authors.slice(0, 3).join(', ') + ' et al.' : authors.join(', '));
  const url = ref.DOI ? 'https://doi.org/' + encodeURI(ref.DOI) : ref.URL;
  const linked = url ? '<a rel="noreferrer" href="' + escapeHtml(url) + '">' + title + '</a>' : title;
  const publication = [ref['container-title'] || ref.publisher || ref.genre, ref.volume, ref.page,
    ref.issued?.['date-parts']?.[0]?.[0]].filter(Boolean).map(escapeHtml).join(', ');
  return name + '. ' + linked + '. ' + publication +
    (ref.DOI ? ' · <span class="doi">DOI ' + escapeHtml(ref.DOI) + '</span>' : '');
}

export function bibliography(folder, files = [], english = false) {
  const records = new Map();
  const byId = new Map();
  for (const file of files) {
    for (const item of JSON.parse(readFileSync(join(folder, file), 'utf8'))) {
      if (!item.title || !item.author?.length || !/^[\w-]+$/.test(item.id) || byId.has(item.id))
        throw Error('Invalid or duplicate reference ' + item.id);
      const key = item.DOI?.toLowerCase() || item.URL || item.title.toLowerCase();
      if (!records.has(key)) records.set(key, { item, citations: [] });
      byId.set(item.id, records.get(key));
    }
  }
  let count = 0;
  function cite(key, page) {
    const record = byId.get(key);
    if (!record) throw Error('Unknown citation ' + key);
    record.index ??= ++count;
    const from = 'cite-' + record.index + '-' + (record.citations.length + 1);
    record.citations.push({ from, page });
    return '<a class="cite" id="' + from + '" href="#ref-' + record.item.id + '" title="' +
      escapeHtml(record.item.title) + '">[' + record.index + ']</a>';
  }
  function list() {
    const items = Array.from(records.values()).filter(r => r.index).sort((a,b) => a.index - b.index);
    return '<ol class="references">' + items.map(({ item, citations }) => {
      const back = citations.map(({ from, page }, i) => {
        const title = english ? 'Back to citation ' + (i + 1) : '返回第 ' + (i + 1) + ' 处引用';
        return '<a href="#' + from + '" title="' + title + '">' + escapeHtml(page) + '</a>';
      }).join(' ');
      return '<li id="ref-' + item.id + '">' + entry(item) +
        '<div>' + (english ? 'Cited in ' : '引用位置　') + back + '</div></li>';
    }).join('\n') + '</ol>';
  }
  return { cite, list, item: key => byId.get(key)?.item };
}
