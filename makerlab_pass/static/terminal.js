// Never infer a visit from a scan. Lost connections clear personal data locally.
(() => {
  const content = document.querySelector('#terminal-content');
  const logo = document.querySelector('#terminal-logo');
  const offline = document.querySelector('#terminal-connection');
  const notice = document.querySelector('#terminal-notice');
  const home = location.pathname === '/' || location.pathname === '/terminal';
  let html = null, csrf = '', clearTimer, lastActivity = 0;
  const clear = () => { content.replaceChildren(); logo.hidden = false; notice.replaceChildren(); };
  const tick = async () => {
    try {
      const response = await fetch('/terminal/poll', {cache:'no-store', signal:AbortSignal.timeout(4000)});
      if (!response.ok) throw Error('Station unavailable');
      const state = await response.json();
      csrf = state.csrf;
      offline.hidden = true;
      clearTimeout(clearTimer);
      if (!home && state.state !== 'staff') { clear(); location.replace('/terminal'); return; }
      if (home) {
        if (state.state === 'idle') { clear(); html = null; }
        else if (html !== state.html) { content.innerHTML = state.html; html = state.html; logo.hidden = true; }
      } else {
        if (!content.children.length) { location.reload(); return; }
        logo.hidden = true;
      }
      if (state.expires_in) clearTimer = setTimeout(clear, Math.max(0,state.expires_in)*1000);
    } catch { clear(); html = null; offline.hidden = false; }
  };
  for (const event of ['pointerdown','keydown','touchstart']) document.addEventListener(event, () => {
    if (!csrf || home || Date.now()-lastActivity < 10000) return;
    lastActivity = Date.now();
    fetch('/terminal/activity',{method:'POST',headers:{'X-CSRF-Token':csrf},signal:AbortSignal.timeout(4000)}).catch(clear);
  },{passive:true});
  addEventListener('offline', () => { clear(); offline.hidden = false; });
  addEventListener('pageshow', event => { if(event.persisted){ clear(); tick(); } });
  tick(); setInterval(tick,1000);
})();
