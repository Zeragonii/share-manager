(() => {
  const picker = document.getElementById('payment-customer-picker');
  const search = document.getElementById('payment-customer-search');
  const customerId = document.getElementById('payment-customer');
  const menu = document.getElementById('payment-customer-menu');
  const options = [...menu.querySelectorAll('.customer-picker-option')];
  const empty = menu.querySelector('.customer-picker-empty');
  const amount = document.getElementById('payment-amount');
  const periods = document.getElementById('billing-periods');
  const apply = document.getElementById('apply-payment');
  const preview = document.getElementById('payment-period-preview');
  let selected = null;

  function choose(option) {
    selected = option;
    customerId.value = option.dataset.customerId;
    search.value = option.dataset.label;
    search.setCustomValidity('');
    menu.hidden = true;
    refresh();
  }

  function filterOptions(showAll = false) {
    const query = showAll ? '' : (search.value || '').trim().toLowerCase();
    let visible = 0;
    options.forEach(option => {
      const show = !query || (option.dataset.search || '').includes(query) || (option.dataset.label || '').toLowerCase().includes(query);
      option.hidden = !show;
      if (show) visible += 1;
    });
    empty.hidden = visible !== 0;
    menu.hidden = false;
  }

  function refresh() {
    if (!apply.checked) { preview.textContent = 'Ledger only — this payment will not alter subscription coverage.'; return; }
    if (!selected) { preview.textContent = 'Choose a customer to calculate subscription coverage.'; return; }
    if (!selected.dataset.tierPrice) { preview.textContent = 'This customer has no current subscription; payment will be ledger-only.'; return; }
    const manual = parseInt(periods.value || '', 10);
    const price = parseFloat(selected.dataset.tierPrice);
    const paid = parseFloat(amount.value);
    const count = parseInt(selected.dataset.tierCount || '1', 10);
    const unit = selected.dataset.tierUnit || 'month';
    const labelUnit = count === 1 ? unit : `${count} ${unit}s`;
    if (manual > 0) { preview.textContent = `Manual: ${manual} × ${labelUnit} billing period${manual === 1 ? '' : 's'} on ${selected.dataset.tierName}.`; return; }
    if (Number.isFinite(paid) && price > 0) {
      const auto = paid / price;
      if (Number.isInteger(auto) && auto >= 1) preview.textContent = `Auto: £${paid.toFixed(2)} buys ${auto} × ${labelUnit} billing period${auto === 1 ? '' : 's'} on ${selected.dataset.tierName}.`;
      else preview.textContent = `£${paid.toFixed(2)} is not a whole multiple of the £${price.toFixed(2)} tier price — enter Billing periods manually.`;
      return;
    }
    preview.textContent = `Auto calculation uses the current tier price (£${price.toFixed(2)}).`;
  }

  search.addEventListener('focus', () => {
    if (selected) search.select();
    filterOptions(Boolean(selected));
  });
  search.addEventListener('input', () => {
    selected = null;
    customerId.value = '';
    search.setCustomValidity('Select a customer from the results.');
    filterOptions();
    refresh();
  });
  options.forEach(option => option.addEventListener('click', () => choose(option)));
  document.addEventListener('click', event => { if (!picker.contains(event.target)) menu.hidden = true; });
  picker.closest('form').addEventListener('submit', event => {
    if (!customerId.value) {
      search.setCustomValidity('Select a customer from the results.');
      search.reportValidity();
      event.preventDefault();
    }
  });
  [amount, periods, apply].forEach(el => el.addEventListener('input', refresh));
  refresh();
})();
