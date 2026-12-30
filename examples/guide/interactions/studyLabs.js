// Illustrations of preparation and measurement protocols. No solver runs on page load.
(() => {
  const node=id=>document.getElementById(id);
  const read=id=>Number(node(id).value);
  const put=(id,s)=>{node(id).textContent=s;};
  const tr=document.documentElement.lang==='en'?(_,en)=>en:zh=>zh;
  const samples=(n,f)=>Array.from({length:n+1},(_,i)=>f(i/n));

  function tuning() {
    const recipe=node('tune-recipe').value;
    const stop=recipe==='fixed'?2:3.3;
    const target=recipe==='fixed'?12.42:7.45;
    const joint=a=>4.15*Math.exp(-3.09*a)+2.15*Math.exp(.196*a);
    const drive=a=>recipe==='joint'?joint(a):recipe==='fixed'?18.9:joint(7.45);
    const alpha=s=>target*Math.max(0,Math.min(1,(s-1)/.3));
    const power=s=>drive(alpha(s));
    node('tune-time').max=stop;
    const t=read('tune-time'), a=alpha(t);
    const phase=t<1?tr('制备','Prepare'):t<1.3?tr('扫描','Scan'):tr('保持','Hold');
    put('tune-clock',t.toFixed(3)+' µs');
    const timeTicks=stop===2?[0,.5,1,1.3,2]:[0,1,1.3,2.3,3.3];
    guideChart('tune-alpha',samples(stop*100,x=>alpha(stop*x)),'t (µs)','α',[0,stop],[0,14],
      {half:true,ticks:timeTicks,cursor:[t,a]});
    guideChart('tune-power',samples(stop*200,x=>power(stop*x)),'t (µs)','X',[0,stop],[0,20],
      {half:true,ticks:timeTicks,cursor:[t,power(t)]});
    const ref=recipe!=='joint';
    guideChart('tune-plane',samples(1300,x=>13*x<=target?drive(13*x):null),'α','X',[0,13],[0,20],
      {half:true,overlay:ref?samples(1300,x=>13*x<=7.45?joint(13*x):null):undefined,cursor:[a,power(t)]});
    guideChart('tune-zoom',samples(300,x=>power(1+x*.3)),'t (µs)','X',[1,1.3],[0,recipe==='fixed'?20:10],
      {half:true,ticks:[1,1.1,1.2,1.3],overlay:ref?samples(300,x=>joint(7.45*x)):undefined,
       cursor:t>=1&&t<=1.3?[t,power(t)]:undefined});
    put('tune-point',phase+'　α = '+a.toFixed(4)+'　X = '+power(t).toFixed(4)+
      '　'+tr('预定结束 ','End ')+stop+' µs');
  }

  const branch=JSON.parse(node('data-restart').textContent);
  function restart() {
    const index=read('restart-index'), n=index-branch.first;
    const kind=node('restart-kind').value;
    const log=v=>v===0?null:Math.log10(v);
    const value=v=>v===0?'0':v.toExponential(5);
    put('restart-frame',index+' · '+branch.times[n].toFixed(4)+' ns');
    guideChart('restart-delta',branch.full.map(log),tr('帧号','Sample'),'log₁₀ ε',[241,641],[-17,-7],
      {half:true,overlay:branch[kind].map(log),cursor:[index,log(branch.full[n])]});
    const compare=kind==='side'?tr('去泵 ','Side '):tr('重启 ','Restart ');
    put('restart-reading',tr('全场 ','Full ')+value(branch.full[n])+'　'+compare+value(branch[kind][n])+
        tr('　峰区 (h, h/2) = ','　Regions (h, h/2) = ')+branch.base[n]+', '+branch.fine[n]);
  }

  function pairs() {
    const a=[1,1,2,2,4,4,5,6], b=[1,2,1,2,4,1,6,5];
    const sorted=node('pairs-order').value==='sorted';
    if(sorted) b.sort((l,r)=>l-r);
    const k=read('pairs-limit');
    const table={'11':0,'10':0,'01':0,'00':0};
    for(const [i,v] of a.entries()) table[String(+(v<=k))+(+(b[i]<=k))]++;
    put('pairs-data','A = '+a.join(', ')+'　 B = '+b.join(', '));
    put('pairs-k',k);
    for(const [id,value] of Object.entries(table)) put('pairs-'+id,value);
    const bins=x=>Array.from({length:7},(_,j)=>x.filter(n=>n===j).length);
    const green='#14665f',brown='#a74521';
    const counts=[bins(a),bins(b)];
    const sum=(vec,j)=>vec.slice(0,j+1).reduce((v,w)=>v+w,0)/a.length;
    const cdf=counts.map(row=>row.map((v,j)=>sum(row,j)));
    for (const [id,frequency] of [['pairs-hist',true],['pairs-cdf',false]]) {
      const x=j=>40+44*j;
      const y=v=>146-(frequency?35:105)*v;
      let svg='<text x="18" y="19">'+(frequency?tr('条数','Count'):'F(k)')+'</text>';
      for(let j=0;j<=6;j++) svg+='<text x="'+x(j)+'" y="169" text-anchor="middle">'+j+'</text>';
      for(const n of frequency?[0,1,2,3]:[0,.5,1]) {
        svg+='<text x="28" text-anchor="end" y="'+(y(n)+5)+'">'+n+'</text>'+
          '<path d="M34 '+y(n)+'H330" stroke="#c4d4d5"/>';
      }
      svg+='<path d="M'+x(k)+' 30V146" stroke="#617389" stroke-dasharray="2 3"/>';
      for(const [i,color] of [green,brown].entries()) {
        if (frequency) {
          for(const [j,v] of counts[i].entries())
            svg+='<rect x="'+(x(j)-15+16*i)+'" y="'+y(v)+'" width="14" height="'+(146-y(v))+'" fill="'+color+'"/>';
        } else {
          let d='M40 146';
          for(const [j,v] of cdf[i].entries())d+='H'+x(j)+'V'+y(v);
          svg+='<path d="'+d+'H330" fill="none" stroke="'+color+'" stroke-width="2.4" stroke-dasharray="'+(i?'5 3':'none')+'"/>';
        }
      }
      node(id).innerHTML=svg;
    }
    const mark=sorted?tr('配对已打乱。','Pairs broken. '):'';
    put('pairs-answer',mark+'Fₐ = '+cdf[0][k]+'　Fᵦ = '+cdf[1][k]+'　B − A = '+(cdf[1][k]-cdf[0][k])+
        '　0→1: '+table['01']+'　1→0: '+table['10']);
  }

  const grid=JSON.parse(node('data-atlas').textContent).grid;
  function mapPath() {
    const independent=node('map-source').value==='jump';
    const target=read('map-drive'), delta=1.5525;
    const drives=Array.from(node('map-drive').options,o=>Number(o.value));
    const route=independent?[target]:drives.filter(x=>x<=target);
    const n=route.length;
    // A 1 ns sampling grid represents each prescribed switch without visible smoothing.
    const levels=(initial,levels)=>Array.from({length:201+1800*n},(_,i)=>
      i<200?initial:levels[Math.min(n-1,Math.floor((i-200)/1800))]);
    const end=(200+1800*n)/1000, begin=end-1.8;
    const opts={half:true,cut:begin,ticks:[.2,...route.map((_,i)=>2+1.8*i)]};
    guideChart('map-input',levels(6.3,route),'t (µs)','X',[0,end],[0,7],opts);
    guideChart('map-offset',levels(0,route.map(()=>delta)),'t (µs)','Δ',[0,end],[0,2],opts);
    const row=grid.find(p=>p.delta===delta && p.x===target);
    put('map-reading','t = '+begin.toFixed(1)+'–'+end.toFixed(1)+' µs　'+(independent?
        'K = '+row.peaks+'　E = '+row.energy_pj.toFixed(6)+' pJ　r = '+row.span.toExponential(4):
        tr('仅列控制量，未计算此路径的场','Controls only. No field computed for this route.')));
  }
  for (const id of ['map-source','map-drive']) node(id).addEventListener('input',mapPath);
  mapPath();
  for (const id of ['pairs-limit','pairs-order']) node(id).addEventListener('input',pairs);
  pairs();
  for (const id of ['restart-kind','restart-index']) node(id).addEventListener('input',restart);
  restart();
  for (const id of ['tune-recipe','tune-time']) node(id).addEventListener('input',tuning);
  tuning();
})();
