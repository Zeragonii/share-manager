(() => {
  const list = document.getElementById('portal-live-sessions');
  const count = document.getElementById('portal-live-count');
  const status = document.getElementById('portal-live-status');
  if (!list || !count || !status) return;
  const refreshSeconds = Number(list.dataset.refreshSeconds) || 10;

  function element(tag, className, text) {
    const node = document.createElement(tag);
    if (className) node.className = className;
    if (text !== undefined) node.textContent = text;
    return node;
  }
  function hiddenField(name, value) {
    const input = document.createElement('input');
    input.type = 'hidden';
    input.name = name;
    input.value = value;
    return input;
  }
  function sessionCard(session) {
    const key = String(session.session_key || '');
    const article = element('article', 'portal-live-card');
    article.dataset.sessionKey = key;
    const info = element('div');
    const state = (session.state || 'playing').replace(/^./, c => c.toUpperCase());
    info.append(element('strong', '', session.title || 'Unknown title'),
                element('span', '', (session.player || 'Plex player') + ' · ' + state));
    const form = element('form');
    form.method = 'post';
    form.action = '/portal/activity/stop';
    form.dataset.confirm = 'Stop this Plex stream? Playback will end immediately on that device.';
    // Unlike literal Jinja forms, this form is built in the browser.
    const token = document.querySelector('meta[name="sm-csrf-token"]')?.content || '';
    const button = element('button', 'danger small-action', 'Stop stream');
    button.type = 'submit';
    button.disabled = !token || !key;
    form.append(hiddenField('_csrf', token), hiddenField('session_key', key), button);
    article.append(info, form);
    return article;
  }
  async function refresh() {
    try {
      const response = await fetch('/portal/api/activity', {headers: {'Accept':'application/json'}, cache:'no-store'});
      if (response.status === 401) { window.location.href = '/portal/login'; return; }
      if (!response.ok) throw new Error('request failed');
      const data = await response.json();
      const sessions = data.sessions || [];
      count.textContent = `${sessions.length} active`;
      status.textContent = data.stale ? 'Live activity is temporarily unavailable; showing the last known sample.' : '';
      status.classList.toggle('warning', !!data.stale);
      list.replaceChildren(...(sessions.length ? sessions.map(sessionCard) :
        [element('div', 'portal-empty-live', 'Nothing is streaming on your Plex account right now.')]));
    } catch (_) {
      status.textContent = 'Could not refresh live activity.';
      status.classList.add('warning');
    }
  }
  window.setInterval(refresh, Math.max(10, refreshSeconds) * 1000);
})();
