// Check the actual running homepage in an isolated, hidden Chrome instance.
import { spawn } from 'node:child_process';
import { mkdtemp, mkdir, readFile, writeFile } from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
import { fileURLToPath } from 'node:url';

const root = path.resolve(path.dirname(fileURLToPath(import.meta.url)), '..');
const url = process.env.PREVIEW_URL || 'http://127.0.0.1:8766';
const manualAccounts = process.argv.includes('--manual-accounts');
if (manualAccounts) {
  assert.equal(new URL(url).hostname, '127.0.0.1', 'Manual account tests require an isolated local server');
  assert.equal(process.env.PREVIEW_ALLOW_ACCOUNT_CREATION, 'synthetic', 'Allow synthetic test account creation explicitly');
}
const chrome = process.env.CHROME_BIN || 'C:/Program Files/Google/Chrome/Application/chrome.exe';
const output = path.join(root, 'docu/screenshots');
await mkdir(output, { recursive: true });
assert.equal((await fetch(url)).status, 200);
const profile = await mkdtemp(path.join(os.tmpdir(), 'makerlab-runtime-'));
const child = spawn(chrome, ['--headless=new', '--disable-gpu', '--no-first-run',
  '--no-default-browser-check', '--disable-extensions', '--hide-scrollbars',
  '--remote-debugging-port=0', `--user-data-dir=${profile}`, 'about:blank'],
  { windowsHide: true, stdio: 'ignore' });
