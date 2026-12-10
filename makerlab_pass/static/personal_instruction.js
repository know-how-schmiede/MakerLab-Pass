'use strict';
document.querySelectorAll('[data-personal-form]').forEach(form => {
  form.addEventListener('submit', event => {
    if (event.submitter?.value !== 'confirm') return;
    const checkpoints = [...form.querySelectorAll('input[name="checked"]')];
    const confirmation = form.querySelector('input[name="confirmed"]');
    if (!checkpoints.every(input => input.checked) || !confirmation.checked) {
      // The server returns a translated validation error and preserves the input.
      return;
    }
    if (!window.confirm(form.dataset.confirmMessage)) event.preventDefault();
  });
});
