(() => {
  const customers = JSON.parse(document.getElementById('jf-customer-options').dataset.customers);
  const format = c => `${c.name} — @${c.plex || c.portal || 'no username'}${c.email ? ' · '+c.email : ''}`;
  for (const wrapper of document.querySelectorAll('[data-jf-picker]')) {
    const search = wrapper.querySelector('.jf-search');
    const hidden = wrapper.querySelector('[name="customer_id"]');
    const results = wrapper.querySelector('.jf-results');
    const selection = wrapper.querySelector('.jf-selection');
    const clear = wrapper.querySelector('.jf-clear');
    function draw() {
      const q = search.value.trim().toLocaleLowerCase();
      results.replaceChildren();
      if (!q) { results.hidden = true; return; }
      const candidates = customers.filter(c => [c.name,c.email,c.plex,c.portal].some(v => v.toLocaleLowerCase().includes(q))).slice(0,12);
      for (const c of candidates) {
        const b = document.createElement('button');
        b.type='button'; b.className='jf-result'; b.textContent=format(c);
        b.addEventListener('click', () => {hidden.value=String(c.id); search.value=c.name; selection.textContent='Selected: '+format(c); results.hidden=true;});
        results.appendChild(b);
      }
      if (!candidates.length) {const msg=document.createElement('span');msg.textContent='No matching customers';msg.className='muted';results.appendChild(msg);}
      results.hidden=false;
    }
    search.addEventListener('input', () => {hidden.value='';selection.textContent='No customer selected — save to unlink';draw();});
    search.addEventListener('focus', draw);
    clear.addEventListener('click', () => {hidden.value='';search.value='';selection.textContent='Unlinked (save to apply)';results.hidden=true;});
    document.addEventListener('click', e => {if (!wrapper.contains(e.target)) results.hidden=true;});
  }
})();
