/* Declarative controls for server-rendered and dynamically created UI.
 * Data attributes carry inert values, never executable code.
 */
(() => {
  document.addEventListener('submit', event => {
    const message = event.submitter?.dataset.confirm ?? event.target.dataset.confirm;
    if (message && !window.confirm(message)) event.preventDefault();
  });

  document.addEventListener('change', event => {
    const control = event.target;
    if (control.matches('[data-auto-submit]') && control.form) control.form.requestSubmit();
  });

  document.addEventListener('click', async event => {
    const control = event.target.closest('[data-dialog-open], [data-dialog-close], [data-copy-from]');
    if (!control) return;
    event.preventDefault();
    if (control.hasAttribute('data-dialog-open')) {
      const dialog = document.getElementById(control.dataset.dialogOpen);
      if (dialog instanceof HTMLDialogElement && !dialog.open) dialog.showModal();
    } else if (control.hasAttribute('data-dialog-close')) {
      control.closest('dialog')?.close();
    } else {
      const source = document.getElementById(control.dataset.copyFrom);
      if (!source) return;
      const previous = control.textContent;
      try {
        await navigator.clipboard.writeText(source.value ?? source.textContent);
        control.textContent = 'Copied';
      } catch (_) {
        control.textContent = 'Copy failed';
      }
      window.setTimeout(() => { control.textContent = previous; }, 1500);
    }
  });
})();
