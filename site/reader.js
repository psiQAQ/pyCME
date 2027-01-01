// Only enable interactive controls once the self-contained data and plots are available.
const get = id => document.getElementById(id);
const data = JSON.parse(get('study-data').textContent);
const {labels:t} = data;
const sweep = decodeSweep(data.sweep);
const end = sweep.total.length-1;
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const motion = get('motion');
const arcs = get('formation'), teeth = [...document.querySelectorAll('.chip .teeth line')];
let lastTick = 0, elapsed = 0, playingHero = false, inView = true, heroTimer = 0;
function animateSweep(now) {
  heroTimer = 0;
  if (!playingHero || !inView || document.hidden) return;
  if (lastTick) elapsed += now-lastTick;
  lastTick = now;
  // Start on the single soliton, then show the whole sweep in 16 seconds.
  const t = elapsed % 18000;
  const i = t < 2000 ? sweep.target : Math.min(end,
    Math.floor((t-2000)*end/16000));
  if (arcs.dataset.frame !== String(i)) {
    const {phase, core, lines} = formation(sweep,i);
    arcs.dataset.frame = i;
    arcs.style.setProperty('--phase',phase);
    arcs.setAttribute('opacity',core.length ? 1 : 0);
    arcs.setAttribute('stroke-dasharray',core.length ? core.join(' ') : 'none');
    teeth.forEach((tooth,j)=>tooth.setAttribute('y2',617-lines[j]));
    get('pump-dot').setAttribute('transform','translate(350 '+(617-lines[48])+')');
    get('hero-time').textContent = 'T = '+(sweep.dt*i).toFixed(2);
  }
  heroTimer = requestAnimationFrame(animateSweep);
}
function resumeHero() {
  cancelAnimationFrame(heroTimer);
  lastTick = 0;
  if (playingHero && inView && !document.hidden) heroTimer = requestAnimationFrame(animateSweep);
}
if ('IntersectionObserver' in window) {
  new IntersectionObserver(([entry])=>{
    inView=entry.isIntersecting;
    resumeHero();
  }).observe(arcs.closest('figure'));
}
document.addEventListener('visibilitychange',resumeHero);
function setMotion(playing) {
  playingHero=playing;
  resumeHero();
  document.body.classList.toggle('motion',playing);
  motion.title = t.motion[playing ? 0 : 1];
  motion.setAttribute('aria-label',motion.title);
}
setMotion(!reduced.matches);
motion.onclick = () => setMotion(!document.body.classList.contains('motion'));
reduced.addEventListener('change', () => { setMotion(!reduced.matches); if(reduced.matches) stop(); });

function menu(open) {
  get('menu').setAttribute('aria-expanded',String(open));
  get('nav').classList.toggle('open',open);
}
get('menu').onclick=()=>menu(!get('nav').classList.contains('open'));
get('nav').addEventListener('click',()=>menu(false));
document.addEventListener('keydown',event=>{
  if(event.key==='Escape' && get('nav').classList.contains('open')) {
    menu(false);
    get('menu').focus();
  }
});
document.addEventListener('click', event=>{if(!event.target.closest('header'))menu(false)});

const processes=[...document.querySelectorAll('.process details')];
processes.forEach((entry,i)=>{
  entry.addEventListener('toggle',()=>{
    if(entry.open) {
      document.querySelector('.principle').dataset.stage=i;
      for(const item of processes) if(item!==entry) item.open=false;
    }
  });
});

const slider=get('frame'),play=get('play');
const stages=[...get('stages').querySelectorAll('button')];
const map=get('evolution'), kind=get('map-kind');
const values=document.querySelectorAll('.telemetry strong');
const cursors=[...document.querySelectorAll('#energy .cursor')].map(g=>({
  g, ...energyAxes(sweep,!g.closest('svg').classList.contains('long'))
}));

