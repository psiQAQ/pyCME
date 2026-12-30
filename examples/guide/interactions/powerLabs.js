// Instantaneous readouts in Chapters 27–29. No time integration is assumed.
(() => {
  const node = id => document.getElementById(id);
  const read = id => Number(node(id).value);
  const put = (id, text) => {node(id).textContent = text;};
  const tr = document.documentElement.lang === 'en' ? (_, en) => en : zh => zh;
  const ink = '#14665f', clay = '#a74521', grey = '#748a94';
  function draw(svg, tag, attrs, text) {
    const element = document.createElementNS('http://www.w3.org/2000/svg', tag);
    for (const [key,value] of Object.entries(attrs)) element.setAttribute(key, value);
    if (text !== undefined) element.textContent = text;
    svg.append(element);
  }
  function segment(svg, x1, y1, x2, y2, stroke, dash = 'none', width = 2) {
    draw(svg, 'line', {x1, y1, x2, y2, stroke, 'stroke-dasharray':dash, 'stroke-width':width});
  }
  function phasors(id, x, y) {
    const svg = node(id);
    svg.replaceChildren();
    segment(svg, 16, y, 322, y, grey, 'none', 1);
    segment(svg, x, 10, x, 167, grey, 'none', 1);
    draw(svg, 'text', {x:325, y:y+4}, 'Re');
    draw(svg, 'text', {x:x-8, y:19, 'text-anchor':'end'}, 'Im');
    draw(svg, 'text', {x:x-16, y:y+16}, '0');
    return svg;
  }
  function tails() {
    const w = read('tails-width'), p = w/32;
    const low = .27925143120849, high = 5.4415550950463;
    const flat = node('tails-flat').checked;
    function field(rho) {
      return flat ? [Math.sqrt(rho), 0] : [rho/2.55, (rho-5)*rho/2.55];
    }
    const [xl,yl] = field(low), [xh,yh] = field(high);
    const re = p*xl+(1-p)*xh, im = p*yl+(1-p)*yh;
    const svg = phasors('tails-field', 50, 105);
    const X = x => 50+88*x, Y = y => 105-88*y;
    segment(svg, 50, 105, X(xh), Y(yh), ink);
    segment(svg, 50, 105, X(xl), Y(yl), ink);
    segment(svg, X(xh), Y(yh), X(xl), Y(yl), clay, '5 4');
    draw(svg, 'text', {x:X(xh)+10, y:Y(yh)+2}, 'Uₕ');
    draw(svg, 'text', {x:X(xl)+7, y:Y(yl)+18}, 'Uₗ');
    for (const [x,y] of [[xh,yh],[xl,yl]]) draw(svg,'circle',{cx:X(x),cy:Y(y),r:3,fill:ink});
    draw(svg,'circle',{cx:X(re),cy:Y(im),r:4.5,fill:clay});
    put('tails-width-value',w.toFixed(2));
    guideChart('tails-pair',Array.from({length:1025},(_,j) => Math.abs(j-512)<16*w?low:high),
      'τ','|ψ₀|²',[-16,16],[0,6],{half:true,level:(low+high)/2});
    put('tails-mean','p = '+p.toFixed(5)+'　u₀ = '+re.toFixed(4)+' + '+im.toFixed(4)+'i　|u₀|² = '+(re*re+im*im).toFixed(5));
    const A = 2*low-5, radius = Math.hypot(A,Math.sqrt(1-low*low));
    const a = Math.sqrt((radius+A)/2), b = Math.sqrt((radius-A)/2);
    const tail = x => Math.exp(-a*x)*Math.cos(b*x);
    guideChart('tails-tail',Array.from({length:513},(_,j) => tail(j/32)),
      'x','exp(−ax) cos(bx)',[0,16],[-1,1],{cursor:[w,tail(w)]});
    put('tails-reading',tr('右前沿位置的线性投影','Projection at the right front')+' = '+tail(w).toFixed(5));
  }

  function avoided() {
    const j = read('gap-rate'), s = read('pair-shift');
    put('gap-value',j+' MHz');
    put('pair-shift-value',s.toFixed(2));
    const branch = Array.from({length:201},(_,i) => Math.hypot(2*i-200,j));
    const bare = Array.from({length:201},(_,i) => 2*i-200);
    guideChart('gap-branches',branch,'Δf (MHz)','f − f̄ (MHz)',[-400,400],[-240,240],
      {half:true, baseline:bare, mirror:true, overlay:branch.map(v => -v)});
    const gains = Array.from({length:12},(_,i) => {
      const m = i+1;
      const mismatch = 4-.025*m*m-2*1.2+(m===8?s/2:0);
      return -1+Math.sqrt(Math.max(0,1.2**2-mismatch**2));
    });
    guideChart('pair-growth',gains,'m','Gₘ',[1,12],[-1,.3],
      {half:true, bars:true, ticks:[1,4,7,8,9,12], level:0, cursor:[8,gains[7]]});
    const best = gains.indexOf(Math.max(...gains))+1;
    put('gap-reading',tr('最小分裂 ','Minimum gap ')+2*j+' MHz　G₈ = '+gains[7].toFixed(4)+'　'+
      tr('增益最大的一对 ','Largest gain at ')+'±'+best);
  }

  function budget() {
    const eta = read('flow-coupling'), side = read('flow-comb');
    const total = .8+side, re = 1-.8*eta, im = -.4*eta;
    const pump = re*re+im*im, comb = eta*eta*side;
    const loss = eta*(1-eta)*total, storage = eta*(1.6-total);
    put('flow-coupling-value',eta.toFixed(2));
    put('flow-comb-value',side.toFixed(2));
    const svg = phasors('flow-pump', 50, 45);
    const x = 50+222*re, y = 45-222*im;
    segment(svg, 50, 45, 272, 45, '#34465f', 'none', 3);
    segment(svg, 272, 45, x, y, clay, '6 3');
    segment(svg, 50, 45, x, y, ink, 'none', 3);
    draw(svg,'circle',{cx:x,cy:y,r:4,fill:ink});
    draw(svg,'text',{x:266,y:34},'1');
    draw(svg,'text',{x:x-9,y:y+22},'b₀');
    draw(svg,'text',{x:112,y:173},'b₀ = '+re.toFixed(2)+' − '+(-im).toFixed(2)+'i');
    const bars = node('flow-bars');
    bars.replaceChildren();
    const input = tr('入射','In'), released = tr('释放','Released');
    const transmission = tr('泵','Pump'), converted = tr('梳','Comb');
    const absorbed = tr('内损耗','Loss'), stored = tr('存入','Stored');
    const sources = [[input,1,'#34465f'],[released,Math.max(-storage,0),clay]];
    const sinks = [[transmission,pump,'#34465f'],[converted,comb,ink],
      [absorbed,loss,'#8c713c'],[stored,Math.max(storage,0),clay]];
    segment(bars, 208, 8, 208, 175, grey, '2 3', 1);
    let row = 20;
    for (const group of [sources,sinks]) {
      for (const [label,value,color] of group) {
        draw(bars,'text',{x:6,y:row+5},label);
        draw(bars,'rect',{x:82,y:row-6,width:126*value,height:12,fill:color});
        draw(bars,'text',{x:344,y:row+5,'text-anchor':'end'},value.toFixed(3));
        row += 26;
      }
      row += 10;
    }
    put('flow-reading',tr('腔内份额 ','Internal ')+(100*side/total).toFixed(2)+'%　'+
      tr('外效率 ','External ')+(100*comb).toFixed(2)+'%　'+tr('泵透射 ','Pump ')+(100*pump).toFixed(2)+'%\n'+
      'L = '+loss.toFixed(4)+'　D = '+storage.toFixed(4)+'　'+tr('收支和 ','Balance ')+(pump+comb+loss+storage).toFixed(4));
  }

  for (const [plot,inputs] of [[tails,['tails-width','tails-flat']],
      [avoided,['gap-rate','pair-shift']], [budget,['flow-coupling','flow-comb']]]) {
    for (const id of inputs) node(id).addEventListener('input',plot);
    plot();
  }
})();