let socket;
const delay = (ms) => new Promise(resolve => setTimeout(resolve, ms));
try {
  let port;
  for (let attempt = 0; attempt < 100; attempt++) {
    try { port = (await readFile(path.join(profile, 'DevToolsActivePort'), 'utf8')).split('\n')[0]; break; }
    catch { await delay(100); }
  }
  assert.ok(port, 'Chrome debug port unavailable');
  const targets = await (await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket = new WebSocket(targets.find(target => target.type === 'page').webSocketDebuggerUrl);
  await new Promise((resolve, reject) => { socket.onopen = resolve; socket.onerror = reject; });
  let sequence = 0;
  const pending = new Map();
  socket.onmessage = ({ data }) => {
    const message = JSON.parse(data);
    const item = pending.get(message.id);
    if (!item) return;
    pending.delete(message.id);
    clearTimeout(item.timer);
    message.error ? item.reject(new Error(JSON.stringify(message.error))) : item.resolve(message.result);
  };
  const command = (method, params = {}) => new Promise((resolve, reject) => {
    const id = ++sequence;
    const timer = setTimeout(() => { pending.delete(id); reject(new Error(`CDP timeout: ${method}`)); }, 15000);
    pending.set(id, { resolve, reject, timer });
    socket.send(JSON.stringify({ id, method, params }));
  });
  const evaluate = async expression => {
    const result = await command('Runtime.evaluate', { expression, returnByValue: true, awaitPromise: true });
    assert.ok(!result.exceptionDetails, JSON.stringify(result.exceptionDetails));
    return result.result.value;
  };
  const version = (await readFile(path.join(root, 'version.py'), 'utf8')).match(/__version__ = "([^"]+)"/)[1];
  await command('Page.enable');
  for (const [name, width, height, mobile] of (manualAccounts ? [] : [['installation-desktop.png', 1440, 1000, false], ['installation-mobil.png', 390, 844, true]])) {
    await command('Emulation.setDeviceMetricsOverride', { width, height, deviceScaleFactor: 1, mobile });
    await command('Page.navigate', { url });
    let loaded = false;
    for (let attempt = 0; attempt < 50; attempt++) {
      loaded = await evaluate(`document.readyState === 'complete' && document.title.includes('MakerLab Pass')`);
      if (loaded) break;
      await delay(100);
    }
    assert.ok(loaded, 'Homepage failed to load');
    await evaluate('document.fonts.ready');
    const state = await evaluate(`({ title: document.title, text: document.body.innerText, width: innerWidth, scroll: document.documentElement.scrollWidth, broken: [...document.images].filter(i => !i.complete || i.naturalWidth === 0).length })`);
    assert.ok(state.title.includes(version));
    assert.match(state.text, /Application ready/);
    assert.equal(state.broken, 0);
    assert.ok(state.scroll <= state.width, `${name}: horizontal overflow`);
    const metrics = await command('Page.getLayoutMetrics');
    const shot = await command('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true,
      clip: { x: 0, y: 0, width, height: Math.ceil(metrics.cssContentSize.height), scale: 1 } });
    await writeFile(path.join(output, name), Buffer.from(shot.data, 'base64'));
    console.log(`${name}: ready, version ${version}, assets and layout verified (${width}px)`);
  }
  if (process.argv.includes('--accounts') || manualAccounts) {
    const visit = async pathname => {
      await command('Page.navigate', { url: url + pathname });
      for (let attempt = 0; attempt < 100; attempt++) {
        if (await evaluate(`document.readyState === 'complete' && location.pathname === ${JSON.stringify(pathname)} && Boolean(document.querySelector('.account-main'))`)) return;
        await delay(50);
      }
      throw new Error(`Account page failed: ${pathname}`);
    };
    const captureAccount = async (pathname, name, width, mobile) => {
      await command('Emulation.setDeviceMetricsOverride', { width, height: 1000, deviceScaleFactor: 1, mobile });
      await visit(pathname);
      const state = await evaluate(`({ width: innerWidth, scroll: document.documentElement.scrollWidth, title: document.title, labels: [...document.querySelectorAll('input:not([type=hidden]),select,textarea')].every(e => e.labels.length > 0) })`);
      assert.ok(state.scroll <= state.width, `${pathname}: horizontal overflow at ${width}px`);
      assert.ok(state.title.includes(version));
      assert.ok(state.labels, `${pathname}: field without label`);
      if (pathname === '/register') {
        assert.ok(await evaluate(`document.querySelector('select[name=study_program_id]').required`));
        assert.ok(await evaluate(`(() => { const s = document.querySelector('select[name=study_program_id]'); return [...s.options].filter(o => o.value && !o.disabled).length > 0; })()`));
        assert.ok(await evaluate(`(() => {
          const form = document.querySelector('main form');
          const group = form.elements.namedItem('person_group');
          const units = form.elements.namedItem('organization_unit_id');
          const programs = form.elements.namedItem('study_program_id');
          group.value = 'employee'; group.dispatchEvent(new Event('change'));
          if (programs.required) return false;
          group.value = 'student'; group.dispatchEvent(new Event('change'));
          programs.value = [...programs.options].find(o => o.value && !o.disabled).value;
          units.dispatchEvent(new Event('change'));
          return programs.required && programs.value === '';
        })()`), 'Programme validation and selection reset');
      }
      const metrics = await command('Page.getLayoutMetrics');
      const shot = await command('Page.captureScreenshot', { format: 'png', captureBeyondViewport: true,
        clip: { x: 0, y: 0, width, height: Math.ceil(metrics.cssContentSize.height), scale: 1 } });
      await writeFile(path.join(output, `konten-${name}-${mobile ? 'mobil' : 'desktop'}.png`), Buffer.from(shot.data, 'base64'));
      console.log(`${pathname}: version, labels and layout verified (${width}px)`);
    };
    for (const [pathname, name] of (manualAccounts ? [] : [['/login', 'anmeldung'], ['/register', 'registrierung']])) {
      for (const [width, mobile] of [[1440, false], [390, true]]) await captureAccount(pathname, name, width, mobile);
    }
    assert.ok(process.env.PREVIEW_ACCOUNT_EMAIL && process.env.PREVIEW_ACCOUNT_PASSWORD, 'Synthetic preview account credentials required');
    await visit('/login');
    await evaluate(`(() => { document.querySelector('[name=email]').value = ${JSON.stringify(process.env.PREVIEW_ACCOUNT_EMAIL)}; document.querySelector('[name=password]').value = ${JSON.stringify(process.env.PREVIEW_ACCOUNT_PASSWORD)}; document.querySelector('main form').requestSubmit(); })()`);
    let signedIn = false;
    for (let attempt = 0; attempt < 100; attempt++) {
      if (await evaluate(`location.pathname === '/portal' && document.readyState === 'complete'`)) { signedIn = true; break; }
      await delay(50);
    }
    assert.ok(signedIn, 'Synthetic account sign-in failed');
    for (const [pathname, name] of (manualAccounts ? [['/admin/accounts/new', 'anlage-ohne-email']] : [['/portal', 'uebersicht'], ['/profile', 'profil'], ['/admin', 'verwaltung'], ['/admin/settings', 'einstellungen']])) {
      for (const [width, mobile] of [[1440, false], [390, true]]) await captureAccount(pathname, name, width, mobile);
    }
    if (manualAccounts) {
      const waitFor = async (pathname, text = '') => {
        for (let attempt = 0; attempt < 100; attempt++) {
          if (await evaluate(`document.readyState === 'complete' && location.pathname === ${JSON.stringify(pathname)} && document.body.innerText.includes(${JSON.stringify(text)})`)) return;
          await delay(50);
        }
        throw new Error(`Account workflow failed: ${pathname}`);
      };
      const address = `manual-${Date.now()}@example.invalid`;
      const initial = 'synthetic-initial-password';
      const replacement = 'synthetic-replacement-password';
      assert.ok(await evaluate(`document.querySelector('[name=creation_method] option[value=invite]').disabled`), 'Run with account mail disabled');
      const valid = await evaluate(`(() => {
        const form = document.querySelector('main form');
        const data = { first_name:'Synthetic', last_name:'Manual', email:${JSON.stringify(address)}, initial_password:${JSON.stringify(initial)}, initial_password_confirmation:${JSON.stringify(initial)} };
        for (const [key, value] of Object.entries(data)) form.elements.namedItem(key).value=value;
        const programs=form.elements.namedItem('study_program_id');
        programs.value=[...programs.options].find(o=>o.value && !o.disabled).value;
        form.elements.namedItem('activate').checked=true;
        const valid=form.checkValidity();
        if (valid) form.requestSubmit();
        return valid;
      })()`);
      assert.ok(valid, 'Manual creation form invalid');
      await waitFor('/admin', 'Account created without email.');
      await evaluate(`document.querySelector('form[action$="/logout"]').requestSubmit()`);
      await waitFor('/login');
      const submitLogin = async value => evaluate(`(() => { const f=document.querySelector('main form'); f.elements.email.value=${JSON.stringify(address)}; f.elements.password.value=${JSON.stringify(value)}; f.requestSubmit(); })()`);
      await submitLogin(initial);
      await waitFor('/password/first');
      for (const [width, mobile] of [[1440, false], [390, true]]) await captureAccount('/password/first', 'startpasswort', width, mobile);
      assert.ok(await evaluate(`(async () => { const r=await fetch('/profile'); return new URL(r.url).pathname === '/password/first'; })()`), 'Initial password gate bypassed');
      await evaluate(`(() => { const f=document.querySelector('main form'); f.elements.current_password.value=${JSON.stringify(initial)}; f.elements.password.value=${JSON.stringify(replacement)}; f.elements.password_confirmation.value=${JSON.stringify(replacement)}; f.requestSubmit(); })()`);
      await waitFor('/login', 'Password changed.');
      await submitLogin(initial);
      await waitFor('/login', 'Email or password is incorrect');
      await submitLogin(replacement);
      await waitFor('/portal', 'Created by team');
      for (const [width, mobile] of [[1440, false], [390, true]]) await captureAccount('/portal', 'manuelles-konto', width, mobile);
      await visit('/profile');
      console.log('Manual account workflow passed: mail disabled, creation, initial password gate, replacement, old password rejected, new password accepted and profile accessible.');
    }
  }
  await command('Browser.close');
} finally {
  socket?.close();
  child.kill();
}
