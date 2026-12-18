(() => {
  const status = document.getElementById('push-status');
  if (!status || !('serviceWorker' in navigator) || !('PushManager' in window)) { if(status) status.textContent='Push is not supported by this browser'; return; }
  const b64 = s => { const p='='.repeat((4-s.length%4)%4); const raw=atob((s+p).replace(/-/g,'+').replace(/_/g,'/')); return Uint8Array.from([...raw].map(c=>c.charCodeAt(0))); };
  const registration = () => navigator.serviceWorker.ready;
  async function current(){ return (await registration()).pushManager.getSubscription(); }
  async function refresh(){ const sub=await current(); status.textContent=sub?'Enabled on this device':'Not enabled on this device'; }
  document.getElementById('push-enable').onclick=async()=>{ try { if(Notification.permission==='denied') throw new Error('Notifications are blocked in browser/OS settings'); const key=(await (await smFetch('/portal/api/push/public-key')).json()).public_key; const reg=await registration(); let sub=await reg.pushManager.getSubscription(); if(!sub) sub=await reg.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64(key)}); const r=await smFetch('/portal/api/push/subscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(sub.toJSON())}); if(!r.ok) throw new Error((await r.json()).error||'Subscription failed'); status.textContent='Enabled on this device'; } catch(e){ status.textContent=e.message; } };
  document.getElementById('push-disable').onclick=async()=>{ const sub=await current(); if(!sub){return refresh();} await smFetch('/portal/api/push/unsubscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({endpoint:sub.endpoint})}); await sub.unsubscribe(); refresh(); };
  document.getElementById('push-test').onclick=async()=>{ status.textContent='Sending test…'; const r=await smFetch('/portal/api/push/test',{method:'POST'}); const d=await r.json(); status.textContent=d.ok?`Test sent to ${d.delivered} device(s)`:'No enabled push subscription received the test'; };
  refresh();
})();
