(() => {
  const slot = document.getElementById('portal-news-slot'), toggle = document.getElementById('portal-news-toggle'),
    panel = document.getElementById('portal-news-panel'), dismiss = document.getElementById('portal-news-dismiss'),
    dot = document.getElementById('portal-news-dot'), kicker = document.getElementById('portal-news-kicker'),
    title = document.getElementById('portal-news-title'), body = document.getElementById('portal-news-body');
  if (!slot || !toggle || !panel || !dismiss || !dot || !kicker || !title || !body) return;
  const storageKey = 'sm.portal.news.dismissed.' + slot.dataset.newsCustomer;
  const normalize = value => String(value ?? '').replace(/\r\n?/g, '\n');
  // A content change (including an edit of the same announcement) is new news.
  const signature = b => {
    if (!b) return '';
    const value = JSON.stringify([String(b.id), b.severity, normalize(b.title), normalize(b.body)]);
    let hash = 2166136261;
    for (let i = 0; i < value.length; i++) hash = Math.imul(hash ^ value.charCodeAt(i), 16777619);
    return String(b.id) + ':' + (hash >>> 0).toString(16);
  };
  let current = panel.dataset.newsId ? {id:panel.dataset.newsId, severity:panel.dataset.newsSeverity, title:title.textContent, body:body.textContent} : null;
  let dismissed = '';
  try { dismissed = localStorage.getItem(storageKey) || ''; } catch (_) {}
  let isOpen = false;
  const acknowledged = () => !!current && dismissed === signature(current);
  const autoOpen = () => !!current && !acknowledged() && (slot.dataset.autoNews === 'account' || current.severity === 'critical');
  function setOpen(value) {
    isOpen = value;
    slot.hidden = !value;
    toggle.setAttribute('aria-expanded', String(value));
    toggle.setAttribute('aria-label', value ? 'Hide news' : 'Show news');
    dot.hidden = !current || acknowledged();
  }
  function closeNews(restoreFocus = false) {
    if (current) {
      dismissed = signature(current);
      try { localStorage.setItem(storageKey, dismissed); } catch (_) {}
    }
    setOpen(false);
    if (restoreFocus) toggle.focus();
  }
  function renderBanner(b) {
    current = b;
    const severity = b && ['info','advisory','warning','critical'].includes(b.severity) ? b.severity : 'info';
    panel.className = 'portal-news-banner' + (b ? ' severity-' + severity : '');
    if (b) { panel.dataset.newsId = String(b.id); panel.dataset.newsSeverity = severity; }
    else { delete panel.dataset.newsId; delete panel.dataset.newsSeverity; }
    kicker.textContent = b ? severity.charAt(0).toUpperCase() + severity.slice(1) : 'Service updates';
    title.textContent = b ? b.title : 'No active announcements';
    body.textContent = b ? b.body : 'There are no active service announcements right now.';
  }
  toggle.addEventListener('click', () => isOpen ? closeNews() : setOpen(true));
  dismiss.addEventListener('click', () => closeNews(true));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && isOpen && (slot.contains(document.activeElement) || document.activeElement === toggle)) closeNews(true);
  });
  window.addEventListener('storage', event => {
    if (event.key !== storageKey) return;
    dismissed = event.newValue || '';
    if (acknowledged()) setOpen(false);
    else setOpen(isOpen);
  });
  setOpen(autoOpen());
  let refreshing = false;
  async function refreshBanner() {
    if (refreshing || document.visibilityState !== 'visible') return;
    refreshing = true;
    try {
      // Fetch all severities; auto-expansion still follows the existing severity rules.
      const response = await fetch('/portal/api/news-banner?scope=account', {credentials:'same-origin',cache:'no-store'});
      if (!response.ok) return;
      const data = await response.json(), b = data.banner || null;
      if (signature(current) === signature(b)) return;
      const wasOpen = isOpen;
      renderBanner(b);
      setOpen(b ? (autoOpen() || (wasOpen && !acknowledged())) : false);
    } catch (_) {} finally { refreshing = false; }
  }
  refreshBanner();
  setInterval(refreshBanner, 60000);
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') refreshBanner(); });
})();
