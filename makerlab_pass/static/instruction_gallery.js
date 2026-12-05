// Progressive enhancement: ordinary instruction links remain usable without JS.
(() => {
  const dialog = document.querySelector('[data-instruction-gallery-dialog]');
  if (!dialog || typeof dialog.showModal !== 'function') return;
  const t = window.makerlabTranslate;
  const stage = dialog.querySelector('[data-gallery-stage]');
  const controls = dialog.querySelector('[data-gallery-controls]');
  const notice = dialog.querySelector('[data-gallery-notice]');
  const status = dialog.querySelector('[data-gallery-status]');
  const retry = dialog.querySelector('[data-gallery-retry]');
  const scales = [100, 150, 200, 300, 400];
  let zoom = 0, busy = false, currentURL = '', opener, controller, sequence = 0;
  let dirty = false, confirmOnClose = false, refreshing = null;
  const progressURL = dialog.dataset.progressUrl;

  function localURL(value) {
    const url = new URL(value, location.href);
    if (url.origin !== location.origin) throw Error(t('The instruction is unavailable. Reload the progress page.'));
    return url.href;
  }
  function message(text, error = false) {
    status.textContent = text;
    status.setAttribute('role', error ? 'alert' : 'status');
    notice.hidden = !text;
    retry.hidden = !error;
  }
  function updateZoom() {
    for (const scale of scales) stage.classList.remove(`gallery-zoom-${scale}`);
    stage.classList.add(`gallery-zoom-${scales[zoom]}`);
    dialog.querySelector('[data-gallery-scale]').textContent = `${scales[zoom]}%`;
    const enabled = Boolean(stage.querySelector('.gallery-image')) && !busy;
    for (const button of dialog.querySelectorAll('[data-gallery-zoom]')) {
      button.disabled = !enabled || button.dataset.galleryZoom === 'out' && zoom === 0 ||
        button.dataset.galleryZoom === 'in' && zoom === scales.length - 1;
    }
  }
  function loading(value) {
    busy = value;
    dialog.dataset.loading = String(value);
    stage.setAttribute('aria-busy', String(value));
    updateZoom();
  }
  function failed(error) {
    stage.replaceChildren();
    controls.replaceChildren();
    loading(false);
    message(error.message || t('The instruction could not be loaded. Please try again.'), true);
  }
  function checkRedirect(response) {
    if (response.redirected) {
      stage.replaceChildren();
      controls.replaceChildren();
      location.assign(localURL(response.url));
      throw new DOMException('Navigation replaced the gallery', 'AbortError');
    }
    if (!response.ok) throw Error(t(response.status === 403 || response.status === 409
      ? 'The instruction is unavailable. Reload the progress page.'
      : 'The instruction could not be loaded. Please try again.'));
  }
  async function refreshProgress() {
    const wrapper = document.querySelector('[data-training-attempt-content]');
    if (!wrapper) return; // A bookmarked standalone reader returns to progress on close.
    if (refreshing) return refreshing;
    refreshing = (async () => {
      const response = await fetch(localURL(progressURL), {credentials:'same-origin', cache:'no-store'});
      checkRedirect(response);
      const documentCopy = new DOMParser().parseFromString(await response.text(), 'text/html');
      const fresh = documentCopy.querySelector('[data-training-attempt-content]');
      if (!fresh) throw Error(t('The instruction is unavailable. Reload the progress page.'));
      const draftName = wrapper.querySelector('[data-reading-name]');
      const freshName = fresh.querySelector('[data-reading-name]');
      if (draftName && freshName) {
        freshName.value = draftName.value;
        const draftCheck = wrapper.querySelector('input[name=confirm]');
        const freshCheck = fresh.querySelector('input[name=confirm]');
        if (draftCheck && freshCheck) freshCheck.checked = draftCheck.checked;
      }
      wrapper.replaceWith(fresh);
      dirty = false;
    })();
    try { await refreshing; } finally { refreshing = null; }
  }
  function render(data) {
    if (typeof data.html !== 'string') throw Error(t('The instruction could not be loaded. Please try again.'));
    const template = document.createElement('template');
    template.innerHTML = data.html;
    const page = template.content.querySelector('[data-gallery-page]');
    const navigation = template.content.querySelector('[data-gallery-navigation]');
    if (!page || !navigation) throw Error(t('The instruction could not be loaded. Please try again.'));
    currentURL = localURL(data.page_url);
    stage.replaceChildren(page);
    controls.replaceChildren(navigation);
    dialog.querySelector('#instruction-gallery-title').textContent = data.title;
    const position = controls.querySelector('.reading-position');
    if (position) stage.setAttribute('aria-label', `${position.textContent.trim()} · ${data.title}`);
    message('');
    stage.scrollTop = stage.scrollLeft = 0;
    stage.focus({preventScroll:true});
  }
  async function load(value, form) {
    if (busy) return;
    const url = localURL(value);
    currentURL = url;
    const ticket = ++sequence;
    controller?.abort();
    controller = new AbortController();
    loading(true);
    message(t('Loading instruction…'));
    try {
      const options = {credentials:'same-origin', cache:'no-store', signal:controller.signal,
        headers:{'X-Instruction-Gallery':'1','Accept':'application/json'}};
      if (form) {
        dirty = true;
        options.method = 'POST';
        options.body = new URLSearchParams(new FormData(form));
      }
      const response = await fetch(url, options);
      checkRedirect(response);
      if (!response.headers.get('Content-Type')?.includes('application/json')) {
        throw Error(t('The instruction could not be loaded. Please try again.'));
      }
      const data = await response.json();
      if (!dialog.open || ticket !== sequence) return;
      if (form) {
        await refreshProgress();
        if (!dialog.open || ticket !== sequence) return;
        loading(false);
        if (data.finished) {
          confirmOnClose = true;
          dialog.close();
        } else {
          await load(data.next_url);
        }
      } else {
        render(data);
      }
    } catch (error) {
      if (error.name !== 'AbortError' && dialog.open && ticket === sequence) {
        failed(error instanceof TypeError || error instanceof SyntaxError
          ? Error(t('The instruction could not be loaded. Please try again.')) : error);
      }
    } finally {
      if (ticket === sequence) loading(false);
    }
  }

  document.addEventListener('click', event => {
    const link = event.target instanceof Element ? event.target.closest('a[data-instruction-gallery]') : null;
    if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (dialog.open) return;
    opener = link;
    zoom = 0;
    confirmOnClose = false;
    stage.replaceChildren();
    controls.replaceChildren();
    dialog.showModal();
    document.documentElement.classList.add('instruction-gallery-open');
    load(link.href);
  });
  dialog.addEventListener('click', event => {
    if (event.target.closest('[data-gallery-close]')) { dialog.close(); return; }
    const zoomButton = event.target.closest('[data-gallery-zoom]');
    if (zoomButton && !zoomButton.disabled) {
      zoom = zoomButton.dataset.galleryZoom === 'fit' ? 0 : Math.max(0, Math.min(scales.length - 1,
        zoom + (zoomButton.dataset.galleryZoom === 'in' ? 1 : -1)));
      updateZoom();
      if (!zoom) stage.scrollTop = stage.scrollLeft = 0;
      return;
    }
    const link = event.target.closest('[data-gallery-controls] a');
    if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
    event.preventDefault();
    if (busy) return;
    if (link.hasAttribute('data-reading-finish')) {
      confirmOnClose = true;
      dialog.close();
    } else load(link.href);
  });
  dialog.addEventListener('submit', event => {
    event.preventDefault();
    if (!busy && event.target.checkValidity()) load(event.target.action || currentURL, event.target);
  });
  retry.addEventListener('click', () => load(currentURL));
  dialog.addEventListener('keydown', event => {
    if (event.key === 'Tab') {
      const focusable = [...dialog.querySelectorAll('button:not(:disabled),a[href],input:not(:disabled),select:not(:disabled),textarea:not(:disabled),summary,[tabindex="0"]')]
        .filter(element => element.getClientRects().length && getComputedStyle(element).visibility !== 'hidden');
      const first = focusable[0], last = focusable[focusable.length - 1];
      if (first && event.shiftKey && document.activeElement === first) {
        event.preventDefault(); last.focus();
      } else if (first && !event.shiftKey && document.activeElement === last) {
        event.preventDefault(); first.focus();
      }
      return;
    }
    if (busy || event.altKey || event.ctrlKey || event.metaKey || event.shiftKey ||
        event.target.closest('input,textarea,select,[contenteditable=true]')) return;
    const selector = event.key === 'ArrowLeft' ? '[data-reading-previous]' : event.key === 'ArrowRight' ? '[data-reading-next]' : '';
    const action = selector && controls.querySelector(selector);
    if (action && !action.disabled) { event.preventDefault(); action.click(); }
  });
  dialog.addEventListener('error', event => {
    if (dialog.open && event.target.matches('.gallery-image') && dialog.contains(event.target)) {
      failed(Error(t('The instruction image could not be loaded. Please try again.')));
    }
  }, true);
  dialog.addEventListener('close', async () => {
    ++sequence;
    controller?.abort();
    stage.replaceChildren();
    controls.replaceChildren();
    loading(false);
    message('');
    document.documentElement.classList.remove('instruction-gallery-open');
    try {
      if (!document.querySelector('[data-training-attempt-content]')) {
        location.assign(localURL(progressURL));
        return;
      }
      if (dirty || confirmOnClose) await refreshProgress();
      if (dialog.open) return;
      const target = confirmOnClose && document.querySelector('[data-reading-name]') ||
        (opener?.isConnected ? opener : document.querySelector('[data-instruction-gallery]'));
      target?.focus({preventScroll:true});
    } catch (error) {
      if (error.name === 'AbortError') return;
      const wrapper = document.querySelector('[data-training-attempt-content]');
      if (wrapper) {
        const warning = document.createElement('p');
        warning.className = 'notice';
        warning.setAttribute('role', 'alert');
        warning.textContent = t('Progress could not be refreshed. Reload the page when the connection is restored.');
        wrapper.prepend(warning);
        document.querySelector('[data-instruction-gallery]')?.focus({preventScroll:true});
      }
    }
  });
})();
