(() => {
 const status=document.getElementById('admin-push-status'); if(!status)return;
 if(!('serviceWorker'in navigator)||!('PushManager'in window)){status.textContent='Push is not supported by this browser';return;}
 const b64=s=>{const p='='.repeat((4-s.length%4)%4),raw=atob((s+p).replace(/-/g,'+').replace(/_/g,'/'));return Uint8Array.from([...raw].map(c=>c.charCodeAt(0)));};
 const reg=()=>navigator.serviceWorker.ready; const cur=async()=> (await reg()).pushManager.getSubscription();
 const refresh=async()=>status.textContent=(await cur())?'Enabled on this device':'Not enabled on this device';
 document.getElementById('admin-push-enable').onclick=async()=>{try{const key=(await(await smFetch('/api/notifications/push/public-key')).json()).public_key;const r=await reg();let sub=await r.pushManager.getSubscription();if(!sub)sub=await r.pushManager.subscribe({userVisibleOnly:true,applicationServerKey:b64(key)});const out=await smFetch('/api/notifications/push/subscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(sub.toJSON())});if(!out.ok)throw new Error((await out.json()).error||'Subscription failed');refresh();}catch(e){status.textContent=e.message;}};
 document.getElementById('admin-push-disable').onclick=async()=>{const sub=await cur();if(sub){await smFetch('/api/notifications/push/unsubscribe',{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({endpoint:sub.endpoint})});await sub.unsubscribe();}refresh();};
 document.getElementById('admin-push-test').onclick=async()=>{status.textContent='Sending test…';const d=await(await smFetch('/api/notifications/push/test',{method:'POST'})).json();status.textContent=d.ok?`Test sent to ${d.delivered} admin device(s)`:'No enabled admin push subscription received the test';}; refresh();
})();
