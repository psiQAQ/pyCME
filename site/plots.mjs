// Shared by the static renderer and the interactive reader. Every graph has a usable initial frame.
const green = '#04776e', blue = '#2665a4', copper = '#b45327';
const number = value => +value.toFixed(2);
const scale = (a,b,c,d) => value => number(c + (value-a) * (d-c) / (b-a));
const path = (values, x, y) => 'M' + values.map((v,i)=>[x(i),y(v)].join(' ')).join('L');
const tick = (x,y,value,align='middle') =>
  `<text x="${x}" y="${y}" text-anchor="${align}">${value}</text>`;
const line = (d,color,width=2,style='') =>
  `<path d="${d}" stroke="${color}" stroke-width="${width}" fill="none" ${style}/>`;
const dot = (x,y,color,r=5) => `<circle cx="${x}" cy="${y}" r="${r}" fill="${color}"/>`;

// Only the two frame-by-frame display arrays are packed. The power curves and
// stage boundaries come from the original complex field, never from these pixels.
export function decodeSweep(record) {
  return {...record, waveBytes:atob(record.intensity), spectrumBytes:atob(record.spectrum)};
}

export function displayFrame(sweep, i) {
  const pulse = Array.from({length:sweep.angles}, (_,j) =>
    sweep.top*(sweep.waveBytes.charCodeAt(i*sweep.angles+j)/255)**2);
  const db = Array.from({length:sweep.modes}, (_,j) =>
    80*(sweep.spectrumBytes.charCodeAt(i*sweep.modes+j)/255-1));
  return {pulse,db};
}

export function readings(sweep,i) {
  return [(sweep.dt*i).toFixed(2), String(sweep.alpha[i]), sweep.total[i].toPrecision(4),
    sweep.side[i].toPrecision(4)];
}

// Map the bright portions of the periodic pulse trace onto the schematic orbit.
// The quantitative plots below use the full time span, including low-power teeth.
export function formation(sweep, i) {
  const {pulse:values, db} = displayFrame(sweep,i);
  const threshold = Math.max(...values) / 2;
  const light = values.map(value => value > threshold);
  const n = light.length;
  const first = light.findIndex((on, k) => on && !light[(k+n-1)%n]);
  const core = [];
  if (first >= 0) {
    let start = 0;
    for (let j=1; j<=n; ++j) {
      if (light[(first+j)%n] !== light[(first+start)%n]) {
        core.push((j-start)*1000/n);
        start = j;
      }
    }
  }
  const lines = db.map(level => number(1.5*(level+80)));
  return { core, phase: 310-first*1000/n, lines };
}

function graph(label, xticks, yticks, x, y, marks, wide = false) {
  const w=wide?1112:540, h=wide?155:225;
  const grid = yticks.map(v=>line(`M56 ${y(v)}H${w-18}`,'currentColor',1,'opacity=".15"') + tick(46,y(v)+5,v,'end')).join('');
  const ticks = xticks.map(v=>tick(x(v), h-10,v)).join('');
  return `<svg viewBox="0 0 ${w} ${h}" role="img" aria-label="${label}" class="chart${wide?' long':''}">${grid}${ticks}${marks}</svg>`;
}

function spectrumPlot(values, label, min, max, ticks, selected=false) {
  const x=scale(-48,48,56,522), y=scale(min,max,188,16);
  const lines=values.map((value,i)=>{
    if(value==null || value<=min) return '';
    const mu=i-48;
    return line(`M${x(mu)} 188V${y(value)}`, mu===0 ? copper : selected && Math.abs(mu)===8? blue : green,2.5);
  });
  return graph(label,[-48,-24,0,24,48],ticks,x,y,lines.join(''));
}

export function sweepPlots(sweep, i, titles) {
  const {pulse,db}=displayFrame(sweep,i);
  const x=scale(-.5,.5,56,522), y=scale(0,sweep.top,188,16);
  const curve=path([...pulse,pulse[0]],j=>x(j/pulse.length-.5),y);
  return [
    spectrumPlot(db,titles[0],-80,0,[-80,-60,-40,-20,0]),
    graph(titles[1],[-.5,-.25,0,.25,.5],[0,9,18,27,36],x,y,
      `<path fill="${blue}" opacity=".08" d="${curve}V188H56Z"/>`+line(curve,blue,2.6))
  ];
}

function energyAxes(sweep,compact) {
  const bottom=compact?188:119, right=compact?492:1060;
  return {x:scale(0,sweep.total.length-1,56,right), y:scale(0,6,bottom,16),
          detuning:scale(-3,15,bottom,16), bottom,right};
}

export function energyPlot(sweep,label,compact=false) {
  const {x,y,detuning,bottom,right}=energyAxes(sweep,compact);
  const grid=[0,2,4,6].map(n=>line(`M56 ${y(n)}H${right}`,'currentColor',1,'opacity=".15"')+
    tick(46,y(n)+5,n,'end')+tick(right+10,y(n)+5,n*3-3,'start')).join('');
  const ticks=(compact?[0,60,120,180,238]:[0,30,60,90,120,150,180,210,238])
    .map(t=>tick(x(t/sweep.dt),bottom+25,t)).join('');
  const i=sweep.target;
  return `<svg viewBox="0 0 ${compact?540:1112} ${bottom+36}" role="img" aria-label="${label}"
      class="chart${compact?'':' long'}">${grid}${ticks}
    ${line(path(sweep.total,x,y),copper,1.8)}
    ${line(path(sweep.side,x,y),green,1.5)}
    ${line(path(sweep.alpha,x,detuning),blue,2,'stroke-dasharray="6 4"')}
    <g class="cursor" transform="translate(${x(i)} 0)">${line('M0 12V'+bottom,'currentColor',1.5)}
      ${dot(0,y(sweep.total[i]),copper,5)}${dot(0,y(sweep.side[i]),green,4)}
      ${dot(0,detuning(sweep.alpha[i]),blue,4)}</g></svg>`;
}

