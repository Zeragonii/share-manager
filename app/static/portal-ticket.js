(() => {
  const thread = document.querySelector('[data-live-ticket-thread]');
  if (!thread) return;
  let after = Number(thread.dataset.lastMessageId || 0);
  let inFlight = false;
  let currentStatus = thread.dataset.ticketStatus;
  const statusEl = document.querySelector('[data-live-ticket-status]');
  const updatedEl = document.querySelector('[data-live-ticket-updated]');

  function appendMessage(msg) {
    const article = document.createElement('article');
    article.className = `ticket-message ${msg.author_type} ticket-message-new`;
    const head = document.createElement('div');
    head.className = 'ticket-message-head';
    const strong = document.createElement('strong');
    strong.textContent = msg.author;
    const time = document.createElement('time');
    time.textContent = msg.created_label || '';
    head.append(strong, time);
    const body = document.createElement('div');
    body.className = 'ticket-message-body';
    body.textContent = msg.body || '';
    article.append(head, body);
    if (msg.attachments && msg.attachments.length) { const box=document.createElement('div'); box.className='ticket-attachments'; msg.attachments.forEach(a=>{ const link=document.createElement('a'); link.className='ticket-attachment'+(a.mime.startsWith('image/')?' image':''); link.href=a.url; link.target='_blank'; link.rel='noopener'; if(a.mime.startsWith('image/')){const img=document.createElement('img');img.src=a.url;img.alt=a.name;img.loading='lazy';link.append(img);} else {const icon=document.createElement('span');icon.className='ticket-attachment-icon';icon.textContent='📎';link.append(icon);} const meta=document.createElement('span'); const strong=document.createElement('strong');strong.textContent=a.name; const small=document.createElement('small');small.textContent=(a.size/1024).toFixed(1)+' KB'; meta.append(strong,small);link.append(meta);box.append(link);}); article.append(box);}
    thread.append(article);
    requestAnimationFrame(() => article.classList.remove('ticket-message-new'));
  }
  function updateStatus(value, label) {
    if (!statusEl) return;
    [...statusEl.classList].filter(c => c.startsWith('status-')).forEach(c => statusEl.classList.remove(c));
    statusEl.classList.add('status-' + value);
    statusEl.textContent = label;
  }
  async function poll() {
    if (document.visibilityState !== 'visible' || inFlight) return;
    inFlight = true;
    try {
      const response = await fetch(`/portal/api/tickets/${encodeURIComponent(thread.dataset.ticketReference)}/updates?after=${after}`, {credentials:'same-origin', cache:'no-store'});
      if (response.status === 401) { window.location.href = '/portal/login'; return; }
      if (!response.ok) return;
      const data = await response.json();
      (data.messages || []).forEach(appendMessage);
      if (data.latest_message_id) after = Math.max(after, Number(data.latest_message_id));
      if (data.ticket) {
        updateStatus(data.ticket.status, data.ticket.status_label);
        if (updatedEl) updatedEl.textContent = data.ticket.updated_label || 'just now';
        if (data.ticket.status !== currentStatus && (data.ticket.status === 'closed' || currentStatus === 'closed')) {
          window.location.reload();
          return;
        }
        currentStatus = data.ticket.status;
      }
    } catch (_) {} finally { inFlight = false; }
  }
  poll();
  setInterval(poll, 5000);
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') poll(); });
})();
