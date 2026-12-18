(() => {
  const form = document.getElementById('stream-limit-filter-sheet');
  const toggle = document.querySelector('.stream-filter-toggle');
  if (toggle && form) {
    toggle.addEventListener('click', () => {
      const open = form.classList.toggle('mobile-open');
      toggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    });
  }

  const pad = n => String(n).padStart(2, '0');
  const fmt = d => `${d.getFullYear()}-${pad(d.getMonth()+1)}-${pad(d.getDate())}`;
  document.querySelectorAll('.stream-range').forEach(button => {
    button.addEventListener('click', () => {
      if (!form) return;
      const from = form.querySelector('input[name="date_from"]');
      const to = form.querySelector('input[name="date_to"]');
      const days = button.dataset.days;
      if (days === 'all') {
        from.value = '';
        to.value = '';
      } else {
        const end = new Date();
        const start = new Date(end);
        if (days === '0') {
          // today only
        } else {
          start.setDate(start.getDate() - (Number(days) - 1));
        }
        from.value = fmt(start);
        to.value = fmt(end);
      }
      form.submit();
    });
  });
})();
