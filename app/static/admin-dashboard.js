(() => {
  const section = document.querySelector('.tautulli-dashboard');
  if (!section) return;
  const counts = [document.getElementById('tautulli-live-count'), document.getElementById('tautulli-live-count-desktop')].filter(Boolean);
  const list = document.getElementById('tautulli-live-sessions');
  const age = document.getElementById('tautulli-live-age');
  const refreshMs = Math.max(10000, Number(section.dataset.liveRefresh || 10) * 1000);
  function node(tag, className, text) {
    const el = document.createElement(tag);
    if (className) el.className = className;
    if (text !== undefined) el.textContent = text;
    return el;
  }
  function sessionRow(session) {
    const row = node('div', 'tautulli-live-row');
    const info = node('div');
    info.append(node('strong', '', session.customer_name || session.username || 'Unknown user'),
                node('span', '', session.title || 'Unknown title'));
    row.append(node('span', 'live-dot'), info, node('small', '', session.state || 'playing'));
    return row;
  }
  async function refresh() {
    try {
      const response = await fetch('/api/tautulli/live', {cache:'no-store'});
      if (!response.ok) throw new Error('live request failed');
      const data = await response.json();
      const sessions = data.sessions || [];
      counts.forEach(node => { node.textContent = sessions.length; });
      if (data.error) age.textContent = 'Live activity unavailable · showing last known state';
      else age.textContent = data.sampled_at ? 'Live sample updated' : '';
      list.replaceChildren(...(sessions.length ? sessions.map(sessionRow) :
        [node('p', 'muted', 'Nobody is streaming right now.')]));
    } catch (_) {
      age.textContent = 'Live activity unavailable';
    }
  }
  refresh();
  setInterval(refresh, refreshMs);
})();
