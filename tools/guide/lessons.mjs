/** The reader never calls a solver. A printed identifier works in the same way as a copied one. */
import { escapeHtml as esc } from './references.mjs';

export function lessonRows(lessons, step, english) {
  const entries = lessons[step];
  if (!entries || !Object.keys(entries).length) throw Error('Unknown experiment step ' + step);
  const menu = english ? 'Examples → Find a textbook example…' : '示例 → 查找教材示例…';
  const copy = english ? 'Copy ID' : '复制编号';
  const rows = Object.entries(entries).map(([id, names]) => {
    if (!/^[\w-]+$/.test(id) || names.length !== 2 || !names.every(x => x.trim()))
      throw Error('Invalid example in ' + step);
    const [title, other] = english ? [names[1], names[0]] : names;
    const study = id.includes('-study-');
    const path = study ? (english ? 'Analysis → Case study' : '分析 → 案例研究') :
      (english ? 'Examples' : '示例') + (/^E\d\d-/.test(id) ? ' → ' + id.slice(0, 3) : '');
    return '<li id="run-' + id + '"><span><small>' + path + '</small><b>' + esc(title) +
      '</b><span lang="' + (english ? 'zh-CN' : 'en') + '">' + esc(other) + '</span></span>' +
      '<span><code>' + id + '</code> <button type="button" class="copy-id" aria-label="' +
      copy + ' ' + id + '">' + copy + '</button></span></li>';
  });
  return '<div class="lesson-rows" data-step="' + esc(step) + '"><div><b>pyCME</b>　' + menu +
    '</div><ul>' + rows.join('') + '</ul></div>';
}

export function experimentIndex(lessons, english) {
  const items = Object.entries(lessons).map(([step, rows]) => {
    const links = Object.entries(rows).map(([id, names]) =>
      '<a href="#run-' + id + '">' + esc(names[english ? 1 : 0]) + ' <code>' + id + '</code></a>');
    return '<li><b>' + esc(step) + '</b><div>' + links.join('') + '</div></li>';
  });
  return '<ul class="lesson-index">' + items.join('') + '</ul>';
}
