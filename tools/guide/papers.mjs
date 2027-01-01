/** Embed the reviewed journal figures with their publication and licence in both standalone files. */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { escapeHtml as esc } from './references.mjs';

export function journalFigure(context, key, chapter, number) {
  const { source, english, papers, refs } = context;
  const record = papers[key];
  const paper = refs.item(record?.ref);
  const pdf = record?.sourceFormat === 'pdf';
  const doi = paper?.DOI || '';
  const article = 'https://www.nature.com/articles/' + doi.split('/')[1];
  const sourcePdf = pdf ? 'https://journals.aps.org/prx/pdf/' + doi : article + '.pdf';
  const licensePrefix = sourcePdf + '#page=';
  if (!paper || !record || record.license !== 'CC BY 4.0' ||
      ![record.authors, record.credit, record.zh, record.en].every(s => typeof s === 'string' && s.trim()) ||
      ![record.figure, record.page].every(n => Number.isInteger(n) && n > 0) ||
      !key.endsWith('-fig' + record.figure) ||
      !(pdf ? /^10\.1103\/PhysRevX\.\d+\.\d+$/.test(doi) :
        record.sourceFormat === undefined && /^10\.1038\/[\w-]+$/.test(doi)) ||
      !record.licensePage?.startsWith(licensePrefix) ||
      !/^[1-9]\d*$/.test(record.licensePage.slice(licensePrefix.length)) ||
      !['.png', '.jpg'].some(ext => record.file === key + ext)) {
    throw Error('Incomplete figure or permission record ' + key);
  }
  const image = readFileSync(join(source, 'figures', 'papers', record.file));
  const png = image.subarray(0,8).toString('hex') === '89504e470d0a1a0a';
  const jpg = image.subarray(0,3).toString('hex') === 'ffd8ff';
  if (!(record.file.endsWith('.png') ? png : jpg)) throw Error('Invalid journal image ' + key);
  const link = pdf ? sourcePdf + '#page=' + record.page : article + '/figures/' + record.figure;
  const year = paper.issued['date-parts'][0][0];
  const publication = [paper['container-title'], paper.volume, paper.page].join(', ') + ' (' + year + ')';
  const caption = english ? record.en : record.zh;
  const original = english ? 'Original Fig. ' + record.figure + ', p. ' : '原图 ' + record.figure + '，第 ';
  const note = pdf
    ? (english ? 'Complete figure rendered from the published PDF. All panels and labels retained.' :
      '从出版版 PDF 单独导出整幅图，保留全部分图和原标注。')
    : (english ? 'Unmodified. Enlarge the image to inspect the labels.' : '原图未改。点击可放大查看。');
  const title = esc(paper.title);
  const name = english ? 'Figure ' : '图 ';
  return '<figure class="journal-figure" id="fig-' + key + '">' +
    '<img tabindex="0" role="button" aria-haspopup="dialog" alt="' + esc(caption) +
    '" src="data:image/' + (png ? 'png' : 'jpeg') + ';base64,' + image.toString('base64') + '">' +
    '<figcaption><b>' + name + number + '</b>　' + esc(caption) +
    '<span class="credit">' + esc(record.authors) + '. <i>' + title + '</i>. ' + esc(publication) + ' ' +
    refs.cite(record.ref, chapter) + ' · <a href="' + esc(link) + '">' +
    original + record.page + (english ? '' : ' 页') + '</a> · <a href="https://doi.org/' + esc(paper.DOI) +
    '">DOI ' + esc(paper.DOI) + '</a> · <a href="' + esc(record.licensePage) + '">' + esc(record.credit) +
    '</a> · <a href="https://creativecommons.org/licenses/by/4.0/">CC BY 4.0</a> · ' + note +
    '</span></figcaption></figure>';
}

export function figureIndex(context) {
  const { figures, english, book, papers } = context;
  const rows = Array.from(figures, ([key, number]) => {
    const paper = papers[key];
    const title = paper ? paper[english ? 'en' : 'zh'] : book.captions[key];
    let source = english ? 'Textbook' : '教材自制';
    if (paper) {
      const work = context.refs.item(paper.ref);
      const first = work.author[0].family || work.author[0].literal;
      source = first + (english ? ' et al. ' : ' 等，') + work.issued['date-parts'][0][0] +
        (english ? ', Fig. ' : '，图 ') + paper.figure + ' · CC BY 4.0';
    }
    return '<li><a href="#fig-' + key + '"><b>' + number + '</b>　' + esc(title) +
      '</a> <small>' + esc(source) + '</small></li>';
  });
  for (const { id, figureIndex, caption } of context.catalog?.entries || []) {
    if (figureIndex) rows.push('<li><a href="#fig-result-' + id + '"><b>' +
      (english ? 'Reproduction' : '复算图') + ' · ' + id + '</b>　' + esc(caption[english ? 1 : 0]) + '</a></li>');
  }
  return '<ol class="figure-index">' + rows.join('') + '</ol>';
}
