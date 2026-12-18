(() => {
  const body = document.body;
  const toggle = document.querySelector('.mobile-nav-toggle');
  const closeButton = document.querySelector('.aside-close');
  const overlay = document.querySelector('.mobile-nav-overlay');
  const sidebar = document.getElementById('site-sidebar');
  const navLinks = sidebar ? [...sidebar.querySelectorAll('nav a')] : [];
  if (!toggle || !overlay || !sidebar) return;

  function setOpen(open) {
    body.classList.toggle('nav-open', open);
    toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    overlay.hidden = !open;
  }

  toggle.addEventListener('click', () => setOpen(!body.classList.contains('nav-open')));
  overlay.addEventListener('click', () => setOpen(false));
  closeButton?.addEventListener('click', () => setOpen(false));
  navLinks.forEach(link => link.addEventListener('click', () => setOpen(false)));
  document.addEventListener('keydown', event => {
    if (event.key === 'Escape' && body.classList.contains('nav-open')) setOpen(false);
  });
  window.addEventListener('resize', () => {
    if (window.innerWidth > 900 && body.classList.contains('nav-open')) setOpen(false);
  });
})();

(() => {
  const path = window.location.pathname.replace(/\/$/, '') || '/';
  document.querySelectorAll('[data-nav-root]').forEach(link => {
    const root = link.dataset.navRoot;
    const active = root === '/' ? path === '/' : (path === root || path.startsWith(root + '/'));
    link.classList.toggle('active', active);
    if (active) link.setAttribute('aria-current', 'page');
    else link.removeAttribute('aria-current');
  });
})();

(() => {
  const badge = document.querySelector('[data-ticket-count]');
  if (!badge) return;
  let inFlight = false;
  async function refreshTicketCount() {
    if (document.visibilityState !== 'visible' || inFlight) return;
    inFlight = true;
    try {
      const response = await fetch('/api/admin/tickets/summary', {credentials: 'same-origin', cache: 'no-store'});
      if (!response.ok) return;
      const data = await response.json();
      const count = Number(data.active_count || 0);
      const unread = Number(data.unread_count || 0);
      badge.textContent = String(count);
      badge.hidden = count === 0;
      badge.classList.toggle('has-unread', unread > 0);
      badge.setAttribute('aria-label', `${count} active tickets${unread ? `, ${unread} unread` : ''}`);
    } catch (_) {} finally { inFlight = false; }
  }
  refreshTicketCount();
  setInterval(refreshTicketCount, 10000);
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') refreshTicketCount(); });
})();

if ('serviceWorker' in navigator) {
  window.addEventListener('load', () => {
    navigator.serviceWorker.register('/service-worker.js', {scope: '/'}).catch(error => {
      console.warn('Share Manager service worker registration failed:', error);
    });
  });
}
