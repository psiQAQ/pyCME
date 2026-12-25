const paperCounts = [6,12,38,117,277,312,194,37,7];
const paperTotal = paperCounts.reduce((a,b) => a+b, 0);
// Normalise at the mode so the binomial mass never starts in an underflowed tail.
function binomialCdf(k, n, p) {
  const mode = Math.floor((n+1)*p);
  let total = 1, below = mode <= k ? 1 : 0, weight = 1;
  for (let j=mode; j>0; j--) {
    weight *= j/(n-j+1)*((1-p)/p);
    total += weight;
    if (j-1 <= k) below += weight;
  }
  weight = 1;
  for (let j=mode; j<n; j++) {
    weight *= (n-j)/(j+1)*(p/(1-p));
    total += weight;
    if (j+1 <= k) below += weight;
  }
  return below/total;
}
function upperLimit(k, n) {
  if (k === n) return 1;
  if (k === 0) return 1-Math.pow(.025,1/n);
  let lo = k/n, hi = 1;
  for (let i=0; i<52; i++) {
    const mid = (lo+hi)/2;
    if (binomialCdf(k,n,mid) > .025) lo = mid;
    else hi = mid;
  }
  return (lo+hi)/2;
}
function readDistribution(raw) {
  if (raw.length > 250000 || !/^[0-9,\s\[\]]+$/.test(raw)) return null;
  let counts;
  try { counts = JSON.parse(raw); } catch (error) { return null; }
  if (!Array.isArray(counts) || counts.length > 32769 ||
      !counts.every(x=>Number.isInteger(x) && x>=0 && x<=10000)) return null;
  const n = counts.reduce((a,b)=>a+b,0);
  if (n<1 || n>10000) return null;
  const single = counts[1] || 0;
  const interval = [1-upperLimit(n-single,n), upperLimit(single,n)];
  // Compare integer numerators before rounding to preserve all ties.
  let local = 0, paper = 0, maxScaledDifference = 0;
  const rows = [];
  for (let k=0; k<Math.max(counts.length,paperCounts.length); k++) {
    const count = counts[k] || 0;
    if (!count && k >= paperCounts.length) continue;
    local += count;
    paper += paperCounts[k] || 0;
    const scaledDifference = Math.abs(local*paperTotal-paper*n);
    maxScaledDifference = Math.max(maxScaledDifference,scaledDifference);
    rows.push({k,count,cdf:local/n,ref:paper/paperTotal,difference:scaledDifference/(paperTotal*n)});
  }
  return {n,single,interval,rows,distance:maxScaledDifference/(paperTotal*n)};
}
function comparisonRows(data, cumulative) {
  const bins = paperCounts.length;
  const chart = data.rows.slice(0, bins).map(row => ({
    label: String(row.k),
    local: cumulative ? row.cdf : row.count/data.n,
    paper: cumulative ? row.ref : paperCounts[row.k]/paperTotal
  }));
  const tail = data.rows.slice(bins).reduce((sum,row) => sum+row.count, 0);
  chart.push({label:"≥"+bins, local:cumulative ? 1 : tail/data.n, paper:cumulative ? 1 : 0});
  return chart;
}
