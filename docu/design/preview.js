// Local design preview only. No persistence, network calls or real email delivery.
document.querySelectorAll('[data-message]').forEach((button) => {
  button.addEventListener('click', () => {
    document.querySelector('.toast').textContent = button.dataset.message;
  });
});
const mailForm = document.querySelector('#mail-form');
if (mailForm) {
  mailForm.addEventListener('submit', (event) => {
    event.preventDefault();
    document.querySelector('.toast').textContent = 'Settings preview updated locally. Nothing was saved to a server and no email was sent.';
  });
  document.querySelector('#test-mail').addEventListener('click', () => {
    document.querySelector('.toast').textContent = 'Example test: SMTP connection accepted. This preview makes no network request and sends no email.';
  });
  document.querySelector('#days').addEventListener('input', (event) => {
    document.querySelector('#reminder-summary').textContent = `${event.target.value || '—'} days before expiry`;
  });
  document.querySelector('#enabled').addEventListener('change', (event) => {
    document.querySelector('#delivery-status').textContent = event.target.checked ? 'Enabled in preview' : 'Disabled';
  });
}
