(() => {
  const form=document.getElementById('news-banner-form');
  const start=document.getElementById('news-start-local'), end=document.getElementById('news-end-local');
  const su=document.getElementById('news-start-utc'), eu=document.getElementById('news-end-utc');
  form?.addEventListener('submit', e => {
    if (!start.value || !end.value) return;
    const sd=new Date(start.value), ed=new Date(end.value);
    if (!(ed > sd)) { e.preventDefault(); alert('End time must be after start time.'); return; }
    su.value=sd.toISOString().replace(/Z$/,''); eu.value=ed.toISOString().replace(/Z$/,'');
  });
  document.querySelectorAll('.js-local-time').forEach(el => { try { el.textContent=new Intl.DateTimeFormat(undefined,{dateStyle:'medium',timeStyle:'short'}).format(new Date(el.dataset.utc)); } catch (_) {} });
})();
