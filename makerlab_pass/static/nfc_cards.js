// Same-origin enrollment UI. Raw UIDs never enter storage, URLs or diagnostics.
(() => {
  for (const form of document.querySelectorAll('[data-nfc-enrollment]')) {
    const confirmation = form.querySelector('[name=confirm_existing]');
    if (confirmation) {
      confirmation.required = false;
      confirmation.closest('label').hidden = true;
      form.addEventListener('submit', event => {
        confirmation.checked = window.confirm(form.dataset.confirm);
        if (!confirmation.checked) event.preventDefault();
      });
    }
    const mode = form.querySelector('[data-nfc-mode]');
    const replacement = form.querySelector('[data-nfc-replacement]');
    const update = () => { if (replacement) replacement.hidden = mode.value !== 'replace'; };
    if (mode) { mode.addEventListener('change', update); update(); }
  }
  const panel = document.querySelector('[data-nfc-scan]');
  if (!panel || !['pending', 'captured'].includes(panel.dataset.state)) return;
  let stopped = false;
  const clear = () => {
    stopped = true;
    const uid = panel.querySelector('[data-nfc-uid]');
    if (uid) uid.remove();
    const save = panel.querySelector('[data-nfc-save]');
    if (save) save.remove();
    panel.querySelector('[data-nfc-error]').hidden = false;
  };
  const poll = async () => {
    if (stopped) return;
    if (Date.now() / 1000 >= Number(panel.dataset.expires)) { clear(); return; }
    try {
      const response = await fetch(panel.dataset.statusUrl, {credentials: 'same-origin', cache: 'no-store', redirect: 'error'});
      if (!response.ok || !(response.headers.get('content-type') || '').includes('application/json')) throw Error();
      const data = await response.json();
      if (stopped) return;
      if (!['pending', 'captured'].includes(data.state)) { clear(); return; }
      if (data.state === 'captured' && panel.dataset.state === 'pending') {
        stopped = true;
        location.replace(panel.dataset.reviewUrl);
        return;
      }
    } catch { clear(); return; }
    setTimeout(poll, 750);
  };
  window.addEventListener('pagehide', () => { stopped = true; panel.querySelector('[data-nfc-uid]')?.remove(); });
  window.addEventListener('pageshow', event => { if (event.persisted) location.reload(); });
  poll();
})();
