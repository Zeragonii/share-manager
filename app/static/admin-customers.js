(() => {
  const cards = [...document.querySelectorAll('.customer-card')];
  const search = document.getElementById('customer-search');
  const sort = document.getElementById('customer-sort');
  const packageFilter = document.getElementById('customer-package-filter');
  const activityFilter = document.getElementById('customer-activity-filter');
  const filterPanel = document.getElementById('customer-filter-panel');
  const filterToggle = document.getElementById('customer-filter-toggle');
  const filterClose = document.getElementById('customer-filter-close');
  const filterDone = document.getElementById('customer-filter-done');
  const filterReset = document.getElementById('customer-filter-reset');
  const filterBackdrop = document.getElementById('customer-filter-sheet-backdrop');
  const filterActiveCount = document.getElementById('customer-filter-active-count');
  const list = document.querySelector('.customer-list');
  const filterButtons = [...document.querySelectorAll('.customer-filter')];
  const empty = document.getElementById('customer-filter-empty');
  let currentStatus = 'all';
  let currentPackage = 'all';
  let currentActivity = 'all';

  if (packageFilter) {
    const packages = new Map();
    cards.forEach(card => {
      const key = card.dataset.package || '';
      const label = card.dataset.packageLabel || '';
      if (key && label && !packages.has(key)) packages.set(key, label);
    });
    [...packages.entries()].sort((a,b) => a[1].localeCompare(b[1])).forEach(([key,label]) => {
      const option = document.createElement('option');
      option.value = key;
      option.textContent = label;
      packageFilter.appendChild(option);
    });
  }

  function setFilterSheet(open) {
    if (!filterPanel || !filterToggle) return;
    filterPanel.classList.toggle('mobile-open', open);
    filterToggle.setAttribute('aria-expanded', open ? 'true' : 'false');
    if (filterBackdrop) filterBackdrop.hidden = !open;
    document.body.classList.toggle('customer-filter-sheet-open', open);
  }

  function updateActiveFilterCount() {
    let active = 0;
    if (currentStatus !== 'all') active += 1;
    if (currentPackage !== 'all') active += 1;
    if (currentActivity !== 'all') active += 1;
    if ((sort?.value || 'expiry-asc') !== 'expiry-asc') active += 1;
    if (filterActiveCount) {
      filterActiveCount.textContent = active;
      filterActiveCount.hidden = active === 0;
    }
  }

  const counts = {all: cards.length, active: 0, grace: 0, suspended: 0, cancelled: 0, exempt: 0};
  cards.forEach(card => {
    const status = card.dataset.status;
    if (Object.prototype.hasOwnProperty.call(counts, status)) counts[status] += 1;
  });
  document.querySelectorAll('.filter-count').forEach(node => {
    node.textContent = counts[node.dataset.count] ?? 0;
  });

  const statusRank = {grace: 0, active: 1, suspended: 2, cancelled: 3, exempt: 4};

  function sortCards() {
    const mode = sort?.value || 'expiry-asc';
    const sorted = [...cards].sort((a, b) => {
      const nameA = a.dataset.name || '';
      const nameB = b.dataset.name || '';
      const expiryA = a.dataset.expiry || '';
      const expiryB = b.dataset.expiry || '';
      if (mode === 'name-asc') return nameA.localeCompare(nameB);
      if (mode === 'name-desc') return nameB.localeCompare(nameA);
      if (mode === 'last-streamed-desc') {
        const aDate = a.dataset.lastStreamed || '';
        const bDate = b.dataset.lastStreamed || '';
        if (!aDate && !bDate) return nameA.localeCompare(nameB);
        if (!aDate) return 1;
        if (!bDate) return -1;
        return bDate.localeCompare(aDate) || nameA.localeCompare(nameB);
      }
      if (mode === 'activity-desc' || mode === 'activity-asc') {
        const diff = Number(a.dataset.watchTime30d || 0) - Number(b.dataset.watchTime30d || 0);
        return (mode === 'activity-desc' ? -diff : diff) || nameA.localeCompare(nameB);
      }
      if (mode === 'status') {
        const rank = (statusRank[a.dataset.status] ?? 99) - (statusRank[b.dataset.status] ?? 99);
        return rank || nameA.localeCompare(nameB);
      }
      // Blank expiry dates always sort last. ISO dates are safely lexicographically sortable.
      if (!expiryA && !expiryB) return nameA.localeCompare(nameB);
      if (!expiryA) return 1;
      if (!expiryB) return -1;
      const cmp = expiryA.localeCompare(expiryB);
      return (mode === 'expiry-desc' ? -cmp : cmp) || nameA.localeCompare(nameB);
    });
    sorted.forEach(card => list.appendChild(card));
  }

  function applyFilters() {
    sortCards();
    const query = (search.value || '').trim().toLowerCase();
    let visible = 0;
    cards.forEach(card => {
      const statusMatch = currentStatus === 'all' || card.dataset.status === currentStatus;
      const textMatch = !query || (card.dataset.search || '').includes(query);
      const packageMatch = currentPackage === 'all' || card.dataset.package === currentPackage;
      const last = card.dataset.lastStreamed ? new Date(card.dataset.lastStreamed) : null;
      const daysAgo = last ? (Date.now() - last.getTime()) / 86400000 : Infinity;
      const activityMatch = currentActivity === 'all'
        || (currentActivity === 'watching' && card.dataset.watching === '1')
        || (currentActivity === '7d' && daysAgo <= 7)
        || (currentActivity === '30d' && daysAgo <= 30)
        || (currentActivity === 'inactive30' && daysAgo > 30 && daysAgo !== Infinity)
        || (currentActivity === 'inactive90' && daysAgo > 90 && daysAgo !== Infinity)
        || (currentActivity === 'never' && !last && card.dataset.tautulli === '1');
      const show = statusMatch && textMatch && packageMatch && activityMatch;
      card.hidden = !show;
      if (show) visible += 1;
    });
    empty.hidden = visible !== 0;
    updateActiveFilterCount();
  }

  filterButtons.forEach(button => button.addEventListener('click', () => {
    currentStatus = button.dataset.status;
    filterButtons.forEach(item => item.classList.toggle('active', item === button));
    applyFilters();
  }));
  search.addEventListener('input', applyFilters);
  sort?.addEventListener('change', applyFilters);
  packageFilter?.addEventListener('change', () => { currentPackage = packageFilter.value; applyFilters(); });
  activityFilter?.addEventListener('change', () => { currentActivity = activityFilter.value; applyFilters(); });
  filterToggle?.addEventListener('click', () => setFilterSheet(true));
  filterClose?.addEventListener('click', () => setFilterSheet(false));
  filterDone?.addEventListener('click', () => setFilterSheet(false));
  filterBackdrop?.addEventListener('click', () => setFilterSheet(false));
  filterReset?.addEventListener('click', () => {
    currentStatus = 'all'; currentPackage = 'all'; currentActivity = 'all';
    filterButtons.forEach(item => item.classList.toggle('active', item.dataset.status === 'all'));
    if (packageFilter) packageFilter.value = 'all';
    if (activityFilter) activityFilter.value = 'all';
    if (sort) sort.value = 'expiry-asc';
    applyFilters();
  });
  document.addEventListener('keydown', event => { if (event.key === 'Escape') setFilterSheet(false); });
  applyFilters();

  const bulkForm = document.getElementById('bulk-customer-form');
  const bulkAction = document.getElementById('bulk-action');
  const bulkStatusField = document.getElementById('bulk-status-field');
  const bulkPackageField = document.getElementById('bulk-package-field');
  const bulkStartField = document.getElementById('bulk-start-field');
  const bulkApply = document.getElementById('bulk-apply');
  const bulkCount = document.getElementById('bulk-selected-count');
  const bulkSelectAll = document.getElementById('bulk-select-all');
  const bulkHelp = document.getElementById('bulk-help');
  const bulkCreditsField = document.getElementById('bulk-credits-field');
  const bulkCredits = document.getElementById('bulk-credits');
  const bulkCreditReasonField = document.getElementById('bulk-credit-reason-field');
  const bulkCreditReason = document.getElementById('bulk-credit-reason');
  const bulkCreditSummary = document.getElementById('bulk-credit-summary');
  const selectionBoxes = [...document.querySelectorAll('.customer-select-checkbox')];

  function selectedBoxes() { return selectionBoxes.filter(box => box.checked); }
  function creditAction(action) { return action === 'grant_credits' || action === 'grant_month_credits'; }
  function creditPreview(action) {
    const boxes = selectedBoxes();
    if (action === 'grant_credits') {
      const amount = Number(bulkCredits.value);
      const valid = Number.isInteger(amount) && amount >= 1 && amount <= 2147483647;
      return {eligible: valid ? boxes.length : 0, total: valid ? amount * boxes.length : 0, skipped: 0};
    }
    const costs = boxes.map(box => Number(box.closest('.customer-card').dataset.monthCreditCost || 0)).filter(cost => cost > 0);
    return {eligible: costs.length, total: costs.reduce((sum, cost) => sum + cost, 0), skipped: boxes.length - costs.length};
  }
  function updateBulkSelection() {
    if (!bulkForm) return;
    const count = selectedBoxes().length;
    bulkForm.hidden = count === 0;
    if (bulkCount) bulkCount.textContent = count;
    if (bulkSelectAll) bulkSelectAll.disabled = count === selectionBoxes.length;
    if (bulkApply) {
      bulkApply.disabled = count === 0 || !bulkAction?.value;
      if (creditAction(bulkAction?.value)) {
        const preview = creditPreview(bulkAction.value);
        bulkApply.disabled = !preview.eligible || !bulkCreditReason.value.trim();
        bulkApply.textContent = `Grant credits to ${preview.eligible} customer(s)`;
        bulkCreditSummary.hidden = false;
        bulkCreditSummary.textContent = `Estimated total: ${preview.total.toLocaleString()} credits across ${preview.eligible} customer(s)` + (preview.skipped ? `; ${preview.skipped} will be skipped (no redeemable tier).` : '.');
      } else {
        bulkApply.textContent = 'Apply to selected';
        bulkCreditSummary.hidden = true;
      }
    }
    cards.forEach(card => card.classList.toggle('customer-selected', !!card.querySelector('.customer-select-checkbox:checked')));
  }

  function updateBulkAction() {
    if (!bulkAction) return;
    const action = bulkAction.value;
    if (bulkStatusField) bulkStatusField.hidden = action !== 'status';
    if (bulkPackageField) bulkPackageField.hidden = action !== 'package';
    if (bulkStartField) bulkStartField.hidden = action !== 'package';
    if (bulkCreditsField) {
      bulkCreditsField.hidden = action !== 'grant_credits';
      bulkCredits.disabled = action !== 'grant_credits';
      bulkCredits.required = action === 'grant_credits';
    }
    if (bulkCreditReasonField) {
      bulkCreditReasonField.hidden = !creditAction(action);
      bulkCreditReason.disabled = !creditAction(action);
      bulkCreditReason.required = creditAction(action);
    }
    if (bulkHelp) {
      bulkHelp.textContent = action === 'package'
        ? 'Changing package creates a new billing period for every selected customer using the chosen start date.'
        : action === 'archive'
          ? 'Only Cancelled, non-exempt customers can be archived. Any others in the selection will be skipped.'
          : action === 'reconcile'
            ? 'Runs the normal idempotent Plex reconciliation for every selected customer with a Plex identity.'
            : action === 'status'
              ? 'Updates the selected customers using the same status and Plex reconciliation rules as individual changes.'
              : creditAction(action)
                 ? 'Adds spendable credits only, without changing billing dates. One-month grants use the current tier redemption cost; customers without a redeemable tier are skipped in that mode.'
                 : 'Select an action to apply it to all checked customers.';
    }
    updateBulkSelection();
  }

  selectionBoxes.forEach(box => box.addEventListener('change', updateBulkSelection));
  bulkSelectAll?.addEventListener('click', () => {
    selectionBoxes.forEach(box => box.checked = true);
    updateBulkSelection();
  });
  document.getElementById('bulk-select-visible')?.addEventListener('click', () => {
    cards.filter(card => !card.hidden).forEach(card => { const box = card.querySelector('.customer-select-checkbox'); if (box) box.checked = true; });
    updateBulkSelection();
  });
  document.getElementById('bulk-clear')?.addEventListener('click', () => {
    selectionBoxes.forEach(box => box.checked = false);
    updateBulkSelection();
  });
  bulkAction?.addEventListener('change', updateBulkAction);
  bulkCredits?.addEventListener('input', updateBulkSelection);
  bulkCreditReason?.addEventListener('input', updateBulkSelection);
  bulkForm?.addEventListener('submit', event => {
    const count = selectedBoxes().length;
    const action = bulkAction?.value || '';
    let message = `Apply this bulk action to ${count} customer${count === 1 ? '' : 's'}?`;
    if (action === 'package') message = `Change package and start a new billing period for ${count} selected customer${count === 1 ? '' : 's'}?`;
    if (action === 'archive') message = `Archive all eligible customers among the ${count} selected customer${count === 1 ? '' : 's'}? Historical data will be preserved.`;
    if (creditAction(action)) {
      const preview = creditPreview(action);
      if (!preview.eligible || !bulkCreditReason.value.trim()) { event.preventDefault(); return; }
      message = `Grant an estimated ${preview.total.toLocaleString()} account credits across ${preview.eligible} of ${count} selected customer(s)?`;
      if (preview.skipped) message += ` ${preview.skipped} customer(s) have no redeemable tier and will be skipped.`;
      message += ' Credits will be added to their balances, not directly to their subscription expiry.';
    }
    if (!confirm(message)) event.preventDefault();
    else if (creditAction(action)) bulkApply.disabled = true;
  });
  updateBulkAction();

  async function liveLoop() {
    let delay = 10000;
    try {
      const response = await fetch('/api/tautulli/live', {cache:'no-store'});
      if (response.ok) {
        const data = await response.json();
        delay = Math.max(10000, Number(data.refresh_seconds || 10) * 1000);
        if (data.enabled) {
          const byCustomer = new Map((data.sessions || []).filter(s => s.customer_id).map(s => [String(s.customer_id), s]));
          cards.forEach(card => {
            const session = byCustomer.get(card.dataset.customerId);
            card.dataset.watching = session ? '1' : '0';
            card.querySelectorAll('[data-live-customer]').forEach(node => {
              const live = node.querySelector('.tautulli-live-label');
              const cached = node.querySelector('.tautulli-cached-label');
              if (live) {
                live.hidden = !session;
                const title = live.querySelector('.tautulli-live-title');
                if (title && session) title.textContent = session.title || '';
              }
              if (cached) cached.hidden = !!session;
              if (node.classList.contains('customer-mobile-activity')) {
                if (!node.dataset.cachedText) node.dataset.cachedText = node.textContent;
                node.textContent = session ? `● Watching now · ${session.title || ''}` : node.dataset.cachedText;
                node.classList.toggle('watching-now', !!session);
              }
            });
          });
          if (currentActivity === 'watching') applyFilters();
        }
      }
    } catch (_) {}
    setTimeout(liveLoop, delay);
  }
  liveLoop();
})();


