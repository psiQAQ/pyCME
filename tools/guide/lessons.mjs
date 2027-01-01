/** The reader never calls a solver. A printed identifier works in the same way as a copied one. */
import { escapeHtml as esc } from './references.mjs';
import { scriptDirectory, scriptRows } from './scripts.mjs';

export function lessonRows(lessons, step, english, catalog) {
  const entries = lessons[step] || {};
  const scripts = scriptRows(catalog, step, english);
  if (!Object.keys(entries).length) {
    if (scripts) return scripts;
    throw Error('Unknown experiment step ' + step);
  }
  const menu = english ? 'Examples → Find a textbook example…' : '示例 → 查找教材示例…';
  const copy = english ? 'Copy ID' : '复制编号';
  const rows = Object.entries(entries).map(([id, names]) => {
    if (!/^[\w-]+$/.test(id) || names.length !== 2 || !names.every(x => x.trim()))
      throw Error('Invalid example in ' + step);
    const [title, other] = english ? [names[1], names[0]] : names;
    const path = (english ? 'Examples' : '示例') + (/^E\d\d-/.test(id) ? ' → ' + id.slice(0, 3) : '');
    return '<li id="run-' + id + '"><span><small>' + path + '</small><b>' + esc(title) +
      '</b><span lang="' + (english ? 'zh-CN' : 'en') + '">' + esc(other) + '</span></span>' +
      '<span><code>' + id + '</code> <button type="button" class="copy-id" aria-label="' +
      copy + ' ' + id + '">' + copy + '</button></span></li>';
  });
  return '<div class="lesson-rows" data-step="' + esc(step) + '"><div><b>pyCME</b>　' + menu +
    '</div><ul>' + rows.join('') + '</ul></div>' + scripts;
}

export function experimentIndex(lessons, english, catalog) {
  const items = Object.entries(lessons).filter(([,rows]) => Object.keys(rows).length).map(([step, rows]) => {
    const links = Object.entries(rows).map(([id, names]) =>
      '<a href="#run-' + id + '">' + esc(names[english ? 1 : 0]) + ' <code>' + id + '</code></a>');
    return '<li><b>' + esc(step) + '</b><div>' + links.join('') + '</div></li>';
  });
  return '<h4>' + (english ? 'Single runs in pyCME' : 'pyCME 单次仿真') + '</h4>' +
    '<ul class="lesson-index">' + items.join('') + '</ul>' + scriptDirectory(catalog, english);
}
