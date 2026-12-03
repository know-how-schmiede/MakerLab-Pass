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
const accountFilters = process.argv.includes('--account-filters');
const roleAccess = process.argv.includes('--role-access');
const permissionsMatrix = process.argv.includes('--permissions');
const focusedAccounts = manualAccounts || accountFilters || roleAccess || permissionsMatrix;
assert.ok([manualAccounts, accountFilters, roleAccess, permissionsMatrix].filter(Boolean).length <= 1, 'Choose one focused account check');
if (permissionsMatrix) {
  assert.equal(new URL(url).hostname, '127.0.0.1', 'Permission tests require an isolated local server');
  assert.equal(process.env.PREVIEW_ALLOW_PERMISSION_CHANGES, 'synthetic', 'Allow synthetic test permission changes explicitly');
}
if (roleAccess) {
  assert.equal(new URL(url).hostname, '127.0.0.1', 'Role tests require an isolated local server');
  assert.equal(process.env.PREVIEW_ALLOW_ROLE_CHANGES, 'synthetic', 'Allow synthetic test role changes explicitly');
}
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
  for (const [name, width, height, mobile] of (focusedAccounts ? [] : [['installation-desktop.png', 1440, 1000, false], ['installation-mobil.png', 390, 844, true]])) {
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
  if (process.argv.includes('--accounts') || focusedAccounts) {
    const visit = async pathname => {
      const target = new URL(url + pathname);
      await command('Page.navigate', { url: url + pathname });
      for (let attempt = 0; attempt < 100; attempt++) {
        if (await evaluate(`document.readyState === 'complete' && location.pathname === ${JSON.stringify(target.pathname)} && location.search === ${JSON.stringify(target.search)} && Boolean(document.querySelector('.account-main'))`)) return;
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
    for (const [pathname, name] of (focusedAccounts ? [] : [['/login', 'anmeldung'], ['/register', 'registrierung']])) {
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
    for (const [pathname, name] of (manualAccounts ? [['/admin/accounts/new', 'anlage-ohne-email']] : permissionsMatrix ? [['/admin/settings/permissions', 'rechtematrix']] : roleAccess ? [['/admin', 'rollenfilter']] : accountFilters ? [['/admin', 'filter']] : [['/portal', 'uebersicht'], ['/profile', 'profil'], ['/admin', 'verwaltung'], ['/admin/settings', 'einstellungen']])) {
      for (const [width, mobile] of [[1440, false], [390, true]]) await captureAccount(pathname, name, width, mobile);
    }
    if (permissionsMatrix) {
      const waitFor = async (path, text) => {
        for (let attempt=0; attempt<100; attempt++) {
          if (await evaluate(`document.readyState==='complete' && location.pathname===${JSON.stringify(path)} && document.body.innerText.includes(${JSON.stringify(text)})`)) return;
          await delay(50);
        }
        throw new Error(`Permission workflow failed: ${path}`);
      };
      const signIn = async email => {
        await visit('/login');
        await evaluate(`(() => {const f=document.querySelector('main form'); f.elements.email.value=${JSON.stringify(email)}; f.elements.password.value=${JSON.stringify(process.env.PREVIEW_ACCOUNT_PASSWORD)}; f.requestSubmit();})()`);
        await waitFor('/portal','Hello');
      };
      await visit('/admin');
      const targets = await evaluate(`(() => {const rows=[...document.querySelectorAll('tbody tr')]; return {hiwi:rows.find(r=>r.cells[4].textContent.includes('Hiwi')).cells[1].textContent.trim(),pending:rows.filter(r=>r.cells[5].textContent.includes('pending')).map(r=>new URL(r.querySelector('a').href).pathname)};})()`);
      assert.ok(targets.pending.length>=2,'Two synthetic pending participants required');
      await visit('/admin/settings/permissions');
      assert.ok(await evaluate(`[...document.querySelectorAll('[data-role=system_admin]')].every(e=>e.disabled && e.checked)`), 'Protected system-admin cells not locked');
      const changeHiwi = async checked => {
        await evaluate(`(() => {for(const key of ['accounts.approve','training.assign']) {const e=document.querySelector('[data-role=hiwi][data-permission="'+key+'"]'); e.checked=${checked}; e.dispatchEvent(new Event('change'));} document.querySelector('main form').requestSubmit();})()`);
        await waitFor('/admin/settings/permissions','Permissions saved.');
      };
      await changeHiwi(true);
      for (const [width,mobile] of [[1440,false],[390,true]]) await captureAccount('/admin/settings/permissions','rechtematrix-hiwi',width,mobile);
      assert.ok(await evaluate(`document.querySelector('[data-role=hiwi][data-permission="training.assign"]').checked`), 'Prepared training permission not persisted');
      await signIn(targets.hiwi);
      await visit(targets.pending[0]);
      assert.ok(await evaluate(`Boolean(document.querySelector('button[value=approve]'))`),'Granted approval button missing');
      await evaluate(`document.querySelector('button[value=approve]').click()`);
      await waitFor(targets.pending[0],'Account updated.');
      await signIn(process.env.PREVIEW_ACCOUNT_EMAIL);
      await visit('/admin/settings/permissions');
      await changeHiwi(false);
      await signIn(targets.hiwi);
      await visit(targets.pending[1]);
      assert.equal(await evaluate(`Boolean(document.querySelector('button[value=approve]'))`),false,'Revoked approval button still present');
      assert.equal(await evaluate(`(async () => {const csrf=document.querySelector('[name=csrf]').value; return (await fetch(location.pathname,{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({csrf,action:'approve'})})).status;})()`),403,'Direct POST bypassed revoked permission');
      assert.equal(await evaluate(`(async () => (await fetch('/admin/settings/permissions')).status)()`),403,'Hiwi opened protected matrix');
      console.log('Permission matrix passed: role columns/permission rows, locked system cells, prepared training settings, real Hiwi approval grant and revoke, direct POST denied and matrix access protected.');
    }
    if (roleAccess) {
      const waitFor = async (path, text) => {
        for (let attempt = 0; attempt < 100; attempt++) {
          if (await evaluate(`document.readyState === 'complete' && location.pathname === ${JSON.stringify(path)} && document.body.innerText.includes(${JSON.stringify(text)})`)) return;
          await delay(50);
        }
        throw new Error(`Role workflow failed: ${path}`);
      };
      const target = await evaluate(`(() => {
        const row=[...document.querySelectorAll('tbody tr')].find(r=>r.cells[4]?.textContent.trim()==='Participant' && r.cells[2].textContent.includes('Student') && r.cells[5].textContent.includes('active'));
        return {path:new URL(row.querySelector('a').href).pathname,email:row.cells[1].textContent.trim()};
      })()`);
      await visit(target.path);
      await evaluate(`(() => {const f=document.querySelector('[data-role-editor]'); f.elements.role.value='hiwi'; f.requestSubmit();})()`);
      await waitFor(target.path, 'Role saved: Hiwi');
      assert.ok(await evaluate(`document.querySelector('[name=person_group]').value==='student' && Boolean(document.querySelector('[name=study_program_id]').value)`), 'Role change changed student details');
      await visit('/admin?role=hiwi&person_group=student');
      assert.ok(await evaluate(`(() => {const rows=[...document.querySelectorAll('tbody tr')]; return rows.some(r=>r.querySelector('a')?.getAttribute('href')===${JSON.stringify(target.path)}) && rows.every(r=>r.cells[4]?.textContent.includes('Hiwi'));})()`), 'Hiwi role filter did not reflect the saved change');
      for (const [width, mobile] of [[1440, false], [390, true]]) await captureAccount('/admin?role=hiwi&person_group=student', 'rolle-hiwi', width, mobile);
      await captureAccount(target.path, 'rolle-bearbeiten', 1440, false);
      await evaluate(`document.querySelector('form[action$="/logout"]').requestSubmit()`);
      await waitFor('/login', 'Sign in');
      await evaluate(`(() => {const f=document.querySelector('main form'); f.elements.email.value=${JSON.stringify(target.email)}; f.elements.password.value=${JSON.stringify(process.env.PREVIEW_ACCOUNT_PASSWORD)}; f.requestSubmit();})()`);
      await waitFor('/portal', 'Hello');
      await visit('/admin');
      const pendingPath = await evaluate(`(() => {const rows=[...document.querySelectorAll('tbody tr')]; if(!rows.every(r=>r.cells[4]?.textContent.trim()==='Participant')) return null; const row=rows.find(r=>r.cells[5].textContent.includes('pending')); return row ? new URL(row.querySelector('a').href).pathname : null;})()`);
      assert.ok(pendingPath, 'Hiwi saw accounts outside participant scope or pending fixture missing');
      for (const [width, mobile] of [[1440, false], [390, true]]) await captureAccount(pendingPath, 'hiwi-leseansicht', width, mobile);
      assert.equal(await evaluate(`document.querySelectorAll('main form').length`), 0, 'Hiwi received editable account controls');
      const denied = await evaluate(`Promise.all(['/admin/settings','/admin/accounts/new'].map(async p=>(await fetch(p)).status))`);
      assert.deepEqual(denied, [403, 403]);
      await visit('/profile');
      await visit('/login');
      await evaluate(`(() => {const f=document.querySelector('main form'); f.elements.email.value=${JSON.stringify(process.env.PREVIEW_ACCOUNT_EMAIL)}; f.elements.password.value=${JSON.stringify(process.env.PREVIEW_ACCOUNT_PASSWORD)}; f.requestSubmit();})()`);
      await waitFor('/portal', 'Hello');
      await visit(target.path);
      await evaluate(`(() => {const f=document.querySelector('[data-role-editor]'); f.elements.role.value='participant'; f.requestSubmit();})()`);
      await waitFor(target.path, 'Role saved: Participant');
      await visit('/admin?role=hiwi');
      assert.ok(await evaluate(`![...document.querySelectorAll('tbody a')].some(a=>a.getAttribute('href')===${JSON.stringify(target.path)})`));
      await visit('/admin?role=participant&person_group=student');
      assert.ok(await evaluate(`[...document.querySelectorAll('tbody a')].some(a=>a.getAttribute('href')===${JSON.stringify(target.path)})`));
      console.log('Role workflow passed: participant to Hiwi and back, filtered role display updated, student details retained, Hiwi participant-only read access and settings/creation denied.');
    }
    if (accountFilters) {
      const state = await evaluate(`(() => {
        const f=document.querySelector('[data-account-filters]');
        const group=f.elements.person_group, units=f.elements.organization_unit_id, programs=f.elements.study_program_id;
        const initiallyHidden=programs.disabled && programs.closest('label').hidden;
        group.value='student'; group.dispatchEvent(new Event('change'));
        const optionalStudentChoice=!programs.disabled && !programs.required && !programs.closest('label').hidden;
        units.value=[...units.options].find(o=>o.textContent.startsWith('Fakultät für Technik')).value;
        units.dispatchEvent(new Event('change'));
        programs.value=[...programs.options].find(o=>o.textContent.startsWith('Synthetic Engineering')).value;
        units.value=[...units.options].find(o=>o.textContent.startsWith('Other synthetic faculty')).value;
        units.dispatchEvent(new Event('change'));
        const facultyReset=programs.value === '' && [...programs.options].filter(o=>o.value && !o.disabled).every(o=>o.dataset.faculty === units.value);
        group.value='employee'; group.dispatchEvent(new Event('change'));
        const employeeHidden=programs.disabled && programs.closest('label').hidden && programs.value === '';
        group.value='student'; group.dispatchEvent(new Event('change'));
        units.value=[...units.options].find(o=>o.textContent.startsWith('Fakultät für Technik')).value;
        units.dispatchEvent(new Event('change'));
        programs.value=[...programs.options].find(o=>o.textContent.startsWith('Synthetic Engineering')).value;
        f.elements.status.value='blocked'; f.elements.q.value='SelectedBlocked';
        const valid=f.checkValidity();
        if(valid) f.requestSubmit();
        return {initiallyHidden,optionalStudentChoice,facultyReset,employeeHidden,valid};
      })()`);
      assert.ok(Object.values(state).every(Boolean), 'Conditional study programme filters failed');
      let filtered = false;
      for (let attempt = 0; attempt < 100; attempt++) {
        filtered = await evaluate(`document.readyState === 'complete' && new URLSearchParams(location.search).get('status') === 'blocked' && document.querySelectorAll('tbody tr').length === 1 && document.querySelector('tbody').textContent.includes('SelectedBlocked')`);
        if (filtered) break;
        await delay(50);
      }
      assert.ok(filtered, 'Combined filter did not reduce the list');
      const selectedPath = await evaluate('location.pathname + location.search');
      for (const [width, mobile] of [[1440, false], [390, true]]) await captureAccount(selectedPath, 'filter-student-gesperrt', width, mobile);
      assert.ok(await evaluate(`(() => { const f=document.querySelector('[data-account-filters]'); return f.elements.person_group.value === 'student' && f.elements.status.value === 'blocked' && Boolean(f.elements.study_program_id.value) && f.elements.q.value === 'SelectedBlocked'; })()`), 'Selected filters not preserved after reload');
      await evaluate(`document.querySelector('.filter-actions a').click()`);
      let reset = false;
      for (let attempt = 0; attempt < 100; attempt++) {
        reset = await evaluate(`document.readyState === 'complete' && location.search === '' && document.querySelectorAll('tbody tr').length > 1 && document.querySelector('[name=study_program_id]').disabled`);
        if (reset) break;
        await delay(50);
      }
      assert.ok(reset, 'Reset filters failed');
      console.log('Account filters passed: optional student programme, faculty reset, combined search/status/group filters, URL selection preserved and reset.');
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
