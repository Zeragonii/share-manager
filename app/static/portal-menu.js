(() => {
 const open=document.getElementById('portal-menu-toggle'), menu=document.getElementById('portal-mobile-menu'), close=document.getElementById('portal-menu-close'), backdrop=document.getElementById('portal-menu-backdrop');
 if(!open||!menu||!backdrop) return;
 const setOpen=(value)=>{ menu.classList.toggle('open',value); menu.setAttribute('aria-hidden',String(!value)); open.setAttribute('aria-expanded',String(value)); backdrop.hidden=!value; document.body.classList.toggle('portal-menu-open',value); };
 open.addEventListener('click',()=>setOpen(true)); close?.addEventListener('click',()=>setOpen(false)); backdrop.addEventListener('click',()=>setOpen(false));
 document.addEventListener('keydown',e=>{if(e.key==='Escape')setOpen(false)});
})();
