// A travelling-wave phase shift, the instantaneous three-mode balance and CW gain.
(() => {
  const get = id => document.getElementById(id);
  const label = document.documentElement.lang === 'en' ? (_, en) => en : zh => zh;
  const samples = (n, f) => Array.from({length:n+1}, (_, i) => f(i/n));
  const pi = Math.PI;
  function shift() {
    const power = Number(get('kerr-power').value);
    const n2 = 2.4e-19, area = 1e-12, opticalHz = 193e12;
    const c = 299792458, roundTrip = 1e-11, length = c*roundTrip/2;
    const index = n2 * power * 1e-3 / area;
    const extra = 2*pi*opticalHz*length*index/c;
    const resonance = -extra/(2*pi*roundTrip*1e6);
    const cold = samples(140, f => 1e3*2*pi*roundTrip*1e6*(-10 + 14*f));
    guideChart('kerr-detuning', cold.map(x=>x+1e3*extra), 'ν − ν₀ (MHz)', 'δφ (mrad)',
      [-10,4], [-.8,.8], {baseline:cold, ticks:[-10,-6,-2,0,4], level:0, cursor:[resonance,0]});
    get('kerr-watts').textContent = power+' mW';
    get('kerr-value').textContent = 'δn ≈ '+(index*1e8).toFixed(3)+' × 10⁻⁸　 γLP ≈ '+
      (1e3*extra).toFixed(4)+' mrad　 δν ≈ '+resonance.toFixed(3)+' MHz';
  }
  function exchange() {
    const angle = Number(get('mix-angle').value);
    const side = Math.abs(angle) === 180 ? 0 : Math.sin(pi*angle/180);
    guideChart('mix-flux', [side, -2*side, side], label('模号 / μ','Mode / μ'), 'Ṅ / R',
      [-1,1], [-2.25,2.25], {level:0, ticks:[-1,0,1], points:true, stems:true});
    get('mix-degrees').textContent = angle+'°';
    get('mix-rates').textContent = label('两个侧模各 ', 'Each sideband ')+side.toFixed(3)+
      label('，泵模 ', ', pump ')+(-2*side).toFixed(3)+label('，三模合计 0。', ', sum 0.');
  }
  function mirror() {
    const m = Number(get('mirror-mode').value);
    const rho = 1.2;
    const mismatch = index => 1 + .02*index**2 - 2*rho;
    const gain = index => -1 + Math.sqrt(Math.max(0, rho**2-mismatch(index)**2));
    const h = mismatch(m);
    const locked = Math.abs(h)<=rho;
    const phase = locked ? Math.acos(h/rho)*180/pi : null;
    guideChart('mirror-gain', Array.from({length:8}, (_, i)=>gain(5+i)), 'm', 'Gₘ',
      [5,12], [-1.05,.35], {half:true, baseline:samples(280,f=>gain(5+7*f)), points:true,
        level:0, ticks:[5,6,7,8,9,10,11,12], cursor:[m,gain(m)]});
    guideChart('mirror-phase', samples(180,f=>2*(rho*Math.cos(pi*f)-h)), 'Φ (°)', 'dΦ/dT',
      [0,180], [-6,6], {half:true, level:0, ticks:[0,45,90,135,180], cursor:locked?[phase,0]:null});
    get('mirror-index').textContent = '±'+m;
    get('mirror-value').textContent = 'hₘ = '+h.toFixed(2)+'　 Gₘ = '+gain(m).toFixed(5)+'　 '+
      (locked ? 'Φ = '+phase.toFixed(2)+'°' : label('相位差不能锁定','No fixed phase'));
  }
  get('kerr-power').oninput = shift;
  get('mix-angle').oninput = exchange;
  get('mirror-mode').oninput = mirror;
  shift();
  exchange();
  mirror();
})();
