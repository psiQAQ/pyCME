(() => {
  'use strict';
  const en = document.documentElement.lang === 'en';
  const data = JSON.parse(document.getElementById('data-windows').textContent);
  const input = document.getElementById('windowModes');
  const output = document.getElementById('windowCost');
  const rows = document.getElementById('windowRows');
  for (const {n, m, cpu_ms, cuda_ms} of data) {
    const row = rows.insertRow();
    const cell = row.insertCell();
    const button = document.createElement('button');
    button.type = 'button';
    button.textContent = n;
    button.onclick = () => {
      input.value = n;
      update();
    };
    cell.append(button);
    const printed = document.createElement('span');
    printed.className = 'print-only';
    printed.textContent = n;
    cell.append(printed);
    row.insertCell().textContent = m;
    for (const ms of [cpu_ms, ...cuda_ms]) row.insertCell().textContent = ms.toFixed(2);
  }
  function update() {
    const n = input.valueAsNumber;
    const selected = data.find(entry => entry.n === n);
    for (const [i, row] of Array.from(rows.rows).entries()) {
      const active = selected === data[i];
      row.classList.toggle('chosen', active);
      row.querySelector('button').setAttribute('aria-pressed', String(active));
    }
    const minimum = 2*n - 1;
    const valid = n > 0 && n % 2 === 1 && Number.isSafeInteger(2*n);
    input.setAttribute('aria-invalid', String(!valid));
    if (!valid) {
      output.textContent = en ? 'Enter a positive odd integer for a centered window.' : '居中窗口请填正奇数。';
      return;
    }
    const lower = 'N = ' + n + ', M ≥ ' + minimum + '. ';
    if (n > 32768) {
      input.setAttribute('aria-invalid', 'true');
      output.textContent = lower + (en
        ? 'This exceeds the project limit of 32,768 modes. Output memory can limit the window further.'
        : '超过工程上限 32,768 模。输出内存预算还会进一步限制窗口。');
      return;
    }
    if (!selected) {
      output.textContent = lower + (en
        ? 'No GPU kernel for this window. If the output fits, keep N on the CPU. Check convergence before changing N.'
        : '当前 GPU 没有这个窗口的内核。输出预算允许时，可保留 N 使用 CPU。改变 N 前请检验模式窗收敛。');
      return;
    }
    const {m, radices, cpu_ms, cuda_ms} = selected;
    const speed = (cpu_ms / cuda_ms[0]).toFixed(2);
    const share = (cuda_ms[2] / 32).toFixed(2);
    output.textContent = lower + 'M = ' + m + ' = ' + radices.join(' × ') + '. ' + (en
      ? 'Single trajectory, CPU time / GPU time = ' + speed + '×. GPU batch of 32, ' + share + ' ms per trajectory.'
      : '单条 CPU 耗时 / GPU 耗时为 ' + speed + ' 倍。GPU 一批 32 条，平均每条 ' + share + ' 毫秒。');
  }
  input.oninput = update;
  update();
})();