document.querySelectorAll('.customer-mobile-summary').forEach(button => {
  button.addEventListener('click', () => {
    const card = button.closest('.customer-card');
    const expanded = card.classList.toggle('mobile-expanded');
    button.setAttribute('aria-expanded', expanded ? 'true' : 'false');
  });
});

function generatePortalPassword(target) {
  if (!target) return;
  const chars = 'ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789';
  const values = new Uint32Array(12);
  crypto.getRandomValues(values);
  target.value = Array.from(values, value => chars[value % chars.length]).join('');
}

document.querySelectorAll('.portal-generate-password').forEach(button => {
  button.addEventListener('click', () => generatePortalPassword(document.getElementById(button.dataset.target)));
});

document.querySelectorAll('.portal-enable-details').forEach(details => {
  details.addEventListener('toggle', () => {
    if (!details.open) return;
    const target = details.querySelector('[data-portal-password]');
    if (target && !target.value) generatePortalPassword(target);
  });
});

document.querySelectorAll('dialog.customer-modal').forEach(dialog => {
  dialog.addEventListener('click', event => {
    const rect = dialog.getBoundingClientRect();
    const inside = event.clientX >= rect.left && event.clientX <= rect.right && event.clientY >= rect.top && event.clientY <= rect.bottom;
    if (!inside) dialog.close();
  });
});
