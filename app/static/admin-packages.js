document.querySelectorAll('.js-toggle').forEach(button => {
  button.addEventListener('click', () => {
    const target = document.getElementById(button.dataset.target);
    if (!target) return;
    target.hidden = !target.hidden;
    const isTierCreate = button.dataset.target.startsWith('tier-create-');
    const isTierEdit = button.dataset.target.startsWith('tier-edit-');
    button.textContent = target.hidden
      ? (isTierCreate ? 'Add billing tier' : (isTierEdit ? 'Edit' : 'Edit package'))
      : 'Close';
  });
});

document.querySelectorAll('.library-form').forEach(async form => {
  const id = form.dataset.integration;
  const selected = JSON.parse(form.dataset.selected || '[]').map(String);
  const box = form.querySelector('.library-list');
  try {
    const response = await fetch(`/api/integrations/${encodeURIComponent(id)}/libraries`);
    if (!response.ok) throw new Error(`HTTP ${response.status}`);
    const libs = await response.json();
    box.replaceChildren();
    libs.forEach(lib => {
      const label = document.createElement('label');
      label.className = 'check';
      const input = document.createElement('input');
      input.type = 'checkbox';
      input.name = 'library_ids';
      input.value = String(lib.id);
      input.checked = selected.includes(String(lib.id));
      const name = document.createElement('span');
      name.className = 'check-name';
      name.textContent = lib.name;
      const type = document.createElement('span');
      type.className = 'check-type';
      type.textContent = lib.type;
      label.append(input, name, type);
      box.appendChild(label);
    });
  } catch (e) {
    box.textContent = 'Could not load libraries. Check the integration connection and retry.';
  }
});
