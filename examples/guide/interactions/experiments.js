const englishLabels = document.documentElement?.lang === "en";
const labLabel = (zh, en) => englishLabels ? en : zh;
function showModeResponse() {
  const mu = Number(byId("edgeMode").value);
  const response = modeResponse(mu, Number(byId("edgeStep").value));
  put("edgeModeOut", mu);
  put("modeGain", labLabel("每步 |R₄| = ", "Per step |R₄| = ")+response.gain.toFixed(8)+
    labLabel("，共 ", ", ")+response.steps+labLabel(" 步", " steps"));
  const ratio = response.ratio < .001 ? response.ratio.toExponential(4) : response.ratio.toFixed(6);
  put("modeRatio", labLabel("2.5 ns 后，RK4 振幅 / 解析振幅 = ", "After 2.5 ns, RK4 amplitude / exact amplitude = ")+ratio);
  const phase = Math.abs(response.phase) < 1e-10
    ? labLabel("累计相位差的绝对值小于 10⁻¹⁰", "Absolute phase difference < 10⁻¹⁰")
    : labLabel("累计相位差", "Accumulated phase difference")+" = "+response.phase.toPrecision(5);
  put("modePhase", phase+" rad");
}
byId("edgeMode").oninput = showModeResponse;
byId("edgeStep").onchange = showModeResponse;
showModeResponse();

function drawField() {
  const order = Number(byId("order").value);
  const phase = Number(byId("phase").value);
  put("orderOut", "±"+order);
  put("phaseOut", phase+"°");
  const points = [];
  for (let j=0; j<=640; j++) {
    const angle = 2*Math.PI*order*j/640 - phase*Math.PI/180;
    const intensity = (1 + .8*Math.cos(angle))**2;
    points.push((310+320*j/640).toFixed(2)+","+(168-intensity*40).toFixed(2));
  }
  let svg = '<g font-size="15" fill="#294455"><text x="18" y="20">'+labLabel('各模光子数','Photons per mode')+'</text>'+
            '<text x="310" y="20">'+labLabel('强度','Intensity')+' |A|²</text>'+
            '<path d="M30 38V168H254 M310 38V168H630" stroke="#77909e" fill="none"/>'+
            '<text x="12" y="48">1</text><text x="268" y="45">3.24</text>';
  for (const m of [-order, 0, order]) {
    const x = 142 + 13*m;
    const h = m===0 ? 124 : 124*.16;
    svg += '<rect x="'+(x-4)+'" y="'+(168-h)+'" width="8" height="'+h+'" fill="'+(m===0?'#ab4b1d':'#087970')+'"/>'+
           '<text x="'+x+'" y="188" text-anchor="middle">'+m+'</text>';
  }
  svg += '<polyline points="'+points.join(' ')+'" fill="none" stroke="#087970" stroke-width="2.5"/>'+
         '<text x="142" y="209" text-anchor="middle">'+labLabel('模号 μ','Mode μ')+'</text>'+
         '<text x="310" y="188">0</text><text x="620" y="188">10</text>'+
         '<text x="470" y="209" text-anchor="middle">'+labLabel('快时间','Fast time')+' / ps</text></g>';
  byId("synthesis").innerHTML = svg;
  const first = (phase%360)/360*10/order;
  put("fieldReadout", englishLabels
    ? "Peaks per round trip "+order+" · First peak at "+first.toFixed(3)+" ps · Mean intensity 1.32"
    : "一圈 "+order+" 个峰　首个峰位 "+first.toFixed(3)+" ps　周期平均强度 1.32");
}
byId("order").oninput = byId("phase").oninput = drawField;
byId("resetField").onclick = () => {
  for (const id of ["order","phase"]) byId(id).value = byId(id).defaultValue;
  drawField();
};
drawField();

