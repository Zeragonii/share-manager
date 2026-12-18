(() => {
  const badges=()=>document.querySelectorAll('[data-portal-support-count]');
  async function refreshSupportCount(){
    if(document.visibilityState!=='visible') return;
    try{
      const r=await fetch('/portal/api/tickets/summary',{credentials:'same-origin',cache:'no-store'});
      if(!r.ok)return; const data=await r.json(); const n=Number(data.unread_count||0);
      badges().forEach(b=>{b.textContent=String(n);b.hidden=n<1;b.closest('.portal-support-link')?.classList.toggle('has-unread',n>0)});
    }catch(_){}
  }
  refreshSupportCount(); const timer=setInterval(refreshSupportCount,10000);
  document.addEventListener('visibilitychange',()=>{if(document.visibilityState==='visible')refreshSupportCount()});
  window.addEventListener('pagehide',()=>clearInterval(timer),{once:true});
})();
