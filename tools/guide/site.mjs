/** Build both static entry points. The same files work at /pyCME/ and on disk. */
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs';
import { join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { annotateTerms, termDefinitions } from './terms.mjs';
import { escapeHtml as esc } from './references.mjs';
import { mathAssets, formula } from './math.mjs';
import { mark, ring, mixing } from '../../site/illustrations.mjs';
import { decodeSweep, energyPlot, formation, readings, studyChart, sweepPlots } from '../../site/plots.mjs';

const root = fileURLToPath(new URL('../../',import.meta.url));
const read = file => readFileSync(join(root,file),'utf8').replaceAll('\r\n','\n');
const json = file => JSON.parse(read(file));
const dataset = name => json('examples/guide/data/' + name + '.json');
const stairs = dataset('staircase')['42'];
const modeCounts = dataset('windows').map(row => row.n);
const data = {
  sweep:json('build/sweep.json'), ...json('build/comparisons.json'), bands:dataset('sidebands').noise,
  histograms:dataset('histograms'), map:dataset('atlas').grid,
  stairs:{energy:stairs.energy_pj, frames:stairs.frames.map(({sample,count,detuning})=>({sample,count,detuning}))},
};
const sweep = decodeSweep(data.sweep);
const repo='https://github.com/psiQAQ/pyCME', release=repo+'/releases/latest';
const review='https://doi.org/10.1126/science.aan8083';
const arrow='<span aria-hidden="true" class="arrow">↗</span>';
const downloadIcon='<svg width="18" height="18" viewBox="0 0 20 20" aria-hidden="true"><path d="M10 2v10m-4-4 4 4 4-4M3 12v5h14v-5" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round" stroke-width="1.8"/></svg>';
const equations = [
  ['cme',String.raw`\begin{aligned}\dot a_\mu={}&-\left(\tfrac{\kappa_\mu}{2}+i\Delta_\mu\right)a_\mu\\ &+ig_0\!\!\sum_{j-k+l=\mu}\!\!a_j a_k^* a_l\\ &+\delta_{\mu0}\sqrt{\kappa_{\mathrm{ex},0}}\,S\end{aligned}`],
  ['units',String.raw`\begin{aligned}T&=\frac{\kappa t}{2},\qquad \alpha=\frac{2(\omega_0-\omega_p)}{\kappa}\\ u_\mu&=\sqrt{\frac{2g_0}{\kappa}}\,a_\mu,\qquad d_2=\frac{D_2}{\kappa}\\ X&=|F|^2=\frac{8g_0\kappa_{\rm ex,0}P_{\rm in}}{\kappa^3\hbar\omega_p}\end{aligned}`],
  ['transform',String.raw`\begin{aligned}U(\theta,T)&=\sum_\mu u_\mu(T)e^{i\mu\theta}\\\partial_T U&=-(1+i\alpha)U+i d_2\partial_\theta^2 U\\&\quad+i|U|^2U+F\end{aligned}`],
  ['threshold',String.raw`\begin{aligned} B_\mu &=\alpha-2\rho+d_2\mu^2\\ \Gamma_\mu&=-1+\operatorname{Re}\sqrt{\rho^2-B_\mu^2} \end{aligned}`],
  ['pulse',String.raw`\Delta\theta_{\rm FWHM}\simeq 2\operatorname{arcosh}\!\sqrt{2}\,\sqrt{\frac{d_2}{\alpha}}`],
];

function studies(text,guide) {
  const cols=data.map.slice(0,17).map(p=>p.delta);
  const rows=data.map.filter((p,i)=>i%17===0).map(p=>p.x);
  const controls=[
    [Object.keys(data.bands), '49'],
    [data.stairs.frames.map(f=>f.sample), '769'],
    [Object.keys(data.histograms), '2.00'],
    [cols,String(cols[10])], [[10,30],'10'],
  ];
  function selector(title,items,chosen){
    const options=items.map(value=>`<option${String(value)===chosen?' selected':''}>${value}</option>`);
    return `<label>${title} <select>${options.join('')}</select></label>`;
  }
  return text.studies.map((entry,i)=>{
    const {question,level,explain,axis,y,x}=entry;
    const [values,start]=controls[i], second=String(rows[10]);
    const {svg,text:summary,legend}=studyChart(data,i,start,second,text.studies,text.words);
    const id='E0'+(i+1);
    return `<article id="${id}" class="study" aria-labelledby="question-${i}">
      <div class="studyText">
        <p class="eyebrow">${id} · ${level}</p>
        <h3 id="question-${i}">${question}</h3>
        <p>${explain}</p>
        ${i===3?`<p class="state-key">${text.words.states}</p>`:''}
        <a class="more" href="${guide}#${id}">${text.caseLink} ${arrow}</a>
      </div>
      <div class="studyGraph">
        <div class="selectors interactive">${selector(axis,values,start)}
        ${i===3?selector(text.words.drive,rows,second):''}</div>
        <figure><figcaption>${y}</figcaption>
        <div class="result">${svg}</div>
        <span class="xaxis">${x}</span></figure>
        <output aria-live="polite">${summary}</output>
        <div class="legend">${legend}</div>
      </div></article>`;
  }).join('');
}

function home(lang) {
  const english=lang==='en', t=json('site/'+lang+'.json');
  const target=english?'index.html':'zh/index.html';
  const prefix=english?'./':'../';
  const guide=prefix+'guide/'+lang+'/index.html';
  const other=english?'zh/index.html':'../index.html';
  const screenshot=readFileSync(join(root,'docs/assets/desktop-'+lang+'.png')).toString('base64');
  const assets=mathAssets(english);
  const chapters=read('build/site/guide/'+lang+'/index.html');
  if (!chapters.includes('<html lang="'+t.language+'">')) throw Error('Build the matching book first');
  const nav=['physics','sweep','theory','studies','download'];
  const list=rows=>rows.map(([title,body])=>`<div><h3>${title}</h3><p>${body}</p></div>`).join('');
  const summary=t.theory.map(([title,description],i)=>{
    const [key,tex]=equations[i];
    if(!chapters.includes('id="'+key+'"'))throw Error('Missing chapter '+key);
    return `<details${i===0?' open':''}><summary>${title}</summary><div class="derivation">
      <div class="math-scroll" tabindex="0">${formula(tex,true)}</div>
      <div><p>${description}</p><a class="more" href="${guide}#${key}">${t.derive} ${arrow}</a></div></div></details>`;
  }).join('');
  const gpuRows=t.gpuResults.map(([series,capability,source,zip])=>`<tr>
    <th scope="row">${esc(series)}<br><span>${esc(capability)}</span></th>
    <td>${esc(source)}</td><td>${esc(zip)}</td></tr>`).join('');
  const state={...data,labels:t};
  const initial=sweep.target;
  const plots=sweepPlots(sweep,initial,t.plots);
  const readouts=readings(sweep,initial);
  const stages=sweep.stages.map(({frame},i)=>`<button data-stage-frame="${frame}"
    aria-pressed="${frame===initial}">${t.stages[i]}<small>#${frame+1}</small></button>`).join('');
  const controls=`<div class="playbar interactive">
    <button class="solid" id="play">${t.play}</button>
    <div class="slider"><input id="frame" type="range" min="0" max="${sweep.total.length-1}" step="1" value="${initial}" aria-label="${t.sample}"/>
    <button id="start">${t.restart}</button><button id="last">${t.last}</button></div>
    <div class="stepper"><button id="previous" aria-label="${t.previous}">‹</button>
    <output id="counter">${initial+1} / ${sweep.total.length}</output>
    <button id="next" aria-label="${t.next}">›</button></div></div>`;
  const further=t.moreStudies.map((title,i)=>{
    const key='E'+String(i+6).padStart(2,'0');
    return `<a href="${guide}#${key}"><b>${key}</b> ${esc(title)} ${arrow}</a>`;
  }).join('');
  // The standalone page shares the renderer but has no external module consumers.
  const script=read('site/plots.mjs').replace(/^export function /gm, 'function ')+'\n'+read('site/reader.js')+'\n'+
    read('examples/guide/interactions/terms.js');
  if (/<\/script/i.test(script)) throw Error('Unexpected script end');
  const mainLink=`<a class="solid" href="${release}">${downloadIcon}${t.download}</a>`;
  const link=`<a class="more" href="${guide}">${t.guide} ${arrow}</a>`;
  const html=`<!doctype html>
<html lang="${t.language}" id="top">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<meta name="description" content="${esc(t.description)}">
<meta name="theme-color" content="#fcfbf7">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; font-src data:; img-src data:; base-uri 'none'; form-action 'none'">
<title>${t.title}</title>
<link rel="icon" type="image/svg+xml" href="data:image/svg+xml;base64,${Buffer.from(read('pycme/icon.svg')).toString('base64')}">
<style>${assets.css}
${read('site/style.css')}
${read('examples/guide/styles/terms.css')}</style></head>
<body>
<a class="skip" href="#main">${t.skip}</a>
<header><div class="rail"><a class="brand" href="#top" aria-label="pyCME">${mark()}pyCME</a>
  <nav id="nav">${nav.map((id,i)=>`<a href="#${id}">${t.nav[i]}</a>`).join('')}</nav>
  <div class="links"><a href="${other}" id="language" lang="${english?'zh-CN':'en'}" hreflang="${english?'zh-CN':'en'}">${t.other}</a>
    <a href="${repo}">GitHub ${arrow}</a>
    <button id="menu" aria-controls="nav" aria-expanded="false">${t.menu}</button></div></div>
</header>
<main id="main">
<section class="hero" aria-labelledby="title">
  <div class="lead"><h1 id="title">${t.intro[0]}<br>${t.intro[1]}<em>${t.intro[2]}</em></h1>
    <p>${t.subtitle}</p>
    <div class="cta">${mainLink} ${link}</div>
    <small>${t.version}</small>
  </div>
  <figure class="optics">${ring(t.heroAlt,formation(sweep,initial))}
    <figcaption>${t.schematic} · <span id="hero-time">T = ${readouts[0]}</span></figcaption>
    <button class="interactive" id="motion" aria-label="${t.motion[0]}" title="${t.motion[0]}"><span></span></button>
  </figure>
</section>

<section id="physics" class="pair section">
  <figure class="principle" data-stage="2">${mixing(t.diagram)}
    <figcaption>${t.diagramNote}</figcaption></figure>
  <div><p class="eyebrow">${t.physicsLabel}</p><h2>${t.physics}</h2>
    <p>${t.physicsIntro}</p>
    <div class="process">${t.processes.map(([n,p],i)=>`<details${i===2?' open':''}><summary>${n}</summary><p>${p}</p></details>`).join('')}</div>
    <a class="more" href="${guide}#cme">${t.physicsLink} ${arrow}</a>
  </div>
</section>

<section id="sweep" class="tinted"><div class="section">
  <p class="eyebrow">${t.sweepLabel}</p><h2>${t.sweepTitle}</h2><p class="intro">${t.sweepIntro}</p>
  <div class="instrument">
    <div class="interactive" id="stages" role="group" aria-label="${t.sweepLabel}">${stages}</div>
    <div class="telemetry"><span id="segment">${t.stages[3]}</span>
      ${t.readings.map((title,i)=>`<div>${title}<strong>${readouts[i]}</strong></div>`).join('')}
    </div>
    <div class="map-panel interactive">
      <div class="map-heading"><label>${t.map} <select id="map-kind">
        <option value="wave">${t.plots[1]}</option><option value="spectrum">${t.plots[0]}</option>
      </select></label><span id="map-scale"></span></div>
      <div class="evolution-track"><canvas id="evolution" width="${sweep.total.length}" height="${sweep.angles}"
        role="img" aria-label="${t.mapAlt}"></canvas><span id="map-cursor"></span></div>
      <div class="map-axis"><span>0</span><span>${t.axes[2]}</span><span>238</span></div>
    </div>
    ${controls}
    <div class="charts">
      ${plots.map((svg,i)=>`<figure><figcaption>${t.plots[i]} <span>${i?'|u|²':'dB'}</span></figcaption>
        <div id="${i?'waveform':'spectrum'}">${svg}</div><span class="xaxis">${t.axes[i]}</span></figure>`).join('')}
      <figure id="energy"><figcaption>${t.plots[2]}
        <span class="total-key">${t.readings[2]}</span><span class="side-key">${t.readings[3]}</span>
        <span class="alpha-key">${t.alphaAxis}</span></figcaption>
        ${energyPlot(sweep,t.plots[2])}${energyPlot(sweep,t.plots[2],true)}
        <span class="xaxis">${t.axes[2]}</span></figure>
    </div>
  </div>
  <div class="caption"><p>${t.sweepNote}</p><a class="more" href="${guide}#fig-solitonPath">${t.sweepLink} ${arrow}</a></div>
</div></section>
<section id="theory" class="pair section">
  <div><p class="eyebrow">${t.theoryLabel}</p><h2>${t.theoryTitle}</h2><p>${t.theoryIntro}</p>${link}</div>
  <div class="proofs">${summary}</div>
</section>
<section id="work"><div class="section pair">
  <div><p class="eyebrow">${t.workLabel}</p><h2>${t.workTitle}</h2><p>${t.workIntro}</p>
    <div class="features">${list(t.work)}</div>
    <a class="more" href="${guide}#panel">${t.workLink} ${arrow}</a>
  </div>
  <img alt="${t.screen}" src="data:image/png;base64,${screenshot}" loading="lazy" width="1460" height="942">
</div></section>
<section class="section" id="studies">
  <p class="eyebrow">${t.studiesLabel}</p><h2>${t.studiesTitle}</h2><p class="intro">${t.studiesIntro}</p>
  <div class="tabs interactive">${t.studies.map(({title},i)=>`<button aria-controls="E0${i+1}" aria-pressed="${i===0}"><b>E0${i+1}</b> ${title}</button>`).join('')}</div>
  ${studies(t,guide)}
  <h3 class="study-follow">${t.moreTitle}</h3><div class="study-links">${further}</div>
  <aside><h3>${t.limits}</h3><div><p>${t.caution}</p><p>${t.scope}</p><a class="more" href="${guide}#sensitivity">${t.limitsLink} ${arrow}</a></div></aside>
</section>
<section id="applications" class="tinted"><div class="section">
  <h2>${t.applications}</h2><p class="intro">${t.appIntro}</p>
  <div class="uses">${list(t.uses)}</div><a class="more" href="${review}">${t.review} ${arrow}</a>
</div></section>
<section id="download"><div class="section pair">
  <div><h2>${t.start}</h2><p>${t.get}</p><div class="cta">${mainLink} ${link}</div>
    <small>${t.book}</small></div>
  <div><p>${t.gpu}</p>
    <details id="gpu-requirements">
      <summary>${t.gpuTitle}</summary>
      <p>${t.gpuModels}</p>
      <table>
        <thead><tr>${t.gpuHeaders.map(title=>`<th scope="col">${esc(title)}</th>`).join('')}</tr></thead>
        <tbody>${gpuRows}</tbody>
      </table>
      <p>${t.gpuMethods}</p>
      <p>${t.gpuModes}<br>${modeCounts.join(english?', ':'、')}</p>
      <p><a href="${repo}/blob/main/${english?'docs/en/cuda.md':'docs/cuda.md'}">${t.gpuGuide} ${arrow}</a></p>
    </details>
    <p>${t.verify} <a href="${repo}/blob/main/tools/windows-components.txt">${english?'Windows component terms':'Windows 第三方组件条款'} ${arrow}</a></p>
    <p class="downloadLinks"><a href="${repo}/blob/main/${english?'README.md':'README_zh.md'}">${t.source} ${arrow}</a>
    <a href="${repo}/releases">${t.versions} ${arrow}</a></p>
  </div>
</div></section>
</main>
<footer><div class="rail"><a class="brand" href="#top">${mark()}pyCME</a><a href="${repo}/blob/main/LICENSE">${t.license}</a><a href="${repo}">GitHub</a><a href="#top">${t.back} ↑</a></div>
<div class="legal">${assets.notices}</div></footer>
${termDefinitions(english)}
<script type="application/json" id="study-data">${JSON.stringify(state).replaceAll('<','\\u003c')}</script>
<script type="module">${script}</script>
</body></html>
`;
  const destination=join(root,'build/site',target);
  mkdirSync(join(destination,'..'),{recursive:true});
  const page=html.replace(/<main id="main">[\s\S]*?<\/main>/,main=>annotateTerms(main,english));
  writeFileSync(destination,page);
  console.log(target,Buffer.byteLength(page),'bytes');
}

home('en');
home('zh');
