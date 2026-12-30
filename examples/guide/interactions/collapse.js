// E05 has d2 = 1, so angle and normalized fast time have the same numerical value.
(() => {
  const get = id => document.getElementById(id);
  const en = document.documentElement.lang === 'en';
  const {rows, theta:[left, right]} = JSON.parse(get('data-scaling').textContent);
  const ratio = get('collapse-ratio');
  // All six records cover |u| <= 2.8, even at the smallest detuning (8).
  const u = Array.from({length:281}, (_,i)=>(i-140)/50);
  const core = u.map(z => 2/Math.cosh(z)**2);
  function scaled({profile, delta}) {
    return u.map(z => {
      const time = z/Math.sqrt(delta);
      const grid = (time-left)*(profile.length-1)/(right-left);
      const i = Math.floor(grid), fraction = grid-i;
      return ((1-fraction)*profile[i]+fraction*profile[i+1])/delta;
    });
  }
  function draw() {
    const r = Number(ratio.value);
    const a = rows.find(row => row.x===10 && row.delta===10*r);
    const b = rows.find(row => row.x===30 && row.delta===30*r);
    guideChart('collapse-raw',a.profile,'τ','Y',[left,right],[0,70],
      {half:true,overlay:b.profile});
    guideChart('collapse-shape',scaled(a),'u = τ√Δ','Y/Δ',[-2.8,2.8],[0,2.4],
      {half:true,overlay:scaled(b),baseline:core});
    get('collapse-values').textContent = [a,b].map(row =>
      'X = '+row.x+', Δ = '+row.delta+'　'+(en?'peak':'峰值')+' Y/Δ = '+
      (Math.max(...row.profile)/row.delta).toFixed(4)+'　'+(en?'FWHM in u':'u 轴半高宽')+
      ' = '+(row.width*Math.sqrt(r)).toFixed(4)).join('\n');
  }
  ratio.onchange = draw;
  draw();
})();
