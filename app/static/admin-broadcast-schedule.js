(() => {
  const form=document.getElementById('critical-broadcast-schedule-form');
  const local=document.getElementById('critical-broadcast-local-time');
  const utc=document.getElementById('critical-broadcast-utc-time');
  if(!form||!local||!utc)return;
  form.addEventListener('submit',e=>{
    const d=new Date(local.value);
    if(!local.value||Number.isNaN(d.getTime())){e.preventDefault();return;}
    utc.value=d.toISOString().slice(0,19);
  });
})();
