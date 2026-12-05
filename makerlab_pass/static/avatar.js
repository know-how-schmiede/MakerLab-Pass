// Broken/removed pictures fall back to the same initials as accounts without one.
(() => {
  const fallback = image => { if (image instanceof HTMLImageElement && image.closest('.avatar')) image.hidden = true; };
  document.addEventListener('error', event => fallback(event.target), true);
  for (const image of document.querySelectorAll('.avatar img')) {
    if (image.complete && !image.naturalWidth) fallback(image);
  }
  const editor = document.querySelector('[data-avatar-editor]');
  if (!editor) return;
  const input = editor.querySelector('input[type=file]');
  const preview = editor.querySelector('[data-avatar-preview] .avatar');
  const saved = preview.innerHTML;
  const status = editor.querySelector('[data-avatar-preview-status]');
  const t = window.makerlabTranslate;
  let objectURL;
  input.addEventListener('change', () => {
    if (objectURL) URL.revokeObjectURL(objectURL);
    objectURL = undefined;
    preview.innerHTML = saved;
    status.textContent = '';
    input.setCustomValidity('');
    const file = input.files[0];
    if (!file) return;
    if (!file.size || file.size > 4 * 1024 * 1024) {
      const message = t('Choose a non-empty profile picture up to 4 MiB.');
      input.setCustomValidity(message);
      status.textContent = message;
      return;
    }
    const image = new Image();
    image.alt = '';
    image.width = image.height = 256;
    image.onload = () => { if (preview.contains(image)) status.textContent = t('Preview only. Save to apply the new picture.'); };
    image.onerror = () => {
      if (!preview.contains(image)) return;
      image.hidden = true;
      const message = t('The profile picture could not be read. Use a valid PNG, JPEG or WebP image.');
      input.setCustomValidity(message);
      status.textContent = message;
    };
    objectURL = URL.createObjectURL(file);
    image.src = objectURL;
    preview.querySelector('img')?.remove();
    preview.append(image);
  });
})();
