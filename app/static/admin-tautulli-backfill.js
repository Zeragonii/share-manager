(() => {
  const card = document.getElementById('tautulli-backfill-card');
  if (!card) return;
  const state = document.getElementById('tautulli-backfill-state');
  const bar = document.getElementById('tautulli-backfill-bar');
  const rows = document.getElementById('tautulli-backfill-rows');
  const rowsLabel = document.getElementById('tautulli-backfill-rows-label');
  const customers = document.getElementById('tautulli-backfill-customers');
  const targets = document.getElementById('tautulli-backfill-targets');
  const error = document.getElementById('tautulli-backfill-error');
  const update = async () => {
    try {
      const response = await fetch('/api/tautulli/backfill', {cache:'no-store', credentials:'same-origin'});
      if (!response.ok) return;
      const data = await response.json();
      const denominatorReady = !!data.total_is_final;
      rows.textContent = denominatorReady ? `${data.progress_rows} / ${data.known_total}` : `${data.cached_rows}`;
      rowsLabel.textContent = denominatorReady ? 'history rows processed' : 'cached history rows';
      customers.textContent = `${data.customers_complete} / ${data.customers_total}`;
      targets.textContent = `${data.targets_measured} / ${data.targets_total}`;
      const percent = denominatorReady && data.known_total ? Math.min(100, (data.progress_rows / data.known_total) * 100) : (data.targets_total ? Math.min(100, (data.targets_measured / data.targets_total) * 100) : 0);
      bar.value = percent;
      state.textContent = data.complete ? 'complete' : (denominatorReady ? 'syncing' : 'scanning');
      state.classList.toggle('active', !!data.complete);
      state.classList.toggle('grace', !data.complete);
      if (data.last_error) { error.textContent = data.last_error; error.classList.remove('hidden'); }
      else { error.textContent = ''; error.classList.add('hidden'); }
      if (!data.complete) window.setTimeout(update, 5000);
    } catch (_) { window.setTimeout(update, 10000); }
  };
  if (state.textContent.trim() !== 'complete') window.setTimeout(update, 2500);
})();