function convertUnits() {
  const width = Number(byId("linewidth").value);
  const delta = Number(byId("detuning").value);
  const power = Number(byId("pump").value);
  const kappa = 2*Math.PI*width*1e6;
  const photon = 6.62607015e-34*(193.5e12-delta*1e6);
  const f2 = 4*2*Math.PI*power*1e-3/(kappa*kappa*photon);
  put("linewidthOut", width+" MHz");
  put("detuningOut", delta+" MHz");
  put("pumpOut", power.toFixed(6)+" mW");
  put("lifetime", (2e9/kappa).toFixed(4)+" ns");
  put("alphaOut", (2*delta/width).toFixed(4));
  put("dispersionOut", (-8/width).toFixed(4));
  put("driveOut", f2.toFixed(5));
}
for (const id of ["linewidth","detuning","pump"]) byId(id).oninput = convertUnits;
byId("resetUnits").onclick = () => {
  for (const id of ["linewidth","detuning","pump"]) byId(id).value = byId(id).defaultValue;
  convertUnits();
};
convertUnits();

function showAliasing() {
  const length = Number(byId("padLength").value || 5);
  const coefficients = byId("padField").value === "real"
    ? [[-3,1,0], [-1,3,0], [0,0,0], [1,3,0], [3,1,0]]
    : [[-3,0,-1], [-1,3,0], [0,0,0], [1,0,3], [3,-1,0]];
  function complex(re, im) {
    if (!im) return String(re);
    const sign = im<0 ? "−" : (re ? "+" : "");
    return (re||"")+sign+(Math.abs(im)===1?"":Math.abs(im))+"i";
  }
  let rows = "";
  for (const [m,re,im] of coefficients.slice(1,4)) {
    const folded = coefficients.filter(([k])=>k!==m && (k-m)%length===0);
    const a = folded.reduce((v,t)=>v+t[1], re);
    const b = folded.reduce((v,t)=>v+t[2], im);
    const source = folded.map(t=>t[0]).join(labLabel("、",", ")) || labLabel("无","None");
    rows += "<tr><td>"+m+"</td><td>"+complex(re,im)+"</td><td>"+complex(a,b)+"</td><td>"+source+"</td></tr>";
  }
  byId("aliased").innerHTML = rows;
  put("padVerdict", length<5
    ? labLabel("发生混叠。请试 M ≥ 5。", "Aliasing occurs. Try M ≥ 5.")
    : labLabel("三个保留模都与直接求和一致。", "All three retained modes agree with direct summation."));
}
byId("padLength").onchange = showAliasing;
byId("padField").onchange = showAliasing;
showAliasing();

