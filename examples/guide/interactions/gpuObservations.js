const byId = id => document.getElementById(id);
const put = (id, text) => { byId(id).textContent = text; };

const countsInEnglish = document.documentElement && document.documentElement.lang === "en";
// Observation times in µs on the same 1000 trajectories. Counts are compared to the last frame.
const gpuHistograms = {
  "1.30": {counts:[0,6,12,84,176,304,271,126,20,1], changed:208},
  "1.475": {counts:[0,6,20,112,204,301,238,102,17], changed:122},
  "1.65": {counts:[0,9,28,124,223,300,214,88,14], changed:56},
  "1.825": {counts:[0,11,31,135,226,295,209,80,13], changed:25},
  "2.00": {counts:[0,11,34,139,231,300,202,71,12], changed:0}
};
// The sample interval is absent if the two states were not observed in order.
const gridCuts = [
  {delta:"0.0", transition:"CW→SMI", center:2.21, reading:[1.96,2.32], sample:[1.96875,2.625], unknown:0},
  {delta:"0.0", transition:"SMI→UMI", center:7.19, reading:[6.6,7.3]},
  {delta:"2.5", transition:"CW→SCS", center:2.41, reading:[2.22,2.6], sample:[1.96875,2.625], unknown:0},
  {delta:"2.5", transition:"SCS→SMI", center:3.16, reading:[2.84,3.49], sample:[3.28125,3.9375], unknown:0},
  {delta:"2.5", transition:"SMI→UMI", center:4.83, reading:[4.62,5.05], sample:[3.9375,7.21875], unknown:4},
  {delta:"3.9", transition:"CW→SCS", center:4.31, reading:[4.12,4.51], sample:[3.9375,4.59375], unknown:0},
  {delta:"3.9", transition:"SCS→UCS", center:7.53, reading:[7.41,7.66], sample:[6.5625,7.875], unknown:1},
  {delta:"3.9", transition:"UCS→UMI", center:8.87, reading:[8.44,9.32], sample:[8.53125,9.1875], unknown:0},
  {delta:"4.8", transition:"CW→SCS", center:5.68, reading:[5.46,5.89], sample:[5.25,5.90625], unknown:0},
  {delta:"4.8", transition:"SCS→UCS", center:8.21, reading:[8.02,8.4], sample:[7.21875,7.875], unknown:0}
];
function readCounts() {
  const field = byId("peakCounts");
  const data = readDistribution(field.value);
  field.setAttribute("aria-invalid", String(!data));
  byId("countTable").hidden = !data;
  byId("countComparison").hidden = !data;
  if (!data) {
    put("countReadout", countsInEnglish
      ? "Enter nonnegative integers in square brackets, separated by commas. Start at 0 peaks, include up to 32768 peaks and use a total of 1 to 10000 runs."
      : "请输入方括号内的非负整数，用英文逗号分隔。从 0 峰起，最高 32768 峰，合计 1 至 10000 条。");
    byId("countRows").innerHTML = "";
    byId("barRows").innerHTML = "";
    return;
  }
  const {n,single,interval,rows,distance} = data;
  const percent = (value,digits) => (value*100).toFixed(digits)+"%";
  const bounds = interval.map(value=>percent(value,4));
  put("countReadout", countsInEnglish
    ? "Runs counted "+n+". Single peak in "+single+" ("+percent(single/n,4)+"). 95% interval "+
      bounds.join(" to ")+", D = "+distance.toFixed(5)+"."
    : "已计数 "+n+" 条，单峰 "+single+" 条（"+percent(single/n,4)+"），95% 区间 "+
      bounds.join(" 至 ")+"，D = "+distance.toFixed(5)+"。");
  const cumulative = byId("comparisonMode").value === "cdf";
  const bar = value => '<span style="width:'+value*100+'%"></span>';
  byId("barRows").innerHTML = comparisonRows(data,cumulative).map(row =>
    '<tr><th scope="row">'+row.label+'</th><td aria-hidden="true">'+bar(row.paper)+bar(row.local)+
    '</td><td>'+percent(row.paper,2)+'</td><td>'+percent(row.local,2)+'</td></tr>'
  ).join("");
  byId("countRows").innerHTML = rows.map(row=>{
    const style = row.difference === distance && distance > 0 ? ' class="maximum"' : "";
    const cells = [row.k,row.count,(row.count/n).toFixed(5),row.cdf.toFixed(5),
      row.ref.toFixed(5),row.difference.toFixed(5)];
    return "<tr"+style+"><td>"+cells.join("</td><td>")+"</td></tr>";
  }).join("");
}
byId("loadCounts").onclick = () => {
  const time = byId("gpuTime").value;
  const {counts,changed} = gpuHistograms[time];
  byId("peakCounts").value = "["+counts.join(", ")+"]";
  if (countsInEnglish) {
    const note = time === "2.00" ? "Primary comparison at the final frame." :
      "Counts differ from the final frame in "+changed+" runs. Use only to study observation time.";
    put("countOrigin","Local GPU · Seeds 10000 to 10999, "+time+" µs. "+note);
  } else {
    const note = time === "2.00" ? "末态主对照" : "与末态相比有 "+changed+" 条计数不同，仅研究观察时间";
    put("countOrigin","本地 GPU · 种子 10000 至 10999，"+time+" µs，"+note);
  }
  readCounts();
};
byId("peakCounts").oninput = () => {
  put("countOrigin",countsInEnglish ? "Manual input · Check the seed range, observation time and valid sample size." :
    "手动输入 · 请检查种子范围、计数时刻和有效样本数");
  readCounts();
};
byId("comparisonMode").onchange = readCounts;
byId("resetCounts").onclick = () => {
  put("countOrigin",countsInEnglish ? "Local CPU example · Seeds 42 and 43, 2.00 µs" : "本地 CPU 教学 · 种子 42、43，2.00 µs");
  byId("peakCounts").value = byId("peakCounts").defaultValue;
  readCounts();
};
readCounts();
function drawCuts() {
  const fraction = x => (100*x/10.5).toFixed(5)+"%";
  const bar = (a,b,kind) => '<span class="'+kind+'" style="left:'+fraction(a)+';width:'+fraction(b-a)+'"></span>';
  const delta = byId("cutDelta").value;
  const selected = gridCuts.filter(row => row.delta === delta);
  byId("cutResults").innerHTML = selected.map(({transition,center,reading,sample,unknown}) => {
    const [a,b] = reading;
    let candidate = "";
    let text = countsInEnglish ? "No pair of resolved points observed in this order" : "没有观察到同序的两个明确点";
    if (sample) {
      const [lo,hi] = sample;
      const overlap = Math.max(a,lo) <= Math.min(b,hi);
      candidate = bar(lo,hi,unknown ? "gap" : "local");
      text = lo+"–"+hi;
      if (countsInEnglish) {
        text += unknown ? ", "+unknown+" unresolved "+(unknown === 1 ? "point" : "points")+" in between" : ", adjacent points";
        text += overlap ? ", intervals overlap" : ", intervals do not overlap";
      } else {
        text += unknown ? "，中间 "+unknown+" 个未定点" : "，相邻两点";
        text += overlap ? "，区间相交" : "，区间分离";
      }
    }
    const readingLabel = countsInEnglish ? 'Figure estimate ≈ '+center+', reading range ' : '原图约 '+center+'，读图范围 ';
    return '<div class="cut"><b>'+transition+'</b><p>'+readingLabel+a+'–'+b+'</p>'+
      '<div aria-hidden="true"><div class="track">'+bar(a,b,"")+'<i style="left:'+fraction(center)+'"></i></div>'+
      '<div class="track">'+candidate+'</div><div class="scale"><span>0</span><span>X</span><span>10.5</span></div></div>'+
      '<p>'+(countsInEnglish ? 'GPU samples · ' : 'GPU 取样　')+text+'</p></div>';
  }).join("");
}
byId("cutDelta").onchange = drawCuts;
drawCuts();
