// Only enable interactive controls once the self-contained data and plots are available.
const get = id => document.getElementById(id);
const data = JSON.parse(get('study-data').textContent);
const {sweep, labels:t} = data;
const reduced = matchMedia('(prefers-reduced-motion: reduce)');
const motion = get('motion');
function setMotion(playing) {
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
const values=document.querySelectorAll('.telemetry strong');
const cursors=[...document.querySelectorAll('#energy .cursor')];
let progress=0;
function frame(i) {
  slider.value=i;
  const time=sweep.time[i].toFixed(2)+' ns';
  slider.setAttribute('aria-valuetext',`${t.sample} ${i+1} · ${time}`);
  get('counter').textContent=`${i+1} / ${sweep.time.length}`;
  get('segment').textContent=i<sweep.stop?t.ramp:t.fixed;
  const info=[time,number(sweep.detuning[i])+' MHz',sweep.energy[i].toFixed(3)+' pJ',sweep.regions[i]];
  values.forEach((v,k)=>v.textContent=info[k]);
  const [a,b]=sweepPlots(sweep,i,t.plots);
  get('spectrum').innerHTML=a;
  get('waveform').innerHTML=b;
  cursors.forEach((g,k)=>{
    const v=56+sweep.time[i]/sweep.time.at(-1)*(k?466:1038);
    const h=k?188:119;
    g.setAttribute('transform','translate('+v+' 0)');
    g.querySelector('circle').setAttribute('cy',h-(h-16)*sweep.energy[i]/35);
  });
}
function stop() {
  cancelAnimationFrame(progress);
  progress=0;
  play.textContent=t.play;
}
function go(i) {stop();frame(i)}
slider.oninput=()=>go(slider.valueAsNumber);
get('start').onclick=()=>go(0);
get('hold').onclick=()=>go(sweep.stop);
get('last').onclick=()=>go(sweep.time.length-1);
play.onclick=()=>{
  if(progress){stop();return}
  if(slider.valueAsNumber===sweep.time.length-1)frame(0);
  const startTime=performance.now(), start=slider.valueAsNumber;
  play.textContent=t.pause;
  const advance=now=>{
    const next=Math.min(sweep.time.length-1,start+Math.floor((now-startTime)/33));
    if(slider.valueAsNumber!==next)frame(next);
    if(next===sweep.time.length-1)stop();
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
frame(sweep.time.length-1);