function countShape() {
  const profile = byId("shape").value || "seam";
  const n = 512;
  function bump(t, center) {
    const distance = Math.abs(t-center);
    return Math.exp(-.5*(Math.min(distance,1-distance)/.075)**2);
  }
  function sample(t) {
    if (profile==="cw") return .8;
    if (profile==="seam") return .08+bump(t,0);
    const gap = profile==="twin" ? .38 : .222;
    return .08+bump(t,.5-gap/2)+bump(t,.5+gap/2);
  }
  const y = Array.from({length:n},(_,j)=>sample(j/n));
  const half = Math.max(...y)/2;
  const entries = [];
  const points = [];
  for (let j=0; j<=n; j++) {
    const v = y[j%n], previous = y[(j+n-1)%n];
    if (j<n && v>half && previous<=half) entries.push((j-1+(half-previous)/(v-previous)+n)%n);
    points.push((35+550*j/n).toFixed(2)+","+(139-105*v).toFixed(2));
  }
  const level = 139-105*half;
  byId("counterPlot").innerHTML = '<g font-size="15" fill="#294455">'+
      '<text x="34" y="18">'+labLabel('强度','Intensity')+'</text><text x="35" y="163">0</text>'+
      '<text x="585" y="163" text-anchor="end">'+labLabel('一圈末','One round trip')+'</text>'+
      '<path d="M35 26V139H585" stroke="#77909e" fill="none"/>'+
      '<path d="M35 '+level+'H585" stroke="#8a5a3d" stroke-width="1.5" stroke-dasharray="6 5"/>'+
      '<text x="593" y="'+(level+5)+'">H</text>'+
      '<polyline points="'+points.join(" ")+'" fill="none" stroke="#087970" stroke-width="3"/>'+
      entries.map(x=>'<circle r="5" cx="'+(35+550*x/n)+'" cy="'+level+'" fill="#bd5017"/>').join("")+'</g>';
  const notes = englishLabels ? {
    seam:"The two ends belong to one peak region.",
    twin:"The valley drops below half maximum and separates the two regions.",
    bridge:"The intensity stays above half maximum between the two local maxima, leaving one region.",
    cw:"The entire ring is above half maximum, so there is no upward crossing."
  } : {seam:"首尾是同一个峰区。", twin:"谷底低于半高，两个峰区分开。",
                 bridge:"两个局部极大值之间始终高于半高，只计一个峰区。", cw:"全圈均高于半高，没有起点。"};
  put("counterText", labLabel("半高峰区 ", "Regions above half maximum · ")+entries.length+
    labLabel(" 个。", ". ")+notes[profile]);
}
byId("shape").onchange = countShape;
countShape();
function zeroTrials() {
  const n = Number(byId("trials").value);
  put("trialsOut", n);
  put("upperBound", labLabel("单峰比例的双侧 95% 区间为 0 至 ", "Two-sided 95% interval for the single-peak fraction · 0 to ")+
    (100*upperLimit(0,n)).toFixed(2)+labLabel("%。","%."));
}
byId("trials").oninput = zeroTrials;
zeroTrials();
function explainClaim() {
  const decisions = englishLabels ? [
    "The numerical check failed. Keep the failing inputs and first test the operator and convergence.",
    "Insufficient evidence. Record the published inputs and local assumptions separately and test sensitivity to missing parameters.",
    "Discrepancy study · Reproduction of this claim failed. Keep the original target, preset version, inputs, individual differences, criteria and independent review."
  ] : [
    "数值检查未通过。保留失败输入，先检验算子和收敛。",
    "证据不足。分开记录文献输入与本地补充假设，检查结论对缺参的敏感性。",
    "差异研究案例 · 该项复现未通过。保留原始目标、预设版本、输入、逐项差值、判据与独立复核记录。"
  ];
  byId("decision").textContent = decisions[Number(byId("claim").value || 0)];
}
byId("claim").onchange = explainClaim;
explainClaim();
function drawHistogram() {
  const cumulative = byId("histMode").value === "cdf";
  let sum = 0;
  byId("hist").innerHTML = paperCounts.map((value,i) => {
    sum += value;
    const h = cumulative ? 160*sum/paperTotal : value*.5;
    const x = 38+69*i;
    return '<g text-anchor="middle" fill="#163347" font-size="15"><rect x="'+(x-22)+'" y="'+(185-h)+'" width="44" height="'+h+'" fill="#087970"/><text x="'+x+'" y="'+(178-h)+'">'+(cumulative?(sum/paperTotal).toFixed(3):value)+'</text><text x="'+x+'" y="206">'+i+'</text></g>';
  }).join("");
}
function convertPoint() {
  const [d,x] = [[0,6.3],[3.9,10.5],[4.8,10.5],[4.8,6.3]][Number(byId("workpoint").value || 0)];
  const watts = x*(1-d/3340000)/105.02887465;
  byId("power").textContent = "Δ = "+d+labLabel("，", ", ")+"X = "+x+"　Δ₀/2π = "+(d*363.86/(2*Math.PI)).toFixed(5)+" MHz　P = "+(watts*1000).toFixed(6)+" mW";
}
byId("histMode").onchange = drawHistogram;
byId("workpoint").onchange = convertPoint;
drawHistogram();
convertPoint();
function showPeakPositions() {
  const roundTripFs = 1e15/226e9;
  const traces = [
    [448.446358,1336.021761,1990.529288,2860.280265],
    [417.118579,2391.983977,3261.329853,3935.957377,4286.369391],
    [387.411202,1313.066061,2018.211162,3174.638326]
  ];
  const labels = ["513 · 2.5 ps", "513 · 1.25 ps", "769 · 1.25 ps"];
  const x = t => 142 + 456*t/roundTripFs;
  const gaps = byId("peakReadout").value === "gaps";
  const digits = [];
  let svg = '<g fill="#163347" font-size="17">';
  traces.forEach((times, i) => {
    const y = 28+46*i;
    svg += '<text x="0" y="'+(y+6)+'">'+labels[i]+'</text><path d="M142 '+y+'h456" stroke="#93a6ac"/>';
    for (const t of times) {
      svg += '<path d="M'+x(t)+' '+(y-13)+'v26" stroke="#006c65" stroke-width="4"/>';
    }
    const values = gaps ? times.map((t,j) => (times[j+1] ?? times[0]+roundTripFs)-t) : times;
    digits.push(labels[i]+'　'+values.map(t=>t.toFixed(1)).join(labLabel('、',', '))+' fs');
  });
  for (const t of [0,1000,2000,3000,4000]) {
    svg += '<text text-anchor="middle" x="'+x(t)+'" y="162">'+t+'</text>';
  }
  byId("peakPositions").innerHTML = svg+'</g>';
  byId("peakValues").innerHTML = digits.join('<br>');
}
byId("peakReadout").onchange = showPeakPositions;
showPeakPositions();
function showScaling() {
  const rows = [[10,8,1.831,1.770,1.82673852,1.76768680],[10,10,1.695,2.110,1.69296189,2.10903529],
    [10,11,1.640,2.277,1.63793768,2.27660582],[30,24,1.917,1.662,1.91429443,1.66017506],
    [30,30,1.740,2.041,1.73582278,2.03937630],[30,33,1.666,2.231,1.66393880,2.22811816]];
  const j = byId('quantity').value === 'peak' ? 3 : 2;
  byId('points').innerHTML = rows.map(row => {
    const [x, d] = row;
    const estimate = j === 3 ? 2*d/x : 2*Math.acosh(Math.SQRT2)*Math.sqrt(x/d);
    return '<tr>'+[x,d,row[j].toFixed(3),row[j+2].toFixed(5),estimate.toFixed(4),
      (row[j+2]-row[j]).toFixed(5),((row[j+2]/estimate-1)*100).toFixed(2)+'%'].map(v=>'<td>'+v+'</td>').join('')+'</tr>';
  }).join('');
}
byId('quantity').onchange = showScaling;
showScaling();
function drawGain() {
  const rho = Number(byId('rho').value);
  const beta = Number(byId('beta').value);
  byId('rval').textContent = rho.toFixed(3);
  byId('bval').textContent = beta.toFixed(3);
  let best = -Infinity, mode = 0;
  let svg = '<path d="M46 78H622" stroke="#607885"/><g fill="#466176" font-size="13"><text x="4" y="20">+0.5</text><text x="18" y="82">0</text><text x="9" y="203">−1</text></g>';
  for (let m = 1; m <= 16; m++) {
    const B = 1 - 2*rho - beta*m*m/2;
    const rate = Math.sqrt(Math.max(0, rho*rho - B*B)) - 1;
    if (rate > best) { best = rate; mode = m; }
    const x = 48 + (m-1)*36;
    svg += '<rect x="'+x+'" y="'+(78-Math.max(0,rate)*120)+'" width="25" height="'+Math.abs(rate)*120+'" fill="'+(rate>0?'#087970':'#a2b5c1')+'"/>';
    svg += '<text x="'+(x+12)+'" text-anchor="middle" y="219" fill="#294455" font-size="14">'+m+'</text>';
  }
  byId('chart').innerHTML = svg;
  const outcome = best>0 ? labLabel('最快增长 ±','Fastest growth at ±')+mode : labLabel('无净增长','No net growth');
  byId('peak').textContent = outcome+'　Γmax = '+best.toFixed(6)+'　F² = '+(rho*(1+(rho-1)**2)).toFixed(4);
}
byId('reset').onclick = () => { byId('rho').value=1.2; byId('beta').value=-.04; drawGain(); };
byId('rho').oninput = byId('beta').oninput = drawGain;
drawGain();
