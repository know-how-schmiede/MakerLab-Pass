// Keep ordinary anchor behavior for modifier keys and browsers without JS.
document.addEventListener('click', event => {
  const link = event.target instanceof Element ? event.target.closest('a[data-open-window]') : null;
  if (!link || event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  let popup;
  try {
    popup = window.open('about:blank', '_blank', 'popup=yes,width=1100,height=800');
    if (!popup) return; // A blocked popup retains the ordinary _blank link.
    popup.opener = null;
    popup.location.replace(link.href);
    event.preventDefault();
  } catch {
    popup?.close();
  }
});
