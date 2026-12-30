// The embedded observations contain no reference labels or recommendations.
(() => {
  const tr=document.documentElement.lang==='en'?(_,en)=>en:zh=>zh;
  const points=JSON.parse(document.getElementById('data-points').textContent);
  const labels=['CW','SMI','UMI','UCS','SCS','?'];
  const cards=document.getElementById('point-cards');
  const review=document.getElementById('blind-review');

  function add(parent,tag,content) {
    const el=document.createElement(tag);
    if (content!==undefined) el.textContent=content;
    parent.appendChild(el);
    return el;
  }

  function panel(card,id,title) {
    const svg=document.createElementNS('http://www.w3.org/2000/svg','svg');
    svg.id=id;
    svg.setAttribute('role','img');
    svg.setAttribute('aria-label',title);
    card.appendChild(svg);
  }

  function trace(point,i) {
    const id='obs-'+i;
    const tag='ABCD'[i]+'　Δ = '+point.delta+'　X = '+point.x;
    const card=cards.children[i];
    card.className='box observation';

    const head=add(card,'div');
    head.className='line';
    add(head,'strong',tag);
    const labelBand=add(head,'label',tr('频谱显示范围 ','Spectral window '));
    const bandSelect=add(labelBand,'select');
    bandSelect.id=id+'-band';
    for (const reach of [64,32,256]) bandSelect.add(new Option('μ = −'+reach+' … +'+reach, String(reach)));
    const figures=add(card,'div');
    figures.className='twin';
    panel(figures,id+'-wave',tag+tr('　末帧强度','　Final intensity'));
    panel(figures,id+'-db',tag+tr('　光子数谱','　Photon spectrum'));
    panel(figures,id+'-energy',tag+tr('　腔内能量','　Intracavity energy'));
    panel(figures,id+'-regions',tag+tr('　峰区数','　Region count'));
    const peak=Math.max(...point.wave);
    guideChart(id+'-wave',[...point.wave,point.wave[0]],'θ / 2π','|u|²',[-.5,.5],[0,Math.ceil(peak*1.08)],
      {half:true,level:peak/2});
    function spectrum() {
      const n=Number(bandSelect.value);
      guideChart(id+'-db',point.db.slice(256-n,257+n),'μ','dB',[-n,n],[-120,0],{half:true,bars:true});
    }
    bandSelect.addEventListener('change',spectrum);
    spectrum();
    const lo=Math.floor(Math.min(...point.energy)-.5), hi=Math.ceil(Math.max(...point.energy)+.5);
    const ticks=[1650,1825,2000];
    guideChart(id+'-energy',point.energy,'t (ns)','E (pJ)',[1650,2000],[lo,hi],{half:true,ticks});
    const countMax=2*Math.ceil((Math.max(...point.counts)+1)/2);
    guideChart(id+'-regions',point.counts,'t (ns)','K',[1650,2000],[0,countMax],{half:true,ticks});
    const band=point.span>1e-12?point.periodicity.toFixed(6):tr('未分辨','unresolved');
    add(card,'p','E = '+point.energy.at(-1).toFixed(6)+' pJ　K = '+point.counts.at(-1)+
      '　r = '+point.span.toFixed(6)+'　R₃ = '+band+'　C = '+point.contrast.toFixed(3)+
      '　Bᵣₘₛ = '+(point.bandwidth/1000).toFixed(3)+' THz　ηₛ = '+point.side.toFixed(4)+
      '　H = '+(point.counts.at(-1)>=2?point.comb.toFixed(4):'—')).className='point-metrics';
    const input=add(card,'div');
    input.className='point-choice';
    const label=add(input,'label',tr('判断 ','Decision ')+tag[0]+' ');
    const choice=add(label,'select');
    choice.id=id+'-choice';
    choice.add(new Option(tr('待判断','Pending'),''));
    for (const s of labels) choice.add(new Option(s,s));
    const noteLabel=add(input,'label',tr('理由 ','Evidence ')+tag[0]+' ');
    const reason=add(noteLabel,'textarea');
    reason.rows=2;
    reason.id=id+'-note';
    reason.placeholder=tr('写下波形、谱线和末段能量的证据','Waveform, spectrum and energy evidence');
    const response=add(review,'li');
    const backlink=add(response,'a',tag);
    backlink.href='#obs-card-'+i;
    const reading=add(response,'span');
    function update() {
      reading.textContent='　'+(choice.value||tr('未记录','No reading'))+'　'+reason.value;
    }
    update();
    choice.addEventListener('change',update);
    reason.addEventListener('input',update);
  }

  points.forEach(trace);
})();
