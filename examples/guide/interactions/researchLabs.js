// Chapters 30–32. Paired clocks are aligned before comparing any counts.
(() => {
  const el = id => document.getElementById(id);
  const read = id => Number(el(id).value);
  const put = (id,value) => {el(id).textContent=value;};
  const tr = document.documentElement.lang === 'en' ? (_,en)=>en : zh=>zh;
  function bind(ids, update) {
    for (const id of ids) el(id).addEventListener('input', update);
    update();
  }

  function alternating() {
    const angle = read('odd-phase')*Math.PI/180;
    const x = .2*Math.cos(angle), y = .2*Math.sin(angle);
    const even = 1.04+2*x, odd = 1.04-2*x;
    put('odd-phase-value',read('odd-phase')+'°');
    guideChart('odd-pair',[1+x,1-x],'Δn','Re A, Im A',[0,1],[-.25,1.25],
      {half:true, ticks:[0,1], overlay:[y,-y]});
    const mode = el('odd-observer').value;
    const series = Array.from({length:23},(_,j) => {
      if (mode==='mean') return j%4===1 ? 1.04 : null;
      if (j%4===0) return even;
      return mode==='all' && j%4===2 ? odd : null;
    });
    guideChart('odd-series',series,'Δn','I',[0,11],[.5,1.5],
      {half:true, points:true, ticks:[0,2,4,6,8,10]});
    put('odd-reading',tr('逐圈强度 ','Successive intensities ')+even.toFixed(3)+' / '+odd.toFixed(3)+
      '　'+tr('场差的模 ','Field difference ')+Math.hypot(2*x,2*y).toFixed(3));
  }
  bind(['odd-phase','odd-observer'],alternating);

  const trials = JSON.parse(el('data-controlled').textContent).data;
  function separation(target) {
    const rows = trials.find(row => row.seed===read('apart-seed')).runs;
    const trial = rows.find(run => run.name===el('apart-method').value);
    const errors = trial.errors;
    const stride = (rows[0].frames-1)/(trial.frames-1);
    const first = errors.findIndex(v => v>1e-6);
    const max = errors.indexOf(Math.max(...errors));
    const equal = errors[max] === 0;
    const frame = el('apart-frame');
    frame.step = stride;
    const idx = target==='first' && first>=0 ? first : target==='max' ? max :
      target==='end' ? errors.length-1 : Math.round((read('apart-frame')-1)/stride);
    const j = idx*stride;
    frame.value = j+1;
    put('apart-frame-value',j+1);
    const scale = errors.map(x => x>0 ? Math.log10(x) : null);
    const reference = trial.counts.map((_,i) => rows[0].counts[i*stride]);
    const axes = {half:true,ticks:[1,161,321,481,641]};
    const message = equal ? tr('全部共同帧 ε = 0','ε = 0 at all shared frames') : '';
    guideChart('apart-error',scale,'j','log₁₀ ε',[1,641],[-20,0],
      {...axes,level:-6,message,cursor:equal ? null : [j+1,scale[idx]]});
    guideChart('apart-peaks',reference,'j','K',[1,641],[0,8],
      {...axes,overlay:trial.counts,cursor:[j+1,trial.counts[idx]]});
    el('apart-first').disabled = first<0;
    el('apart-max').disabled = equal;
    put('apart-reading','ε = '+errors[idx].toExponential(5)+'　K = '+reference[idx]+' / '+trial.counts[idx]+
      '　'+tr('峰区数不同的帧 ','Different counts ')+
      reference.filter((c,i) => c!==trial.counts[i]).length+' / '+trial.frames);
  }
  bind(['apart-frame','apart-seed','apart-method'],separation);
  for (const target of ['first','max','end']) {
    el('apart-'+target).addEventListener('click', () => separation(target));
  }

  const pairs = JSON.parse(el('data-scanrate').textContent).pairs;
  function scanrate() {
    const pair = pairs.find(row => row.seed===read('speed-seed'));
    const grid = el('speed-grid');
    grid.disabled = !pair.pilot;
    if (grid.disabled) grid.value='base';
    const [a,b] = [pair.A,pair.B].map(rows => rows.find(row => row.resolution===grid.value));
    const index = read('speed-frame'), elapsed = index/2;
    put('speed-elapsed',elapsed.toFixed(1)+' ns');
    const ramp = stop => Array.from({length:601},(_,ns) => ns>stop+400 ? null : Math.min(ns/stop,1));
    guideChart('speed-drives',ramp(a.stop_ns),'t (ns)',tr('进度','Progress'),[0,600],[0,1],
      {half:true, overlay:ramp(b.stop_ns),ticks:[0,150,300,450,600]});
    const height = Math.max(2, ...a.counts, ...b.counts);
    guideChart('speed-count',a.counts,'t − tₛ (ns)','K',[0,400],[0,height],
      {half:true, overlay:b.counts,cut:50,cursor:[elapsed,a.counts[index]]});
    const line = (label,row) => label+'　'+tr('启动后 ','from start ')+(elapsed+row.stop_ns).toFixed(3)+
      ' ns　K = '+row.counts[index]+'　'+tr('尾窗单峰帧 ','Single-region frames ')+
      row.counts.slice(100).filter(n => n===1).length+'/701';
    put('speed-reading',line('A',a)+'\n'+line('B',b));
  }
  bind(['speed-frame','speed-grid','speed-seed'],scanrate);

  // A strict inequality includes the left endpoint. See Appendix H.2–3.
  const lastMiss = pairs.filter(row => !row.pilot).map(row =>
    [row.A,row.B].map(runs => runs[0].counts.findLastIndex(k => k!==1)));
  const n = lastMiss.length;
  const totals = [0,1].map(k => Array.from({length:801}, (_,index) =>
    lastMiss.filter(entries => entries[k]<index).length));

  // Invert P(X >= hits) = 0.0125. Only the nine counts 0…8 are needed.
  const choose = [1];
  for (let i=1; i<=n; i++) choose.push(choose[i-1]*(n+1-i)/i);
  const lower = [0];
  for (let hits=1; hits<=n; hits++) {
    let left=0, right=1;
    for (let j=0; j<52; j++) {
      const p=(left+right)/2;
      let tail=0;
      for (let k=hits;k<=n;k++) tail+=choose[k]*p**k*(1-p)**(n-k);
      if (tail<.0125) left=p; else right=p;
    }
    lower.push((left+right)/2);
  }
  const upper = lower.map((_,k) => 1-lower[n-k]);
  function windowRates() {
    const i = read('rate-from'), start=i/2;
    const gain=lastMiss.filter(([a,b]) => a>=i && b<i).length;
    const loss=lastMiss.filter(([a,b]) => a<i && b>=i).length;
    const effect=(gain-loss)/n;
    const lo=lower[gain]-upper[loss], hi=upper[gain]-lower[loss];
    put('rate-start',start.toFixed(1)+' ns');
    guideChart('rate-curves',totals[0],'t (ns)',tr('命中数','Hits'),[0,400],[0,n],
      {half:true, overlay:totals[1], cursor:[start,totals[0][i]]});
    const axis = el('rate-interval');
    axis.replaceChildren();
    function add(tag,attrs,label) {
      const shape=document.createElementNS('http://www.w3.org/2000/svg',tag);
      for (const [key,value] of Object.entries(attrs)) shape.setAttribute(key,value);
      if (label!==undefined) shape.textContent=label;
      axis.append(shape);
    }
    const x = value => 175+138*value;
    add('text',{x:175,y:22,'text-anchor':'middle'},tr('B − A · 百分点','B − A · percentage points'));
    for (const value of [-1,-.5,0,.5,1]) {
      add('line',{x1:x(value),x2:x(value),y1:38,y2:146,stroke:value?'#dae3e2':'#799498'});
      add('text',{x:x(value),y:166,'text-anchor':'middle'},String(100*value));
    }
    add('line',{x1:x(lo),x2:x(hi),y1:91,y2:91,stroke:'#14665f','stroke-width':3});
    for (const edge of [lo,hi]) {
      add('line',{x1:x(edge),x2:x(edge),y1:83,y2:99,stroke:'#14665f','stroke-width':2});
    }
    add('circle',{cx:x(effect),cy:91,r:6,fill:'#a74521'});
    add('text',{x:x(effect),y:70,'text-anchor':'middle'},(effect*100).toFixed(1));
    put('rate-result','A = '+totals[0][i]+'/'+n+'　B = '+totals[1][i]+'/'+n+
      '　0 → 1: '+gain+'　1 → 0: '+loss+'\n'+tr('配对差 ','Paired difference ')+
      (100*effect).toFixed(1)+'　95% ['+(100*lo).toFixed(2)+', '+(100*hi).toFixed(2)+'] '+
      tr('个百分点','percentage points'));
  }
  bind(['rate-from'],windowRates);
  for (const [id,index] of [['default',100],['short',200],['last',800]]) {
    el('rate-'+id).addEventListener('click', () => {
      el('rate-from').value=index;
      windowRates();
    });
  }
})();
