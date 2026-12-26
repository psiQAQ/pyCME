(() => {
  'use strict';
  const find=id=>document.getElementById(id);
  const en=document.documentElement?.lang==='en';
  const alternate=find('switch-language');
  const otherBook=alternate?.getAttribute('href')?.split('#')[0];
  const nav=[...document.querySelectorAll('nav a[href^="#"]')];
  const chapters=nav.map(link=>find(link.hash.slice(1)));
  const search=find('search'), results=find('results'), catalog=find('catalog');
  const mobile=matchMedia('(max-width: 880px)');
  let expanded=false, current=0;

  function menu(open) {
    catalog.classList.toggle('visible',open);
    find('contents').setAttribute('aria-expanded',String(open));
  }
  function mark(index) {
    current=index;
    for (const a of nav) a.removeAttribute('aria-current');
    const link=nav[index];
    link.setAttribute('aria-current','location');
    if(otherBook) {
      // Scrolling through the expanded book can leave the URL at an earlier chapter.
      const hash=location.hash;
      const stale=expanded && (index!==0 || hash) && find(hash.slice(1))?.closest('section')!==chapters[index];
      alternate.setAttribute('href',otherBook+(stale ? link.hash : hash));
    }
    if (!mobile.matches && !search.value) {
      const y=link.getBoundingClientRect();
      const bounds=catalog.getBoundingClientRect();
      if (y.top<bounds.top+92 || y.bottom>bounds.bottom-25)
        catalog.scrollTop+=y.top-bounds.top-bounds.height*.4;
    }
    for (const [key,other] of [['prev',nav[index-1]],['next',nav[index+1]]]) {
      const a=find(key);
      a.hidden=!other;
      if (other) {
        a.href=other.hash;
        a.textContent=key==='prev'?'← '+other.textContent:other.textContent+' →';
      }
    }
  }
  function updateProgress() {
    if (expanded) {
      let index=0;
      for (let i=0;i<chapters.length;i++) if (chapters[i].getBoundingClientRect().top<130) index=i;
      if(index!==current) mark(index);
    }
    const max=document.documentElement.scrollHeight-innerHeight;
    find('progress-bar').style.width=100*(max>0?Math.min(1,Math.max(0,scrollY/max)):1)+'%';
  }
  function openTarget(target) {
    const section=target?.closest('section') || chapters[0];
    const index=chapters.indexOf(section);
    for(let node=target;node && node!==section;node=node.parentElement) {
      if(node.localName==='details') node.open=true;
    }
    find('book').classList.toggle('single',!expanded);
    chapters.forEach(ch=>ch.classList.toggle('current',ch===section));
    document.body.classList.toggle('interior',index!==0 && !expanded);
    find('allChapters').hidden=false;
    find('allChapters').textContent=en
      ? (expanded?'Chapter view':'Full book') : (expanded?'按章阅读':'展开全书');
    find('allChapters').setAttribute('aria-pressed',String(expanded));
    find('pager').hidden=expanded;
    mark(index);
    menu(false);
    if (target && target.closest('section')) {
      const visibleTarget=target.classList.contains('anchor')?target.nextElementSibling:target;
      if (visibleTarget.matches('details')) visibleTarget.open=true;
      visibleTarget.scrollIntoView({block:'start'});
      if (!visibleTarget.matches('a, button, input, select, details')) visibleTarget.tabIndex=-1;
      visibleTarget.focus({preventScroll:true});
    } else if (target===find('book')) {
      target.focus();
    } else scrollTo(0,0);
    updateProgress();
  }
  function go() { openTarget(find(location.hash.slice(1))); }
  find('contents').onclick=()=>menu(!catalog.classList.contains('visible'));
  find('allChapters').onclick=()=>{
    expanded=!expanded;
    const anchor=chapters[current];
    history.replaceState(null,'','#'+anchor.id);
    openTarget(anchor);
  };
  window.addEventListener('hashchange',go);
  document.addEventListener('click',e=>{
    const a=e.target.closest('a[href^="#"]');
    if (!a || e.defaultPrevented || e.ctrlKey || e.metaKey || e.shiftKey) return;
    if (a.hash===location.hash) { e.preventDefault(); go(); }
  });
  window.addEventListener('scroll',updateProgress,{passive:true});
  window.addEventListener('resize',updateProgress);
  mobile.addEventListener('change',()=>menu(false));

  // Index once. The mathematical presentation is excluded in favour of its TeX source.
  const index=[];
  for (const ch of chapters) {
    const heading=ch.querySelector('h2');
    const chapter=en ? [...heading.childNodes].map(n=>n.textContent.trim()).join(' ') : heading.textContent;
    const nodes=ch.querySelectorAll('h2,h3,h4,p,li,summary,tr,.equation');
    for (const node of nodes) {
      if (node.closest('figure') || (node.matches('li') && node.querySelector('p'))) continue;
      const name=node.id || (node.id=ch.id+'-p'+index.length);
      const parts=[];
      const walker=document.createTreeWalker(node,NodeFilter.SHOW_TEXT);
      while (walker.nextNode()) {
        const n=walker.currentNode;
        if (n.parentElement.localName==='annotation' || !n.parentElement.closest('.katex-html,math,.copy,.number')) parts.push(n.textContent);
      }
      const text=(node===heading ? chapter : parts.join('')).trim().replace(/\s+/g,' ');
      index.push({ name, text, lower:text.toLowerCase(), chapter });
    }
  }
  function filter() {
    const query=search.value.trim().toLowerCase();
    results.replaceChildren();
    results.hidden=!query;
    catalog.querySelector('nav').hidden=Boolean(query);
    find('search-count').textContent='';
    if(!query) { mark(current); return; }
    const matches=index.filter(item=>item.lower.includes(query));
    find('search-count').textContent=en
      ? (matches.length ? matches.length+(matches.length===1?' match':' matches') : 'No matches. Try a shorter term.')
      : (matches.length ? '共 '+matches.length+' 处' : '没有结果，请缩短关键词');
    for (const hit of matches) {
      const a=document.createElement('a');
      const b=document.createElement('b');
      const m=document.createElement('mark');
      const i=hit.lower.indexOf(query);
      a.href='#'+hit.name;
      b.textContent=hit.chapter;
      m.textContent=hit.text.slice(i,i+query.length);
      a.append(b,(i>14?'…':'')+hit.text.slice(Math.max(0,i-14),i),m,hit.text.slice(i+query.length,i+query.length+35));
      results.append(a);
    }
    catalog.scrollTop=0;
  }
  search.addEventListener('input',filter);
  document.addEventListener('keydown',e=>{
    if(e.key==='Escape') { search.value=''; filter(); menu(false); }
    if(e.key==='Enter' && e.target===search && !e.isComposing) results.querySelector('a')?.click();
    if(e.key==='/' && !e.ctrlKey && !e.metaKey && !e.target.matches('input,textarea,select')){
      e.preventDefault();menu(true);search.focus();
    }
  });
  document.addEventListener('click',async e=>{
    const copy=e.target.closest('.copy');
    if(!copy)return;
    const tex=copy.closest('.equation').querySelector('annotation').textContent;
    try{
      await navigator.clipboard.writeText(tex);
      find('announcement').textContent=en?'LaTeX copied':'已复制 LaTeX';
      setTimeout(()=>{find('announcement').textContent='';},1800);
    } catch { window.prompt(en?'Copy the LaTeX below':'复制这段 LaTeX',tex); }
  });

  let folded=null;
  function preparePrint() {
    if(folded!==null)return;
    folded=Array.from(document.querySelectorAll('article details:not([open])'));
    for(const d of folded)d.open=true;
    for (const control of document.querySelectorAll('figure select,figure input:not([type=range])')) {
      const value=document.createElement('span');
      value.className='paper-value';
      value.textContent=control.tagName==='SELECT'?control.selectedOptions[0]?.textContent:
        control.type==='checkbox'?(control.checked?'☑':'☐'):control.value;
      control.after(value);
    }
    // Chromium can fire beforeprint while the screen layout is still active.
    // Measure only the mathematical ink, with the same base size as the paper.
    document.body.classList.add('preparing-print');
    const widths = Array.from(document.querySelectorAll('.equation'), row => {
      const bases = row.querySelectorAll('.katex-html > .base');
      const width = Array.from(bases).reduce((sum, el) => sum + el.getBoundingClientRect().width, 0);
      return [row, width];
    });
    document.body.classList.remove('preparing-print');
    for (const [row, width] of widths) {
      row.style.setProperty('--fit', String(Math.min(1, 560 / Math.max(1, width))));
    }
  }
  function restore() {
    for(const d of folded||[])d.open=false;
    folded=null;
    document.querySelectorAll('.paper-value').forEach(el=>el.remove());
  }
  find('printBook').onclick=()=>window.print();
  window.addEventListener('beforeprint',preparePrint);
  window.addEventListener('afterprint',restore);
  go();
  document.fonts.ready.then(()=>{ if (location.hash && !window.scrollY) go(); });
})();
