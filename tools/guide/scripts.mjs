/** Package external Python examples as data. Building and reading the book never run them. */
import { readFileSync } from 'node:fs';
import { join } from 'node:path';
import { escapeHtml as esc } from './references.mjs';

const pair = value => Array.isArray(value) && value.length === 2 &&
  value.every(text => typeof text === 'string' && text.trim());
const utf8 = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true });

function readPlot(source, path) {
  const bytes = readFileSync(join(source, path));
  const svg = utf8.decode(bytes).trim();
  // Plots are self-contained SVG images. Local fragment references can name axes or gradients.
  if (!/^(?:<\?xml[^>]*>\s*)?<svg\b[^>]*\bxmlns=["']http:\/\/www\.w3\.org\/2000\/svg["'][\s\S]*<\/svg>$/.test(svg) ||
      /<!DOCTYPE|<!ENTITY|<\?xml-stylesheet|<(?:script|foreignObject)\b|\son\w+\s*=|@import/i.test(svg) ||
      /\bhref\s*=\s*["'](?!#)|url\((?!\s*["']?#)/i.test(svg)) {
    throw Error('Invalid or non-embedded reproduction plot ' + path);
  }
  return bytes.toString('base64');
}

// Keep explicit UTF-8 chapter paths so agents can read a section without
// downloading the embedded figures, scripts and equations in the HTML book.
function chapterIndex(source, book) {
  return book.parts.flatMap(part => part.chapters.map(({ id, label, file }) => {
    const files = {};
    const title = [];
    for (const [lang, prefix] of [['zh-CN', ''], ['en', 'en/']]) {
      const text = utf8.decode(readFileSync(join(source, prefix + file)));
      title.push(text.split('\n')[0].replace(/^# /, '').trim());
      const paths = [file];
      if (text.includes('<!-- experiment:' + id + ' -->')) paths.push(file.replace(/\.md$/, '-lab.md'));
      if (text.includes('<!-- solutions -->')) paths.push('appendices/answers.md');
      files[lang] = paths.map(path => 'examples/guide/' + prefix + path);
    }
    return { id, label, title, anchor: '#' + id, files };
  }));
}

// Record the literal teaching code alongside the chapter, including examples
// inside a lab or an appendix. The two language editions share the same code.
function chapterSnippets(source, chapters) {
  return chapters.flatMap(({ id, files }) => {
    const snips = [];
    for (const file of files['zh-CN']) {
      const path = file.slice('examples/guide/'.length);
      const body = utf8.decode(readFileSync(join(source, path))).replaceAll('\r\n', '\n');
      for (const [, , code] of body.matchAll(/^(\x60{3}|~{3})python\n([\s\S]*?)^\1$/gm)) {
        const key = 'snippet-' + id + '-' + (snips.length + 1);
        snips.push({ chapter: id, file: key + '.py', anchor: '#' + key, source: code });
      }
    }
    return snips;
  });
}

export function pythonExample(entry, code, english) {
  if (!entry || entry.source !== code) throw Error('Python example does not match chapter index');
  const id = entry.anchor.slice(1);
  return '<div class="script-heading"><code id="' + id + '">' + entry.file + '</code>' +
    download(entry.file, Buffer.from(code).toString('base64'), english ? 'Download .py' : '导出 .py', id) +
    '</div><pre tabindex="0"><code class="script-source">' +
    esc(code).replaceAll('[[', '&#91;&#91;') + '</code></pre>';
}

export function scriptCatalog(source, lessons, book) {
  const catalog = JSON.parse(readFileSync(join(source, 'scripts/catalog.json'), 'utf8'));
  if (catalog.version !== 1 || !pair(catalog.environment) || !Array.isArray(catalog.scripts))
    throw Error('Invalid script catalog');
  const examples = Object.entries(lessons).flatMap(([step, group]) =>
    Object.entries(group).map(([id, title]) => ({
      id, step, title, anchor: '#run-' + id,
      ...(/^E\d\d-/.test(id) ? { preset: id } : { path: 'examples/' + id + '.json' }),
    })));
  const ids = new Set(examples.map(entry => entry.id));
  const entries = [];
  const scripts = [];
  for (const entry of catalog.scripts) {
    const { id, step, file, title, purpose, outputs, args = [], figure, caption, table } = entry;
    const { full = true, figureIndex = Boolean(figure), fields, trace } = entry;
    if (typeof id !== 'string' || !/^[\w-]+$/.test(id) || ids.has(id) ||
        typeof step !== 'string' || !/^(?:E?\d+|[A-J])\.\d+$/.test(step) ||
        typeof file !== 'string' || !/^\w[\w-]*\.py$/.test(file) ||
        ![title, purpose, outputs].every(pair) || !Array.isArray(args) ||
        typeof full !== 'boolean' || typeof figureIndex !== 'boolean' || (figureIndex && !figure) ||
        !args.every(s => typeof s === 'string' && /^[\w.,+=/-]+$/.test(s)) ||
        (fields !== undefined && (!table || fields === table)) ||
        (trace !== undefined && (!table || trace === table || trace === fields)) ||
        [table, fields, trace].some(path => path !== undefined &&
          !/^data\/reproduction\/[a-z0-9][a-z0-9_-]*\.csv$/.test(path)) ||
        (figure === undefined ? caption !== undefined :
          !/^figures\/reproduction\/[a-z0-9][a-z0-9_-]*\.svg$/.test(figure) || !pair(caption)))
      throw Error('Invalid or duplicate Python script entry ' + id);
    ids.add(id);
    const bytes = readFileSync(join(source, 'scripts', file));
    const text = utf8.decode(bytes);
    if (!text.trim() || text.includes('\0')) throw Error('Invalid Python source ' + file);
    const csv = path => {
      if (!path) return;
      const data = readFileSync(join(source, path));
      const rows = utf8.decode(data);
      if (!rows.trim() || rows.includes('\0')) throw Error('Invalid CSV data ' + path);
      return data.toString('base64');
    };
    entries.push({ ...entry, args, full, figureIndex, text, encoded: bytes.toString('base64'),
      csv: csv(table), fieldData: csv(fields), traceData: csv(trace),
      plot: figure && readPlot(source, figure) });
    scripts.push({ id, step, title, purpose, anchor: '#script-' + id,
      path: 'examples/guide/scripts/' + file, args, full, outputs, figureIndex,
      ...(table ? { table: 'examples/guide/' + table } : {}),
      ...(fields ? { fields: 'examples/guide/' + fields } : {}),
      ...(trace ? { trace: 'examples/guide/' + trace } : {}),
      ...(figure ? { figure: 'examples/guide/' + figure, caption } : {}) });
  }
  const chapters = book ? chapterIndex(source, book) : [];
  if (book) {
    for (const row of [...scripts, ...examples]) {
      const chapter = chapters.find(ch => ch.label === row.step.split('.')[0]);
      if (!chapter) throw Error('Missing chapter for ' + row.id);
      row.chapter = chapter.id;
      row.section = '#step-' + row.step.replace('.', '-');
    }
  }
  const snippets = chapterSnippets(source, chapters);
  const index = {
    format: 'pycme-guide-scripts', version: 1, path_base: 'repository-root',
    languages: ['zh-CN', 'en'], environment: catalog.environment,
    guides: { 'zh-CN': 'examples/guide/zh/index.html', en: 'examples/guide/en/index.html' },
    chapters, scripts, examples, snippets,
  };
  return { entries, snippets, environment: catalog.environment, json: JSON.stringify(index, null, 2) + '\n' };
}

function download(file, data, label, heading) {
  const type = { py: 'text/x-python', csv: 'text/csv', json: 'application/json' }[file.split('.').at(-1)];
  return '<a class="script-download" aria-describedby="' + heading + '" download="' + file + '" href="data:' + type +
    ';charset=utf-8;base64,' + data + '">' + label + '</a>';
}

export function scriptRows(catalog, step, english) {
  const lang = english ? 1 : 0;
  return catalog.entries.filter(entry => entry.step === step).map(entry => {
    const { id, title, purpose, file, text, encoded, args, outputs, plot, caption, table, csv } = entry;
    const command = esc([file, ...args].join(' '));
    const tableLabel = entry.trace ? ['试验 CSV', 'Trials CSV'] : ['数据 CSV', 'Data CSV'];
    const extension = english
      ? 'The default run uses selected points. Add <code>--full</code> for more points or controls. '
      : '默认计算代表点。在命令末尾加上 <code>--full</code> 可增加采样点或对照组。';
    // HTML normalizes line endings. The download keeps the file's original bytes.
    // Protect Python literals that resemble book references from reference expansion.
    const code = esc(text).replaceAll('[[', '&#91;&#91;');
    const image = plot ? '<figure class="reproduction-figure" id="fig-result-' + id + '">' +
      '<img src="data:image/svg+xml;base64,' + plot + '" alt="' + esc(caption[lang]) + '">' +
      '<figcaption><b>' + (english ? 'Reproduction' : '复算图') + ' · ' + id + '</b>　' +
      esc(caption[lang]) + '</figcaption></figure>' : '';
    return '<div class="script-example" data-step="' + step + '"><div class="script-heading">' +
      '<h4 id="script-' + id + '"><small>Python · ' + id + ' · ' + file + '</small> ' +
      esc(title[lang]) + ' <span lang="' + (english ? 'zh-CN' : 'en') + '">' + esc(title[1-lang]) + '</span></h4>' +
      download(file, encoded, english ? 'Download .py' : '导出 .py', 'script-' + id) +
      (table ? download(table.split('/').at(-1), csv, tableLabel[lang], 'script-' + id) : '') +
      (entry.fields ? download(entry.fields.split('/').at(-1), entry.fieldData,
        english ? 'Complex fields CSV' : '复场 CSV', 'script-' + id) : '') +
      (entry.trace ? download(entry.trace.split('/').at(-1), entry.traceData,
        english ? 'All frames CSV' : '逐帧 CSV', 'script-' + id) : '') +
      '</div>' +
      '<p>' + esc(purpose[lang]) + '</p>' +
      '<details class="script-run"><summary>' + (english ? 'Environment and commands' : '运行环境与命令') +
      '</summary><p>' + esc(catalog.environment[lang]) + '</p><p>' + (english
        ? 'Save the file in the project root beside pyproject.toml. Open a terminal there and run the command for your system. Downloading the file does not run it.'
        : '将文件保存到项目根目录，与 pyproject.toml 放在一起。在该目录打开终端，按系统选择下面的一条命令。导出时不会执行代码。') +
      '</p><b>Windows PowerShell</b><pre><code>.\\.venv\\Scripts\\python.exe .\\' + command +
      '</code></pre><b>macOS / Linux</b><pre><code>./.venv/bin/python ./' + command +
      '</code></pre><p>' + (entry.full ? extension : '') + esc(outputs[lang]) + '</p></details>' +
      '<details class="script-code"><summary>' + (english ? 'View full source' : '查看完整源码') +
      '</summary><pre tabindex="0" aria-label="' + file + '"><code class="script-source">' + code +
      '</code></pre></details></div>' + image;
  }).join('');
}

export function scriptDirectory(catalog, english) {
  const rows = catalog.entries.map(({ id, step, title, file }) =>
    '<li><b>' + step + '</b><div><a href="#script-' + id + '">' + esc(title[english ? 1 : 0]) +
    ' <code>' + id + '</code></a><code>' + file + '</code></div></li>');
  return '<h4 id="script-index">' + (english ? 'Python examples and literature comparisons' : 'Python 示例与文献对照脚本') +
    '</h4><p>' + (english
      ? 'Open an entry to read or download the Python source. For an agent, the JSON index lists chapter sources, script paths, arguments, data files and example IDs. All paths start at the repository root.'
      : '点选条目可阅读或导出 Python 源码。供 Agent 使用的 JSON 索引列出章节源文件、脚本路径、运行参数、数据文件和示例编号。所有路径均相对仓库根目录。') +
    '</p>' + download('script-index.json', Buffer.from(catalog.json).toString('base64'),
      english ? 'Download script-index.json' : '导出 script-index.json', 'script-index') +
    '<ul class="lesson-index">' + rows.join('') + '</ul>';
}