function bands(data, t, labels, words) {
  const values=data.bands[t];
  const sorted=values.map((value,i)=>[i-48,value]).filter(([m])=>m!==0).sort((a,b)=>b[1]-a[1]);
  const spectrum=values.map(value=>value>0?10*Math.log10(value):null);
  const text=`${words.mode}  μ = ${sorted[0][0]}   ·   T = ${t}`;
  return {svg:spectrumPlot(spectrum,labels.y,-160,10,[-160,-120,-80,-40,0],true), text, legend:words.axis};
}

function stairs(data, frame, labels, words) {
  const energy=data.stairs.energy, chosen=data.stairs.frames.find(f=>f.sample===+frame);
  const i=chosen.sample-1, x=scale(0,250,56,522), y=scale(0,6000,188,16);
  const marks=line(path(energy,j=>x(j/4),y),green,2.2)+line(`M${x(i/4)} 14V188`,copper,1.4)+dot(x(i/4),y(energy[i]),copper);
  const svg=graph(labels.y,[0,50,100,150,200,250],[0,2000,4000,6000],x,y,marks);
  return {svg, text:`${words.peaks}  ${chosen.count}   ·   ${energy[i].toFixed(2)} pJ`,legend:`T = ${i/4}   ·   ζ₀ = ${chosen.detuning}`};
}

function key(color,label) {
  return `<span><i style="background:${color}"></i>${label}</span>`;
}

function distribution(data, time, labels, words) {
  const counts=data.histograms[time].counts, ref=data.paperCounts;
  const x=scale(-.5,9.5,56,522), y=scale(0,350,188,16);
  const marks=Array.from({length:10},(_,i)=>
    line(`M${x(i)-8} 188V${y(counts[i]||0)}`,green,13)+
    line(`M${x(i)+8} 188V${y(ref[i]||0)}`,'#b7a087',13)).join('');
  const svg=graph(labels.y,[0,1,2,3,4,5,6,7,8,9],[0,100,200,300],x,y,marks);
  const text=`${words.one}  ${counts[1]} / 1,000   ·   ${(counts[1]/10).toFixed(1)}%`;
  return {svg,text,legend:key(green,'GPU · '+time+' µs')+key('#b7a087',words.paper+' · 2 µs')};
}

function atlas(data, delta, drive, labels, words) {
  const colors={CW:'#cedee6',SMI:'#59b5a8',UMI:'#305780',SCS:'#f2ab52',UCS:'#b45239','?':'#e7e7e0'};
  const box=(i,j)=>[79+23*i,14+(16-j)*15];
  const points=data.map.map(({candidate:c},index)=>{
    const [x,y]=box(index%17,Math.floor(index/17));
    const mark=c==='?'?tick(x+11,y+11,'?'):'';
    return `<g data-index="${index}"><rect x="${x}" y="${y}" width="22" height="14" fill="${colors[c]}"/>${mark}</g>`;
  }).join('');
  const row=data.map.findIndex(p=>p.delta===+delta&&p.x===+drive);
  const [u,v]=box(row%17,Math.floor(row/17));
  const ticks=[0,4,8,12,16].map(i=>tick(box(i,0)[0]+10,293,data.map[i].delta)+
    tick(68,box(0,i)[1]+12,data.map[i*17].x,'end')).join('');
  const svg=`<svg viewBox="0 0 540 304" role="img" aria-label="${labels.question}" class="chart atlas">${ticks}${points}
    <rect x="${u-1}" y="${v-1}" width="24" height="16" fill="none" stroke="#071c2b" stroke-width="3" pointer-events="none"/></svg>`;
  const p=data.map[row], candidate=p.candidate==='?'?words.unknown:p.candidate;
  return {svg,text:`${words.candidate}  ${candidate}   ·   ${p.energy_pj.toPrecision(5)} pJ   ·   ${words.peaks}  ${p.x===0?'—':p.peaks}`,
    legend:Object.entries(colors).map(([c,fill])=>key(fill,c)).join('')};
}

function width(data, drive, labels, words) {
  const rows=data.scaling.filter(r=>r.drive===+drive);
  const a=rows[0].delta, b=rows.at(-1).delta, x=scale(a,b,70,510), y=scale(1.45,2.1,188,16);
  const estimate=d=>2*Math.acosh(Math.SQRT2)*Math.sqrt(drive/d);
  const continuous=Array.from({length:101},(_,i)=>estimate(a+(b-a)*i/100));
  let marks=line(path(continuous,i=>x(a+(b-a)*i/100),y),copper,2.2,'stroke-dasharray="6 4"');
  for(const {delta:d, paperWidth:w, computedWidth:actual} of rows) {
    marks+=`<circle cx="${x(d)}" cy="${y(w)}" r="8" fill="none" stroke="${blue}" stroke-width="1.8"/>`+dot(x(d),y(actual),green,4);
  }
  return {svg:graph(labels.y,rows.map(r=>r.delta),[1.5,1.7,1.9,2.1],x,y,marks),
    text:words.width+'   '+rows.map(row=>row.computedWidth.toFixed(4)).join(' → '),
    legend:key(green,'pyCME')+key(blue,words.paper)+key(copper,words.analytic)};
}

export function studyChart(data, index, a, b, labels, words) {
  const captions=labels[index];
  switch(index) {
    case 0: return bands(data,a,captions,words);
    case 1: return stairs(data,a,captions,words);
    case 2: return distribution(data,a,captions,words);
    case 3: return atlas(data,a,b,captions,words);
    case 4: return width(data,a,captions,words);
  }
}
