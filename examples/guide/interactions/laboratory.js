(() => {
  'use strict';
  const el = id => document.getElementById(id);
  const en = document.documentElement?.lang === 'en';
  const text = (zh, english) => en ? english : zh;
  const tau = 2 * Math.PI;
  const green = '#006d69', clay = '#b3451b', ink = '#193949';
  function sample(id) {
    const input = el(id);
    el(id + '-value').textContent = input.value;
    return Number(input.value);
  }
  function wire(ids, reset, draw) {
    const inputs = ids.map(el);
    inputs.forEach(e => e.addEventListener('input', draw));
    if (reset) el(reset).onclick = () => {
      for (const e of inputs) {
        if (e.type === 'checkbox') e.checked = e.defaultChecked;
        else e.value = e.dataset.reset ?? e.defaultValue;
      }
      draw();
    };
    draw();
  }
  function words(x, y, content, anchor = 'middle', color = ink) {
    return '<text font-size="14" x="' + x + '" y="' + y + '" text-anchor="' + anchor +
      '" fill="' + color + '">' + content + '</text>';
  }
  function line(x, y, endX, endY, color = '#cedbdf', dashed = false) {
    return '<path d="M' + x + ' ' + y + ' L' + endX + ' ' + endY + '" stroke="' + color +
      '" stroke-width="1.4" ' + (dashed ? 'stroke-dasharray="5 4"' : '') + '/>';
  }
  function trace(n, point, color, dash = false) {
    const data = Array.from({ length: n + 1 }, (_, i) =>
      point(i/n).map(v => v.toFixed(2)).join(',')).join(' ');
    return '<polyline points="' + data + '" fill="none" stroke="' + color +
      '" stroke-width="2.6" ' + (dash ? 'stroke-dasharray="7 4"' : '') + '/>';
  }
  function axes(x0, x1, y0, y1, xTitle, yTitle, xStep, yStep) {
    const x = v => 52 + 582*(v-x0)/(x1-x0);
    const y = v => 202 - 165*(v-y0)/(y1-y0);
    let html = words(12, 20, yTitle, 'start') + words(342, 242, xTitle);
    for (let i = x0; i <= x1+1e-8; i+=xStep)
      html += words(x(i),222,Number(i.toFixed(3))) + line(x(i),37,x(i),202);
    for (let j = y0; j <= y1+1e-8; j+=yStep)
      html += words(44,y(j)+4,Number(j.toFixed(2)),'end') + line(52,y(j),634,y(j));
    return { html:html + line(52,y(0),634,y(0),'#748991'), x, y };
  }

  wire(['pair-m', 'pair-2', 'pair-3'], 'pair-reset', () => {
    const m=sample('pair-m'), d2=sample('pair-2'), d3=sample('pair-3') / 1000;
    const dint=n=>d2*n*n/2 + d3*n*n*n/6;
    const mean=(dint(m)+dint(-m))/2;
    const {html,x,y}=axes(-10,10,-80,80,text('模号 μ','Mode μ'),
      text('积分色散 / 2π（MHz）','Integrated dispersion / 2π (MHz)'),2,40);
    let plot=html + line(52,y(mean),634,y(mean),clay,true);
    for (let n=-10; n<=10; n++) {
      const selected=Math.abs(n)===m;
      const color=selected?clay:green;
      plot+=line(x(n),y(0),x(n),y(dint(n)),color) +
        '<circle cx="'+x(n)+'" cy="'+y(dint(n))+'" r="'+(selected?5:3)+'" fill="'+color+'"/>';
    }
    el('pair-plot').innerHTML=plot;
    const left=dint(-m).toFixed(3), right=dint(m).toFixed(3), total=(2*mean).toFixed(3);
    el('pair-answers').textContent=en
      ? 'Offset at −'+m+' is '+left+' MHz, at +'+m+' it is '+right+' MHz. Sum '+total+' MHz.'
      : '−'+m+' 模偏移 '+left+' MHz，+'+m+' 模偏移 '+right+' MHz。两者之和 '+total+' MHz。';
  });

  // The turning points partition the cubic into monotone intervals, including double roots.
  function continuousWave() {
    const a=sample('cw-alpha'), pump=sample('cw-drive');
    const drive = r => r*(1+(a-r)**2);
    const cuts = [0, 6];
    if (a*a > 3) cuts.splice(1, 0, (2*a-Math.sqrt(a*a-3))/3, (2*a+Math.sqrt(a*a-3))/3);
    const roots = cuts.filter(v => Math.abs(drive(v)-pump)<1e-12);
    for (let i=1; i<cuts.length; i++) {
      let lo=cuts[i-1], hi=cuts[i];
      if ((drive(lo)-pump)*(drive(hi)-pump)>=0) continue;
      for (let j=0; j<60; j++) {
        const mid=(lo+hi)/2;
        if ((drive(lo)-pump)*(drive(mid)-pump)<=0) hi=mid;
        else lo=mid;
      }
      roots.push((lo+hi)/2);
    }
    const sorted = roots.sort((a,b)=>a-b).filter((v,i,r) => !i || v-r[i-1]>1e-7);
    const {html,x,y}=axes(0,5,0,8,text('腔内强度 ρ','Intracavity intensity ρ'),text('所需驱动 X','Required drive X'),1,2);
    let plot=html + '<clipPath id="cw-bounds"><rect x="51" width="584" y="35" height="169"/></clipPath>' +
      '<g clip-path="url(#cw-bounds)">' + trace(450,t=>[x(5*t),y(drive(5*t))],green) +
      '</g>' + line(52,y(pump),634,y(pump),clay,true);
    for (const r of sorted) plot+='<circle cx="'+x(r)+'" cy="'+y(pump)+'" r="5" fill="'+clay+'"/>';
    el('cw-plot').innerHTML=plot;
    let vectors='<g fill="'+ink+'" font-size="14">'+
      '<path d="M12 96H210M32 10V180" stroke="#95b5b4"/>'+
      '<circle cx="108" cy="96" r="76" stroke="#95b5b4" fill="none" stroke-dasharray="4 4"/>'+
      '<text x="9" y="16">Im</text><text x="196" y="88">Re</text>'+
      '<text x="180" y="116">1</text><text x="242" y="29">b / F</text>';
    sorted.forEach((r, i)=>{
      const q=a-r, real=1/(1+q*q), imaginary=-q*real;
      const length=152*Math.hypot(real,imaginary), angle=Math.atan(q)*360/tau;
      const color=[green,clay,ink][i], row=61+i*47;
      vectors+='<g transform="translate(32 96) rotate('+angle+')" fill="'+color+'">'+
        '<path d="M0 0H'+length+'" stroke="'+color+'" stroke-width="2.5"/>'+
        '<path d="M'+length+' 0l-9 -4v8Z"/></g>'+
        '<circle cx="229" cy="'+(row-5)+'" r="4" fill="'+color+'"/>'+
        '<text x="242" y="'+row+'" fill="'+color+'">'+real.toFixed(4)+
          (imaginary < -5e-5?' − ':' + ')+Math.abs(imaginary).toFixed(4)+' i</text>'+
        '<text x="242" y="'+(row+17)+'" font-size="12">ρ = '+r.toFixed(5)+'</text>';
    });
    el('cw-vectors').innerHTML=vectors+'</g>';
    const values=sorted.map(v=>v.toFixed(5)).join(text('、',', '));
    el('cw-answers').textContent=en
      ? 'Distinct real roots · '+sorted.length+', ρ = '+values+'. Stability requires a separate check.'
      : '不同实根共 '+sorted.length+' 个，ρ = '+values+'。交点数不等于稳定解的数量。';
  }
  wire(['cw-alpha','cw-drive'],'cw-reset',continuousWave);

  wire(['sol-alpha'], null, () => {
    const alpha=sample('sol-alpha');
    const width=2*Math.acosh(Math.SQRT2)*Math.sqrt(.02/alpha);
    const {html,x,y}=axes(-.25,.25,0,40,text('角坐标 θ / rad','Angle θ / rad'),text('强度','Intensity'),.125,10);
    const intensity=(z,a)=>2*a/Math.cosh(z*Math.sqrt(a/.02))**2;
    const curve=(a,c,dash)=>trace(400,t=>[x(t/2-.25),y(intensity(t/2-.25,a))],c,dash);
    el('sol-plot').innerHTML=html+curve(5,'#879a9e',true)+curve(alpha,green)+
      line(x(-width/2),y(alpha),x(width/2),y(alpha),clay);
    el('sol-answers').textContent=text('峰值 ','Peak ')+(2*alpha).toFixed(1)+
      text('，强度半高全宽 ', ', intensity FWHM ')+width.toFixed(5)+text(' rad。',' rad.');
  });

  wire(['shift-frac'], 'shift-reset', () => {
    const angle=tau*sample('shift-frac');
    const modes=Array.from({length:17},(_,i)=>i-8);
    const amp=m=>Math.exp(-m*m/16);
    const sum=f=>modes.reduce((s,m)=>s+f(m),0);
    const power=t=>sum(m=>amp(m)*Math.cos(m*t))**2;
    const err=Math.sqrt(sum(m=>4*amp(m)**2*Math.sin(m*angle/2)**2)/sum(m=>amp(m)**2));
    let plot=words(147,24,text('每模光子数','Photons per mode'))+words(484,24,text('角域强度','Intensity vs. angle'))+
      line(23,192,278,192)+line(335,192,642,192);
    for(const m of modes) {
      const x=150+14*m;
      plot+='<rect x="'+(x-4)+'" y="'+(192-138*amp(m)**2)+'" width="8" height="'+
        (138*amp(m)**2)+'" fill="'+green+'"/>';
      if(m%4===0) plot+=words(x,213,m);
    }
    const draw=(shift,c,dash)=>trace(380,t=>[335+307*t,192-138*power(tau*t-Math.PI-shift)/power(0)],c,dash);
    el('shift-plot').innerHTML=plot+draw(0,clay,true)+draw(angle,green,false)+
      words(344,213,'−π')+words(489,213,'0')+words(637,213,'π');
    const count=sum(m=>amp(m)**2).toFixed(5), peak=power(0).toFixed(4);
    el('shift-answers').textContent=en
      ? 'Relative differences · complex field '+err.toFixed(6)+', photon-number spectrum 0. Total photons '+
        count+', energy ratio after/before shift 1, peak '+peak+'.'
      : '复场相对差 '+err.toFixed(6)+'，光子数谱相对差 0，总光子数 '+count+'，平移后与平移前的能量比 1，峰值 '+peak+'。';
  });

  const controls=['loss','detune','disp','kerr','pump'].map(k=>'term-'+k);
  wire(controls, 'term-reset', () => {
    const [loss,detune,disp,kerr,pump]=controls.map(k=>Number(el(k).checked));
    const u=t=>1+.35*Math.cos(4*t);
    const real=t=>pump-loss*u(t);
    const imaginary=t=>-1.5*detune*u(t)-.28*disp*Math.cos(4*t)+kerr*u(t)**3;
    const {html,x,y}=axes(0,1,-3,3,text('角坐标 θ / 2π','Angle θ / 2π'),'∂U/∂T',.25,1);
    el('terms-plot').innerHTML=html+trace(300,t=>[x(t),y(real(t*tau))],green)+
      trace(300,t=>[x(t),y(imaginary(t*tau))],clay,true);
    el('terms-answers').textContent=text('θ = 0 时，实部 ','At θ = 0, real part ')+real(0).toFixed(4)+
      text('，虚部 ',', imaginary part ')+imaginary(0).toFixed(4)+text('。','.');
  });

  const chain=[
    [
      text('物理协议', 'Protocol'),
      text('线宽、功率、路径', 'Power and path'),
      text('给定同一终点，扫速与制备历史仍会改变进入该点的复场。',
        'Even at the same endpoint, sweep rate and preparation history can change the arriving complex field.'),
      text('锁定时间表、单位和共振参考，比较固定功率与固定驱动对应的实际入射光子流。',
        'Fix the linewidth, timing, units and reference resonance. Compare the incident photon flux at fixed power with the flux at fixed normalized drive.'), 'drive'
    ],
    [
      text('初始场', 'Initial field'),
      text('种子、相位、带宽', 'Seed and phase'),
      text('每一对微扰在增长本征模上的投影会改变起振时间，进而影响模式竞争。',
        'Bandwidth determines which modes are seeded. The projection of each perturbation pair onto the growing eigenmode shifts the onset time and can alter mode competition.'),
      text('逐项保存共同模的实际复振幅，然后只改变一个受控扰动。',
        'Save the actual complex amplitudes of all shared modes, then vary one controlled perturbation.'), 'noise'
    ],
    [
      text('模式窗', 'Mode window'),
      text('物理模号 N', 'N physical modes'),
      text('截断既改变波形可分辨的最短尺度，也会改变边缘模对中心模的反馈。',
        'Truncation changes the shortest resolvable feature and the feedback from outer modes to central modes.'),
      text('加宽窗口，外侧补零，固定合法的共同 M 和稳定步长，检查谱尾及公共模。',
        'Widen the window, initialize the new modes to zero and keep one valid FFT length M and a stable step. Inspect the spectral tails and shared modes.'), 'paddingStudy'
    ],
    [
      text('Kerr 算子', 'Kerr term'),
      text('FFT 长度 M、分泵', 'M and pump split'),
      text('欠补零产生伪边带。合法长度的微小舍入差与这种结构性错误要分开检查。',
        'Too little padding produces spurious sidebands. Check this structural error separately from small rounding differences at valid FFT lengths.'),
      text('同一帧先对直接求和，再改 M 或只切换分泵计算。',
        'Compare one frame with direct summation, then vary M or switch only the treatment of the pump.'), 'numerics'
    ],
    [
      text('积分与后端', 'Integration'),
      text('步长、容差、舍入', 'Step and backend'),
      text('步长影响高频相位和阻尼。改变运算顺序可能改变弱边带的舍入。',
        'Step size and integration tolerances affect phase and damping at high frequencies. Reordering operations can alter roundoff in weak sidebands.'),
      text('同态重启、缩短计算、减半步长，核对 CPU 与 GPU 的一步及完整轨迹。',
        'Restart from the same state for shorter intervals and halve the step. Compare CPU and GPU over one step and over the entire trajectory.'), 'damping'
    ],
    [
      text('非线性演化', 'Nonlinearity'),
      text('增长、饱和、归宿', 'Gain and outcome'),
      text('扰动可能衰减、沿中性方向漂移、在不稳定区增长或进入其他吸引域。',
        'A perturbation can decay, drift in a neutral direction or grow in an unstable region. After saturation it may leave the system in a different basin.'),
      text('监测同一小扰动在多段时间内的增减，改变扰动方向，延长保持。',
        'Track the growth or decay of the same small perturbation over several intervals. Change its direction and extend the hold.'), 'sensitivity'
    ],
    [
      text('测量与判读', 'Measurement'),
      text('采样、端口、阈值', 'Port and threshold'),
      text('半高线穿过局部极值时，细小连续变化可以使峰数突然改变。',
        'A small continuous change can make the peak count jump as the half-maximum level crosses a local extremum.'),
      text('同一复场加密重建。同一段轨迹先做降采样，再和直接稀输出区分。',
        'Reconstruct one field on a finer grid. Subsample one trajectory and compare it with a run that uses sparse output directly.'), 'observations'
    ],
    [
      text('研究结论', 'Conclusion'),
      text('谱、峰宽、分布', 'Data and statistics'),
      text('过度筛选轨迹、只取最后一帧或遗漏未定样本都会使成功率产生偏差。',
        'Selecting favorable trajectories, using only the final frame or dropping unresolved cases can all bias the success rate.'),
      text('为问题预先指定可观测量，分别报告数值细化和独立抽样的不确定度。',
        'Specify observables such as spectra, pulse widths or distributions in advance. Report uncertainty from numerical refinement separately from sampling uncertainty.'), 'protocol'
    ]
  ];
  const evidence = [
    [
      text('同一扫频方案在 1.30 μs 停扫，至 2.00 μs 时，1000 条轨迹中有 227 条峰区数改变。这组数据比较读数时刻，没有单独估计扫速效应。',
        'The sweep stopped at 1.30 μs. By 2.00 μs the peak-region count had changed in 227 of 1000 trajectories. This compares observation times without isolating the effect of sweep rate.'), 'checkCounts'
    ],
    [
      text('E02 用 CPU DOP853。种子 42 和 43 在第 817 帧分别有 5 和 4 个半高峰区。到样本 1001 都是 1。',
        'In the E02 CPU DOP853 run, seeds 42 and 43 gave 5 and 4 regions above half maximum at frame 817. At sample 1001 both counts were 1.'), 'fig-steps'
    ],
    [
      text('E04 旧升序初场取 M = 2058，从 769 扩至 1025 模，公共模式上全程最大相对差为 1.83 × 10⁻⁸。',
        'With M = 2058 and the earlier ascending draws in E04, widening the window from 769 to 1025 modes gave a maximum relative difference of 1.83 × 10⁻⁸ on the shared modes over the full trajectory.'), 'paddingStudy'
    ],
    [
      text('97 模种子 42 的第 241 帧，三种合法 FFT 长度对直接求和的最大相对差只有 2.75 × 10⁻¹⁵。',
        'At frame 241 of the 97-mode run with seed 42, the largest relative difference from direct summation for three valid FFT lengths was 2.75 × 10⁻¹⁵.'), 'evidence'
    ],
    [
      text('97 模种子 42 的 CPU 轨迹步长减半，全程最大复场差为 4.47 × 10⁻⁵，末态仍为一个峰区。',
        'Halving the step of the 97-mode CPU run with seed 42 gave a maximum field difference of 4.47 × 10⁻⁵ over the trajectory. The final frame still had one peak region.'), 'evidence'
    ],
    [
      text('E04 中心向外初场的未定点继续保持至 3.8 μs，末尾 350 ns 内仍有 2 至 16 个峰区。仅凭峰数波动还不能判为混沌。',
        'With center-out draws, the unresolved E04 point still had 2 to 16 peak regions in the final 350 ns after a hold to 3.8 μs. Fluctuating counts alone cannot establish chaos.'), 'sampleSchedule'
    ],
    [
      text('E03 末帧单峰的 10 条中，1 条在最后 350 ns 内改变过峰数。改变保持条件会改变事件定义。',
        'Of the 10 E03 runs with one peak in the final frame, 1 changed count in the last 350 ns. Requiring persistence changes the event being measured.'), 'checkCounts'
    ],
    [
      text('E03 的千样本累计分布最大差为 0.039。若论文的峰区判据并不相同，不能据此宣布统计等价。',
        'The largest difference between cumulative distributions for 1000 runs in E03 was 0.039. This cannot establish statistical equivalence if the paper used a different peak-region rule.'), 'checkCounts'
    ]
  ];
  const svg=el('chain-plot'), selector=el('chain-select');
  let flow='<defs><marker id="pipeline-tip" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto"><path d="M0 0L8 4L0 8Z" fill="#79919a"/></marker></defs>';
  chain.forEach(([title,sub],i)=>{
    selector.add(new Option(title, String(i)));
    const x=10+170*(i<4?i:7-i), y=i<4?26:169;
    if (i!==7) flow+='<path d="'+(i===3?'M593 112V160':i<3?'M'+(x+147)+' 69h19':'M'+x+' 212h-19')+'" stroke="#79919a" stroke-width="2" fill="none" marker-end="url(#pipeline-tip)"/>';
    flow+='<g role="button" aria-label="'+title+'" tabindex="0" data-step="'+i+'" transform="translate('+x+' '+y+')">'+
      '<rect width="146" height="86" rx="8"/>'+words(73,32,title)+words(73,59,sub)+'</g>';
  });
  svg.innerHTML=flow+words(18,143,text('先问输入是否相同，再查首次偏离发生在哪里。',
    'First check that the inputs match. Then locate the first difference.'),'start');
  const buttons=[...svg.querySelectorAll('[data-step]')];
  function note(i) {
    const [title,,mechanism,check,ref]=chain[i];
    return '<h4>'+title+'</h4><p>'+mechanism+'</p><p><strong>'+text('独立检查','Independent check')+'</strong>　'+check+
      ' <a href="#'+ref+'">'+text('检查方法','Method')+'</a></p><p><strong>'+text('已有读数','Observed result')+
      '</strong>　'+evidence[i][0]+' <a href="#'+evidence[i][1]+'">'+text('查看数据','View data')+'</a></p>';
  }
  function choose(i) {
    selector.value=String(i);
    buttons.forEach((btn,j)=>btn.setAttribute('aria-pressed',String(i===j)));
    el('chain-explain').innerHTML=note(i);
  }
  buttons.forEach((btn,i)=>{
    btn.onclick=()=>choose(i);
    btn.onkeydown=e=>{if(e.key==='Enter'||e.key===' '){e.preventDefault();choose(i);}};
  });
  selector.onchange=()=>choose(Number(selector.value));
  el('chain-print').innerHTML=chain.map((_,i)=>note(i)).join('');
  choose(0);
})();
