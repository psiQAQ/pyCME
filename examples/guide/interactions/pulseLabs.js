// Known signals for the stability, position and recoil exercises.
(() => {
  const node=id=>document.getElementById(id);
  const read=id=>Number(node(id).value);
  const put=(id,s)=>{node(id).textContent=s;};
  const tr=document.documentElement.lang==='en'?(_,en)=>en:zh=>zh;
  const tau=2*Math.PI;
  const samples=(n,f)=>Array.from({length:n+1},(_,i)=>f(i/n));

  function motion() {
    const t=read('motion-time'), grid=read('motion-size');
    const shape=x=>Math.exp(128*(Math.cos(tau*x)-1));
    const nearest=s=>shape(Math.round(grid*s/64)/grid-s/64);
    const signal=(s,damping)=>1+.35*Math.exp(-damping*s)*Math.cos(Math.PI*s);
    const phase=mu=>-mu*t/64;
    put('motion-now','T = '+Number(t.toFixed(5)));
    guideChart('motion-decay',samples(256,x=>signal(8*x,.5)),'T',tr('真实峰高','True peak'),[0,8],[.5,1.5],
      {overlay:samples(256,x=>signal(8*x,0)),cut:t,half:true});
    guideChart('motion-translate',samples(512,x=>nearest(8*x)),'T',tr('平移峰高','Moving peak'),[0,8],[.84,1.04],
      {overlay:[1,1],cursor:[t,nearest(t)],half:true});
    guideChart('motion-shapes',samples(512,x=>shape(x-.5)),'θ / 2π','I',[0,1],[0,1],
      {overlay:samples(512,x=>shape(x-.5-t/64)),half:true});
    guideChart('motion-lines',samples(32,x=>phase(32*x-16)),'μ','Δφ / 2π',[-16,16],[-2,2],{half:true});
    put('motion-check',tr('平移的表观周期 ','Apparent translation period ')+(64/grid)+
      '　max I = '+nearest(t).toFixed(5)+'　Δφ₈ / 2π = '+phase(8).toFixed(5));
  }

  function interference() {
    const id=node('array-model').value, gap=read('array-gap'), mu=read('array-mode');
    const ring=Array.from({length:8},(_,i)=>i/8);
    const positions={two:[0,gap],ring,hole:ring.filter((_,i)=>i!==3),
      a:[0,1/12,4/12,6/12],b:[0,1/12,3/12,7/12]}[id];
    node('array-gap').disabled=id!=='two';
    put('array-gap-value',id==='two'?gap:'—');
    put('array-mode-value',mu);
    function factor(m) {
      let x=0,y=0;
      for (const t of positions) {
        x+=Math.cos(tau*m*t);
        y-=Math.sin(tau*m*t);
      }
      return {x,y,p:x*x+y*y};
    }
    const sum=factor(mu);
    const peaks=x=>positions.reduce((v,t)=>v+Math.exp(300*(Math.cos(tau*(x-t))-1)),0);
    guideChart('array-wave',samples(768,peaks),'θ / 2π',tr('位置示意','Positions'),[0,1],[0,1.1],{half:true});
    const powers=Array.from({length:25},(_,i)=>factor(i-12).p);
    guideChart('array-power',powers,'μ','|Sμ|²',[-12,12],[0,positions.length**2],
      {half:true,bars:true,cursor:[mu,sum.p]});
    const fmt=x=>Math.abs(x)<1e-10?'0':x.toFixed(4);
    const angle=sum.p<1e-18?'—':fmt(Math.atan2(Math.abs(sum.y)<1e-12?0:sum.y,sum.x)/tau);
    put('array-values','J = '+positions.length+'　Sμ = '+fmt(sum.x)+(sum.y< -1e-10?' − ':' + ')+
      fmt(Math.abs(sum.y))+' i　|Sμ|² = '+fmt(sum.p)+'　arg Sμ / 2π = '+angle);
  }

  function velocity() {
    const sign=read('velocity-sign'), v=sign*read('velocity-model'), t=read('velocity-time');
    const b=.01, r=sign*.0075;
    const q=m=>b*m*m*(1+r*m/3);
    const mismatch=m=>10+q(m)-m*v;
    const full=sign>0?[-450,0]:[0,450];
    const zoom=sign>0?[-412,-392]:[392,412];
    let [a,c]=zoom;
    for (let i=0;i<40;i++) {
      const mid=(a+c)/2;
      if (sign*mismatch(mid)>0) c=mid;
      else a=mid;
    }
    const root=(a+c)/2;
    const start=sign>0?tau-.08:.08;
    const wrap=s=>(tau+start+v*s)%tau;
    const trajectory=samples(200,x=>wrap(10*x));
    const split=trajectory.map((p,i)=>i && Math.abs(p-trajectory[i-1])>Math.PI?null:p);
    put('velocity-at','T = '+t);
    guideChart('velocity-cold',samples(450,x=>q(full[0]+450*x)),'μ','qμ',full,[-300,300],
      {half:true,cut:-1/r,ticks:sign>0?[-400,-300,-200,-100,0]:[0,100,200,300,400]});
    guideChart('velocity-zoom',samples(200,x=>q(zoom[0]+20*x)),'μ','qμ , Δμ',zoom,[-60,60],
      {half:true,overlay:samples(200,x=>mismatch(zoom[0]+20*x)),cursor:[root,0]});
    guideChart('velocity-wrap',split,'T','θ (rad)',[0,10],[0,tau],{half:true,cursor:[t,wrap(t)]});
    guideChart('velocity-turn',[0,10*v],'T','Δθ (rad)',[0,10],[-.3,.3],{half:true,cursor:[t,v*t]});
    put('velocity-reader','v = '+v+'　'+tr('随动根 ','Moving root ')+root.toFixed(3)+
      '　θ = '+wrap(t).toFixed(4)+' rad　Δθ = '+(v*t).toFixed(4)+' rad');
  }

  for(const [draw,inputs] of [[motion,['motion-time','motion-size']],
    [velocity,['velocity-sign','velocity-time','velocity-model']],
    [interference,['array-model','array-gap','array-mode']]]) {
    for (const id of inputs) node(id).addEventListener('input',draw);
    draw();
  }
})();
