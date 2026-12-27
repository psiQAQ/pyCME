// A seed pairs two different initial fields. The two axes describe the same observation time.
(() => {
  const element = id => document.getElementById(id);
  const en = document.documentElement.lang === "en";
  const pairs = JSON.parse(element("data-seed-transitions").textContent);
  const counts = [...new Set(pairs.flatMap(([old, now]) => [old, now]))].sort((a,b) => a-b);
  const choice = element("pairCount");
  choice.innerHTML = counts.map(k => '<option value="'+k+'">'+k+'</option>').join("");
  const total = pairs.reduce((sum, [,,n]) => sum+n, 0);
  const matched = pairs.reduce((sum, [a,b,n]) => a === b ? sum+n : sum, 0);

  function showPairing() {
    const k = Number(choice.value);
    const from = new Map(), to = new Map();
    let before = 0, after = 0;
    for (const [a,b,n] of pairs) {
      if (a === k) { from.set(b, n); before += n; }
      if (b === k) { to.set(a, n); after += n; }
    }
    const same = from.get(k) || 0;
    const out = before - same, incoming = after - same;
    const scale = Math.max(...from.values(), ...to.values());
    const cell = n => '<td><span style="width:'+100*n/scale+'%"></span><b>'+n+'</b></td>';
    element("pairFlows").innerHTML = counts.map(j =>
      '<tr'+(j === k ? ' class="maximum"' : '')+'><th scope="row">'+j+'</th>'+
      cell(from.get(j) || 0)+cell(to.get(j) || 0)+'</tr>'
    ).join("");
    element("pairSummary").textContent = en
      ? 'At k = '+k+', '+same+' of '+before+' seeds kept this count. '+out+' left this group and '+
        incoming+' entered it, giving '+after+' in the new group. Across all counts, '+matched+
        ' of '+total+' seeds kept their count.'
      : '选定 k = '+k+'。原有 '+before+' 条，其中 '+same+' 条仍为该峰数。移出 '+out+
        ' 条，移入 '+incoming+' 条，新组共 '+after+' 条。全部 '+total+' 对中有 '+matched+' 对峰区数相同。';
  }
  choice.onchange = showPairing;
  showPairing();
})();
