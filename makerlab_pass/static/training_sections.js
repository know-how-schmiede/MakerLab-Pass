// Native details controls work without JS. Deep links also reveal their section.
function revealTrainingSection(hash) {
  if (!hash) return;
  let id;
  try {
    id = decodeURIComponent(hash.slice(1));
  } catch {
    return;
  }
  const target = document.getElementById(id);
  const section = target?.closest('details.training-section');
  if (!section) return;
  section.open = true;
  target.scrollIntoView({block: 'start'});
}

revealTrainingSection(location.hash);
window.addEventListener('hashchange', () => revealTrainingSection(location.hash));
document.addEventListener('click', event => {
  if (event.defaultPrevented || event.button !== 0 || event.ctrlKey || event.metaKey || event.shiftKey || event.altKey) return;
  const link = event.target instanceof Element ? event.target.closest('a[href]') : null;
  if (!link || link.target && link.target !== '_self' || link.hasAttribute('download')) return;
  const url = new URL(link.href, location.href);
  if (url.origin === location.origin && url.pathname === location.pathname && url.search === location.search) {
    // This also handles a repeated click after the target section was closed.
    revealTrainingSection(url.hash);
  }
});
