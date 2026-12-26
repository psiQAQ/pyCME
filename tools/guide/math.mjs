import { readFileSync } from 'node:fs';
import { createRequire } from 'node:module';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { escapeHtml as esc } from './references.mjs';

const require = createRequire(import.meta.url);
const root = fileURLToPath(new URL('../../examples/guide/', import.meta.url));
const read = path => readFileSync(path, 'utf8').replace(/\r\n/g, '\n');
const katex = require('katex');
const katexDir = dirname(require.resolve('katex'));

export function mathAssets(english) {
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
  const heading = english ? 'Mathematics and font licenses' : '数学排版与字体许可';
  return { css, notices: '<details class="licenses"><summary>' + heading + '</summary><h3>KaTeX ' +
    esc(katex.version) + '</h3><pre>' + esc(license) + '</pre><h3>KaTeX fonts</h3><pre>' + esc(fonts) + '</pre></details>' };
}

export function formula(tex, displayMode) {
  return katex.renderToString(tex, {
    displayMode, output: 'htmlAndMathml', throwOnError: true, trust: false,
    strict: 'error', maxSize: 30,
  });
}
