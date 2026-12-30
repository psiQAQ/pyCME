// An analytic two-mode field. A short direct DFT makes the normalization explicit.
(() => {
  const get = id => document.getElementById(id);
  const frame = get('dual-frame');
  const en = document.documentElement.lang === 'en';
  const tau = 2*Math.PI;
  const sum = values => values.reduce((a,b)=>a+b,0);
  function draw() {
    const count = Number(get('dual-count').value);
    const spacing = Number(get('dual-spacing').value);
    const span = (count-1)*spacing;
    frame.max = count-1;
    const index = Number(frame.value);
    const trace = Array.from({length:count}, (_,j)=>1+.4*Math.cos(tau*.75*j*spacing));
    const now = trace[index];
    const wave = Array.from({length:241}, (_,j)=>1+now+2*Math.sqrt(now)*Math.cos(3*tau*j/240));
    guideChart('dual-modes', [1,0,0,now], 'μ', '|uμ|²', [0,3], [0,1.6],
      {half:true,ticks:[0,1,2,3],points:true,stems:true});
    guideChart('dual-wave', wave, 'θ / 2π', '|U|²', [0,1], [0,5], {half:true});
    guideChart('dual-trace', trace, 'T', 'y', [0,span], [.5,1.5],
      {half:true,points:true,cursor:[spacing*index,now]});
    get('dual-time').textContent = (index+1)+' / '+count+'　 T = '+index*spacing;
    const mean = sum(trace)/count;
    const hann = trace.map((_,j)=>(1-Math.cos(tau*j/(count-1)))/2);
    const samples = trace.map((v,j)=>(v-mean)*hann[j]);
    const weight = sum(hann);
    const amplitude = [0];
    for (let k=1; k<=count/2; k++) {
      let real = 0, imag = 0;
      for (let j=0; j<count; j++) {
        const phase = tau*k*j/count;
        real += samples[j]*Math.cos(phase);
        imag -= samples[j]*Math.sin(phase);
      }
      amplitude.push(Math.hypot(real,imag)*(k===count/2?1:2)/weight);
    }
    const bin = 1/(count*spacing);
    const peak = amplitude.indexOf(Math.max(...amplitude));
    guideChart('dual-bins', amplitude, 'f (1/T)', 'Aₖ', [0,.5/spacing], [0,.5],
      {half:true,bars:true,cursor:[peak*bin,amplitude[peak]]});
    get('dual-values').textContent = 'δf = '+bin.toFixed(4)+'　 k = '+peak+
      (en?'　 peak f = ':'　 峰值频率 f = ')+(peak*bin).toFixed(4)+'　 Aₖ = '+amplitude[peak].toFixed(4);
  }
  for (const id of ['dual-count','dual-spacing','dual-frame']) get(id).oninput = draw;
  draw();
})();
