// One floating definition for the entire document. The description referenced by
// each term remains available to assistive technology even while the card is closed.
(() => {
  const card = document.createElement('div');
  card.className = 'term-card';
  card.hidden = true;
  card.setAttribute('aria-hidden','true');
  document.body.append(card);
  let active, pinned = false, timer;

  function close() {
    clearTimeout(timer);
    active?.classList.remove('term-open');
    active = null;
    pinned = false;
    card.hidden = true;
  }

  function position() {
    if (!active) return;
    const rect = active.getBoundingClientRect();
    const margin = 12;
    if (rect.bottom < 0 || rect.top > innerHeight || !rect.width) return close();
    const left = Math.max(margin, Math.min(rect.left, document.documentElement.clientWidth-card.offsetWidth-margin));
    const below = rect.bottom+8;
    const above = rect.top-card.offsetHeight-8;
    const top = below+card.offsetHeight+margin <= innerHeight ? below : Math.max(margin,above);
    card.style.left = left+'px';
    card.style.top = top+'px';
  }

  function show(term) {
    clearTimeout(timer);
    if (term === active) return;
    close();
    active = term;
    active.classList.add('term-open');
    card.textContent = document.getElementById(term.dataset.term).textContent;
    card.hidden = false;
    position();
  }

  function toggle(term) {
    if (term === active && pinned) return close();
    show(term);
    pinned = true;
  }

  document.addEventListener('pointerover',event=>{
    if (event.pointerType === 'touch') return;
    if (event.target === card) clearTimeout(timer);
    const term = event.target.closest('[data-term]');
    if (term && !pinned) show(term);
  });
  document.addEventListener('pointerout',event=>{
    if (event.pointerType === 'touch' || pinned) return;
    if (event.target === active || event.target === card) timer = setTimeout(close,200);
  });
  document.addEventListener('focusin',event=>{
    const term = event.target.closest('[data-term]');
    if (term) show(term);
    else if (active) close();
  });
  document.addEventListener('focusout',event=>{
    if (event.target === active && !pinned) close();
  });
  document.addEventListener('click',event=>{
    const term = event.target.closest('[data-term]');
    if (term) toggle(term);
    else if (event.target !== card) close();
  });
  document.addEventListener('keydown',event=>{
    if (event.key === 'Escape' && active) {
      event.stopPropagation();
      close();
    } else if ((event.key === 'Enter' || event.key === ' ') && event.target.matches('[data-term]')) {
      event.preventDefault();
      toggle(event.target);
    }
  }, true);
  window.addEventListener('scroll', position, true);
  window.addEventListener('resize',position);
  window.addEventListener('hashchange',close);
  window.addEventListener('beforeprint',close);
})();
