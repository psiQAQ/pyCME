// When the reader rotates the screen, keep the current trace and reposition its axes.
const narrowCharts = window.matchMedia('(max-width: 650px)');
const widePlots = new Map();
narrowCharts.addEventListener('change', () => {
  for (const draw of widePlots.values()) draw();
});

// Equally spaced samples. A null value cuts the line at an unresolved reading.
function guideChart(id, values, xLabel, yLabel, xRange, yRange, options = {}) {
  const svg = document.getElementById(id);
  const ink = '#14665f', clay = '#a74521';
  if (!options.half) widePlots.set(id, () => guideChart(id, values, xLabel, yLabel, xRange, yRange, options));
  const small = narrowCharts.matches || options.half;
  const width = small ? 350 : 600;
  const left = 50, right = width - 22;
  const top = 30, bottom = 146;
  const [x0, x1] = xRange;
  const [y0, y1] = yRange;
  const x = v => left + (v-x0)*(right-left)/(x1-x0);
  const y = v => bottom - (v-y0)*(bottom-top)/(y1-y0);
  svg.setAttribute('viewBox', '0 0 ' + width + ' 182');
  svg.replaceChildren();
  function add(tag, attributes, label) {
    const node = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
    if (label !== undefined) node.textContent = label;
    svg.append(node);
  }
  function line(x1, y1, x2, y2, stroke, dash = 'none') {
    add('line', { x1, x2, y1, y2, stroke, 'stroke-dasharray': dash });
  }
  function label(x, y, anchor, text) {
    add('text', { x, y, 'text-anchor': anchor }, text);
  }
  label(left, 19, 'start', yLabel);
  label(right, 19, 'end', xLabel);
  for (const f of [0, .5, 1]) {
    const v = y0+(y1-y0)*f;
    label(left-7, y(v)+5, 'end', +v.toFixed(3));
    line(left, y(v), right, y(v), f ? '#dce6e6' : '#829a9d');
  }
  for (const v of options.ticks || [0, .25, .5, .75, 1].map(f => x0+(x1-x0)*f)) {
    line(x(v), bottom, x(v), bottom+4, '#829a9d');
    label(x(v), bottom+20, 'middle', +v.toFixed(2));
  }
  if (options.cut !== undefined) line(x(options.cut), top, x(options.cut), bottom, clay, '3 3');
  if (options.level !== undefined) line(left, y(options.level), right, y(options.level), clay, '4 4');
  function series(values, color, dash, points = false) {
    let path = '', pen = 'M';
    for (const [i, value] of values.entries()) {
      if (value === null) {
        pen = 'M';
        continue;
      }
      const position = x(x0+(x1-x0)*i/(values.length-1)).toFixed(2);
      if (points) {
        if (options.stems) line(position, y(0), position, y(value), color);
        add('circle', {cx: position, cy: y(value), r: 3.5, fill: color});
      } else if (options.bars) {
        path += 'M' + position + ' ' + bottom + 'V' + y(value).toFixed(2);
      } else {
        path += pen + position + ' ' + y(value).toFixed(2);
        pen = 'L';
      }
    }
    if (path) add('path', { d: path, fill: 'none', stroke: color, 'stroke-width': options.bars ? 1.4 : 1.85,
      'stroke-dasharray': dash });
  }
  if (options.baseline) {
    series(options.baseline, '#95a3a9', '3 4');
    if (options.mirror) series(options.baseline.map(value => -value), '#95a3a9', '3 4');
  }
  series(values, options.color || ink, 'none', options.points);
  if (options.overlay) series(options.overlay, clay, '5 3');
  if (options.message) label((left+right)/2, bottom-27, 'middle', options.message);
  if (options.cursor) {
    const [time, value] = options.cursor;
    line(x(time), top, x(time), bottom, clay);
    if (value !== null) add('circle', { cx: x(time), cy: y(value), r: 4, fill: clay });
  }
}
