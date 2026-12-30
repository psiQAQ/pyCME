// The first exercises separate a measured power from the complex fields that generated it.
(() => {
  const element = id => document.getElementById(id);
  const label = document.documentElement.lang === 'en' ? (_, en) => en : zh => zh;
  const samples = (n, f) => Array.from({length:n+1}, (_, i) => f(i/n));
  const read = id => Number(element(id).value);
  const write = (id, value) => { element(id).textContent = value; };
  const pi = Math.PI;
  const green = '#14665f', orange = '#b44f24', navy = '#19344c';

  function vectors(id, x, y, scale, axis) {
    // The first field is a unit real vector. Draw the second starting at its tip.
    const left = axis-scale, right = axis+scale;
    function arrow(x1, y1, x2, y2, color, dashed=false) {
      const d = Math.hypot(x2-x1,y2-y1);
      if (d < 2) return '';
      const a = Math.atan2(y2-y1, x2-x1)*180/pi;
      return '<g transform="translate('+x1+' '+y1+') rotate('+a+')" stroke="'+color+'">'+
        '<path d="M0 0H'+d+'" stroke-width="2.6" '+(dashed?'stroke-dasharray="5 4"':'')+'/>'+
        '<path d="M'+d+' 0l-7 -3v6Z" fill="'+color+'"/></g>';
    }
    const X=right+x*scale, Y=93-y*scale;
    const horizontal=Math.abs(y)<.000001;
    // Separate collinear vectors vertically to keep opposite directions visible.
    const first=horizontal?86:93, second=horizontal?96:93, total=horizontal?106:93;
    element(id).innerHTML='<g font-size="14" fill="'+navy+'">'+
      '<path d="M24 93H324M'+axis+' 14V172" stroke="#bacbcc"/>'+
      '<circle cx="'+axis+'" cy="93" r="'+scale+'" stroke="#bacbcc" fill="none" stroke-dasharray="3 3"/>'+
      '<text x="'+(axis+6)+'" y="16">Im</text><text x="325" y="98">Re</text>'+
      '<text x="'+(left-10)+'" y="123">−1</text><text x="'+(right-3)+'" y="123">1</text>'+
      arrow(axis,first,right,first,green)+arrow(right,second,X,horizontal?second:Y,orange)+
      arrow(axis,total,X,horizontal?total:Y,navy,true)+
      '<circle cx="'+X+'" cy="'+(horizontal?total:Y)+'" r="3.7" fill="'+navy+'"/>'+
      '<text x="175" y="185" text-anchor="middle">'+
      label('合场','Sum')+' = '+(1+x).toFixed(3)+(y< -1e-10?' − ':' + ')+Math.abs(y).toFixed(3)+'i</text></g>';
  }

  function beat() {
    const phase=read('beat-phase'), time=read('beat-time');
    const argument=t=>phase*pi/180-2*pi*t/10;
    const power=t=>2+2*Math.cos(argument(t));
    write('beat-phase-value',phase+'°');
    write('beat-time-value',time.toFixed(2)+' ps');
    vectors('beat-vectors',Math.cos(argument(time)),Math.sin(argument(time)),74,146);
    guideChart('beat-trace',samples(320,x=>power(20*x)), 't (ps)', 'P (mW)', [0,20],[0,4],
      {half:true,level:2,cursor:[time,power(time)]});
    const turns=Math.floor(time/10), t=time-10*turns;
    write('beat-value','P = '+power(time).toFixed(3)+' mW　⟨P⟩ = 2 mW　'+
      label('已绕 ','Turns ')+turns+label(' 圈，圈内时间 ',', fast time ')+t.toFixed(2)+' ps');
    const x=55+time*27;
    element('beat-clock').innerHTML='<g fill="'+navy+'" font-size="17" text-anchor="middle">'+
      '<rect x="55" y="31" width="270" height="16" fill="#bce1d6"/>'+
      '<rect x="325" y="31" width="270" height="16" fill="#f0d4b1"/>'+
      [0,5,10,15,20].map(t=>'<text x="'+(55+27*t)+'" y="72">'+t+' ps</text>').join('')+
      '<text x="190" y="22">0 → 2π</text><text x="460" y="22">0 → 2π</text>'+
      '<path d="M'+x+' 25v28" stroke="'+navy+'" stroke-width="3"/></g>';
  }

  const data=JSON.parse(element('data-seven').textContent);
  for (const m of data.model_si.mu) element('seven-mode').add(new Option('μ = '+m,m));
  element('seven-mode').value='0';
  function fieldIntensity(modes, a, b, theta) {
    let re=0, im=0;
    for (const [i,m] of modes.entries()) {
      const c=Math.cos(m*theta),s=Math.sin(m*theta);
      re+=a[i]*c-b[i]*s;
      im+=a[i]*s+b[i]*c;
    }
    return re*re+im*im;
  }

  function seven() {
    const j=read('seven-frame')-1, mu=read('seven-mode'), angle=read('seven-angle');
    const a=data.real[j], b=data.imag[j], modes=data.model_si.mu;
    const photons=a.map((v,i)=>v*v+b[i]*b[i]);
    const total=photons.reduce((sum,v)=>sum+v,0);
    const intensity=theta=>fieldIntensity(modes,a,b,theta);
    const i=modes.indexOf(mu), local=intensity(pi*angle);
    write('seven-time',label('第 ','Frame ')+(j+1)+' / 81　t = '+data.time_s[j].toFixed(4)+' s');
    guideChart('seven-spectrum',photons,'μ',label('腔内光子数','Photons'),[-3,3],[0,1],
      {half:true,bars:true,ticks:modes,cursor:[mu,photons[i]]});
    guideChart('seven-field',samples(256,x=>intensity(2*pi*x)),'θ / π','|A|²',[0,2],[0,2],
      {half:true,level:total,cursor:[angle,local]});
    const phase=photons[i]===0 ? label('未定义','undefined') : Math.atan2(b[i],a[i]).toFixed(5)+' rad';
    write('seven-read','a = '+a[i].toFixed(5)+(b[i]<0?' − ':' + ')+Math.abs(b[i]).toFixed(5)+
      'i　|a|² = '+photons[i].toFixed(6)+'　arg a = '+phase+'\n⟨|A|²⟩ = '+total.toFixed(6)+
      '　|A(θ)|² = '+local.toFixed(6));
  }

  function loss() {
    const width=read('loss-line'), lifetime=1000/(2*pi*width);
    const lorentz=x=>1/(1+(2*x/width)**2);
    write('loss-width',width+' MHz');
    guideChart('loss-profile',samples(400,x=>lorentz(1000*x-500)), 'δf (MHz)', 'U / Uₘₐₓ',
      [-500,500],[0,1],{half:true,level:.5});
    guideChart('loss-decay',samples(300,x=>Math.exp(-4*x/lifetime)), 't (ns)', 'U, |a|',
      [0,4],[0,1],{half:true,cut:lifetime,overlay:samples(300,x=>Math.exp(-2*x/lifetime))});
    write('loss-values','δf = ±'+width/2+' MHz　τ = '+lifetime.toFixed(3)+' ns　Q = '+
      (193e6/width).toFixed(0)+'　τ / Tᵣ = '+(100*lifetime).toFixed(1));
  }

  function transmission() {
    const eta=read('port-eta'), det=read('port-detuning');
    const x=-2*eta/(1+det*det), y=-det*x;
    const power=(q,d)=>1-4*q*(1-q)/(1+d*d);
    write('port-fraction','η = '+eta.toFixed(2));
    write('port-offset','α = '+det.toFixed(1));
    vectors('port-vectors',x,y,72,170);
    guideChart('port-lines',samples(256,u=>power(eta,8*u-4)), 'α','Pₒᵤₜ / Pᵢₙ',[-4,4],[0,1],
      {half:true,overlay:samples(256,u=>power(.5,8*u-4)),cursor:[det,power(eta,det)]});
    write('port-values',label('透射率 ','Transmission ')+power(eta,det).toFixed(4)+'　'+
      label('内损耗份额 ','Internal loss fraction ')+(1-power(eta,det)).toFixed(4)+
      '　κ |a|² / |sᵢₙ|² = '+(4*eta/(1+det*det)).toFixed(4));
  }
  function seedGrowth() {
    const ratio=read('seed-ratio');
    const gain=m=>Math.sqrt(1.2**2-(1+.02*m*m-2.4)**2)-1;
    const t8=Math.log(1000)/gain(8), t9=Math.log(1000/ratio)/gain(9);
    const curve=(m,start)=>samples(100,u=>Math.log10(start)+gain(m)*50*u/Math.LN10);
    write('seed-ratio-out',ratio.toFixed(2));
    guideChart('seed-growth',curve(8,1e-6),'T','log₁₀ |u|',[0,50],[-7,-1],
      {level:-3,ticks:[0,10,20,30,40,50],overlay:curve(9,ratio*1e-6)});
    write('seed-times','T₈ = '+t8.toFixed(3)+'　T₉ = '+t9.toFixed(3)+'　'+
      (t8 < t9 ? label('第 8 对先越线','Pair 8 crosses first') : label('第 9 对先越线','Pair 9 crosses first')));
  }
  // A single decaying mode. Compute each RK4 polynomial once, then sample it at common times.
  function integration() {
    const n=read('rk-power'), steps=2**n;
    const exact=t=>[Math.exp(-t)*Math.cos(4*t), -Math.exp(-t)*Math.sin(4*t)];
    const screen=([re,im])=>[153+128*re,85-128*im];
    const path=samples(300,x=>screen(exact(x*2)).join(',')).join(' ');
    let marks='', clock='';
    const errors=[];
    const [x,y]=exact(2);
    for (let level=0; level<=5; level++) {
      const count=2**level, h=.5/count;
      let real=1, imag=0, r=1, s=0;
      for (let k=1; k<=4; k++) {
        [r,s]=[h*(-r+4*s)/k,h*(-s-4*r)/k];
        real+=r;
        imag+=s;
      }
      const amplitude=Math.hypot(real,imag), phase=Math.atan2(imag,real);
      const point=i=>[amplitude**i*Math.cos(i*phase),amplitude**i*Math.sin(i*phase)];
      const [a,b]=point(4*count);
      errors.push(Math.hypot(a-x,b-y));
      if (level===n) {
        for (let j=0; j<=4; j++) {
          const [cx,cy]=screen(point(j*count));
          marks+='<circle cx="'+cx+'" cy="'+cy+'" r="4" fill="'+orange+'"/>';
          clock+='<circle cx="'+(92+j*110)+'" cy="58" r="4" fill="'+orange+'"/>'+
            '<text x="'+(92+j*110)+'" y="84" text-anchor="middle">'+j/2+'</text>';
        }
      }
    }
    for (let j=0; j<=4*steps; j++) clock+='<path d="M'+(92+110*j/steps)+' 13v19" stroke="'+green+'"/>';
    element('rk-field').innerHTML='<g fill="'+navy+'"><path d="M15 85H285M153 12V192" stroke="#97b5b8"/>'+
      '<text x="289" y="89">Re</text><text x="160" y="19">Im</text><text x="277" y="106">1</text>'+
      '<polyline points="'+path+'" stroke="'+green+'" stroke-width="2" fill="none"/>'+marks+'</g>';
    element('rk-clock').innerHTML='<g font-size="15" fill="'+navy+'">'+
      '<text x="12" y="27">'+label('积分步','Steps')+'</text><text x="12" y="63">'+label('保存帧','Frames')+'</text>'+
      '<text x="52" y="84">T</text><path d="M92 23H532M92 58H532" stroke="#acc3c2"/>'+clock+'</g>';
    guideChart('rk-error',errors.map(Math.log10),'n','log₁₀ |Δa|',[0,5],[-8,0],
      {half:true,ticks:[0,1,2,3,4,5],cursor:[n,Math.log10(errors[n])]});
    write('rk-count',steps+'　h = '+.5/steps);
    write('rk-values',label('积分步数 ','Steps ')+4*steps+label('　保存帧数 5','　Frames 5')+
      '　|Δa| = '+errors[n].toExponential(5)+(n ? '　p = '+Math.log2(errors[n-1]/errors[n]).toFixed(3) : ''));
  }

  const scan=JSON.parse(element('data-scan').textContent);
  for (const row of scan.frames) {
    const suffix = row.index === scan.stop ? label(' · 停扫',' · scan ends') : '';
    element('scan-frame').add(new Option((row.index+1)+suffix,row.index));
  }
  element('scan-frame').value=String(scan.stop);

  function replayScan() {
    const i=read('scan-frame'), grid=read('scan-size');
    const frame=scan.frames.find(f=>f.index===i);
    const modes=frame.re.map((_,k)=>k-48);
    const spectrum=frame.re.map((a,k)=>{
      const p=(a*a+frame.im[k]**2)*scan.scale**2;
      return p<1e-16 ? null : 10*Math.log10(p);
    });
    const intensities=Array.from({length:grid},(_,j)=>
      fieldIntensity(modes,frame.re,frame.im,2*pi*j/grid));
    const maximum=Math.max(...intensities), peak=intensities.indexOf(maximum);
    const wave=intensities.map(v=>v/maximum);
    const entries=wave.filter((v,j)=>v>.5 && wave[(j+grid-1)%grid]<=.5).length;
    function distance(sign) {
      for (let k=1;k<grid;k++) {
        const j=(peak+sign*k+grid)%grid;
        if (wave[j]>.5) continue;
        const previous=wave[(j-sign+grid)%grid];
        return k-1+(previous-.5)/(previous-wave[j]);
      }
      throw Error('Half-height crossing was not found');
    }
    const width=entries ? ((distance(1)+distance(-1))*scan.round_ps*1000/grid).toFixed(2)+' fs' : '—';
    const last=scan.frames.at(-1).ns;
    guideChart('scan-power',scan.watts,'t (ns)',label('循环功率 (W)','Power (W)'),[0,last],[0,3.5],
      {overlay:scan.comb,cut:scan.stop*last/640,ticks:[0,50,100,150,200,250],cursor:[frame.ns,scan.watts[i]]});
    guideChart('scan-spectrum',spectrum,'μ','10 log₁₀ |u|² (dB)',[-48,48],[-160,10],{bars:true,half:true});
    guideChart('scan-wave',[...wave,wave[0]],'τ (ps)','I / Iₘₐₓ',[0,scan.round_ps],[0,1],{level:.5,half:true});
    const watts=p=>(p<.001?p.toExponential(5):p.toFixed(6))+' W';
    write('scan-values','t = '+frame.ns.toFixed(6)+' ns　Δ₀ / 2π = '+Number(frame.mhz.toFixed(3))+' MHz\n'+
      label('含泵 ','Total ')+watts(scan.watts[i])+label('　去泵 ','　Comb ')+watts(scan.comb[i])+'\n'+
      'max |uμ| (μ ≠ 0) = '+frame.maximum.toPrecision(6)+'　μ = '+frame.line+'\n'+
      label('半高峰区 ','Regions ')+entries+'　FWHM = '+width);
  }

  for (const [draw,ids] of [
    [beat,['beat-phase','beat-time']], [seven,['seven-frame','seven-mode','seven-angle']],
    [loss,['loss-line']], [transmission,['port-eta','port-detuning']],
    [seedGrowth,['seed-ratio']],
    [integration,['rk-power']], [replayScan,['scan-frame','scan-size']],
  ]) {
    for(const id of ids) element(id).addEventListener('input',draw);
    draw();
  }
})();