function drawMap() {
  const wave=kind.value==='wave';
  const bytes=wave?sweep.waveBytes:sweep.spectrumBytes;
  map.height=wave?sweep.angles:sweep.modes;
  const context=map.getContext('2d');
  const image=context.createImageData(map.width,map.height);
  // The stored intensity bytes are square roots. Keep the palette fixed throughout the sweep.
  const colors=[[13,31,66],[21,69,116],[3,124,146],[34,177,162],[242,206,99],[255,244,196]];
  const stops=[0,.08,.28,.55,.8,1];
  const palette=Array.from({length:256},(_,i)=>{
    const v=(i/255)**(wave?2:1);
    const b=stops.findIndex((s,k)=>k && v<=s);
    const f=(v-stops[b-1])/(stops[b]-stops[b-1]);
    return [...colors[b-1].map((c,j)=>c+f*(colors[b][j]-c)),255];
  });
  for(let i=0;i<map.width;++i) {
    for(let j=0;j<map.height;++j) {
      const index=bytes.charCodeAt(i*map.height+j);
      image.data.set(palette[index],4*((map.height-1-j)*map.width+i));
    }
  }
  context.putImageData(image,0,0);
  get('map-scale').textContent=wave?'θ / 2π   −0.5 ↑ 0.5   ·   |u|²  0 – '+sweep.top:'μ   −48 ↑ 48   ·   −80 – 0 dB';
}
kind.onchange=drawMap;
drawMap();
let progress=0;
function frame(i) {
  slider.value=i;
  const info=readings(sweep,i);
  slider.setAttribute('aria-valuetext',`${t.sample} ${i+1} · T = ${info[0]}`);
  get('counter').textContent=`${i+1} / ${end+1}`;
  get('previous').disabled=i===0;
  get('next').disabled=i===end;
  const active=sweep.stages.findIndex(s=>i>=s.first && i<=s.last);
  stages.forEach((button,k)=>button.setAttribute('aria-pressed',String(k===active)));
  get('segment').textContent=active<0?t.transition:t.stages[active];
  get('map-cursor').style.left=100*i/end+'%';
  values.forEach((v,k)=>v.textContent=info[k]);
  const [a,b]=sweepPlots(sweep,i,t.plots);
  get('spectrum').innerHTML=a;
  get('waveform').innerHTML=b;
  cursors.forEach(({g,x,y,detuning})=>{
    g.setAttribute('transform','translate('+x(i)+' 0)');
    const points=[y(sweep.total[i]),y(sweep.side[i]),detuning(sweep.alpha[i])];
    g.querySelectorAll('circle').forEach((point,k)=>point.setAttribute('cy',points[k]));
  });
}
function stop() {
  cancelAnimationFrame(progress);
  progress=0;
  play.textContent=t.play;
}
function go(i) {stop();frame(Math.min(end,Math.max(0,i)))}
stages.forEach(button=>button.onclick=()=>go(Number(button.dataset.stageFrame)));
function seek(event) {
  const rect=map.getBoundingClientRect();
  go(Math.round((event.clientX-rect.left)*end/rect.width));
}
map.onpointerdown=event=>{
  map.setPointerCapture(event.pointerId);
  seek(event);
};
map.onpointermove=event=>{if(map.hasPointerCapture(event.pointerId))seek(event)};
slider.oninput=()=>go(slider.valueAsNumber);
get('start').onclick=()=>go(0);
get('previous').onclick=()=>go(slider.valueAsNumber-1);
get('next').onclick=()=>go(slider.valueAsNumber+1);
get('last').onclick=()=>go(end);
play.onclick=()=>{
  if(progress){stop();return}
  if(slider.valueAsNumber===end)frame(0);
  const startTime=performance.now(), start=slider.valueAsNumber;
  play.textContent=t.pause;
  const advance=now=>{
    const next=Math.min(end,start+Math.floor((now-startTime)*end/30000));
    if(slider.valueAsNumber!==next)frame(next);
    if(next===end)stop();
    else progress=requestAnimationFrame(advance);
  };
  progress=requestAnimationFrame(advance);
};
document.addEventListener('visibilitychange',()=>{if(document.hidden)stop()});

const cards=[...document.querySelectorAll('.study')];
const tabs=[...document.querySelectorAll('.tabs button')];
function choose(i) {
  cards.forEach((card,k)=>{
    card.hidden=i!==k;
    tabs[k].setAttribute('aria-pressed',String(i===k));
  });
}
function showAnchor() {
  const index=cards.findIndex(card=>'#'+card.id===location.hash);
  if(index>=0) {
    choose(index);
    get('studies').scrollIntoView();
  }
  get('language').hash=location.hash;
}
tabs.forEach((tab,i)=>{
  tab.onclick=()=>{
    choose(i);
    history.replaceState(null,'','#'+cards[i].id);
    get('language').hash=location.hash;
  };
  tab.onkeydown=event=>{
    const step=event.key==='ArrowRight'?1:event.key==='ArrowLeft'?-1:0;
    if(step) {
      event.preventDefault();
      const next=tabs[(i+step+tabs.length)%tabs.length];
      next.focus(); next.click();
    }
  };
});
cards.forEach((card,i)=>{
  const inputs = card.querySelectorAll('select');
  function update(){
    const chart=studyChart(data,i,inputs[0].value,inputs[1]?.value,t.studies,t.words);
    card.querySelector('.result').innerHTML=chart.svg;
    card.querySelector('output').textContent=chart.text;
    card.querySelector('.legend').innerHTML=chart.legend;
  }
  inputs.forEach(input=>input.onchange=update);
  if(i===3)card.querySelector('.result').onclick=event=>{
    const cell=event.target.closest('[data-index]');
    if (!cell) return;
    const p=data.map[Number(cell.dataset.index)];
    inputs[0].value=String(p.delta);
    inputs[1].value=String(p.x);
    update();
  };
});
choose(0);
document.body.classList.add('ready');
window.addEventListener('hashchange',showAnchor);
showAnchor();
frame(sweep.target);
