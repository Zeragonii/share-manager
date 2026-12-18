(() => {
  const thread = document.querySelector('[data-live-ticket-thread]');
  if (!thread) return;
  let after = Number(thread.dataset.lastMessageId || 0);
  let inFlight = false;
  const statusEl = document.querySelector('[data-live-ticket-status]');
  const priorityEl = document.querySelector('[data-live-ticket-priority]');
  const updatedEl = document.querySelector('[data-live-ticket-updated]');

  function updateBadge(el, prefix, value, label) {
    if (!el) return;
    [...el.classList].filter(c => c.startsWith(prefix)).forEach(c => el.classList.remove(c));
    el.classList.add(prefix + value);
    el.textContent = label;
  }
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
    if (msg.attachments && msg.attachments.length) { const box=document.createElement('div'); box.className='ticket-attachments'; msg.attachments.forEach(a=>{ const link=document.createElement('a');link.className='ticket-attachment'+(a.mime.startsWith('image/')?' image':'');link.href=a.url;link.target='_blank';link.rel='noopener'; if(a.mime.startsWith('image/')){const img=document.createElement('img');img.src=a.url;img.alt=a.name;img.loading='lazy';link.append(img);} else {const icon=document.createElement('span');icon.className='ticket-attachment-icon';icon.textContent='📎';link.append(icon);} const meta=document.createElement('span');const strong=document.createElement('strong');strong.textContent=a.name;const small=document.createElement('small');small.textContent=(a.size/1024).toFixed(1)+' KB';meta.append(strong,small);link.append(meta);box.append(link);});article.append(box);}
    if (msg.internal) {
      const note = document.createElement('small');
      note.textContent = 'Not visible to customer';
      article.append(note);
    }
    thread.append(article);
    requestAnimationFrame(() => article.classList.remove('ticket-message-new'));
  }
  async function poll() {
    if (document.visibilityState !== 'visible' || inFlight) return;
    inFlight = true;
    try {
      const response = await fetch(`/api/admin/tickets/${encodeURIComponent(thread.dataset.ticketReference)}/updates?after=${after}`, {credentials:'same-origin', cache:'no-store'});
      if (!response.ok) return;
      const data = await response.json();
      (data.messages || []).forEach(appendMessage);
      if (data.latest_message_id) after = Math.max(after, Number(data.latest_message_id));
      if (data.ticket) {
        updateBadge(statusEl, 'status-', data.ticket.status, data.ticket.status_label);
        updateBadge(priorityEl, 'priority-', data.ticket.priority, data.ticket.priority_label);
        if (updatedEl) updatedEl.textContent = data.ticket.updated_label || 'just now';
      }
    } catch (_) {} finally { inFlight = false; }
  }
  poll();
  setInterval(poll, 5000);
  document.addEventListener('visibilitychange', () => { if (document.visibilityState === 'visible') poll(); });
})();
