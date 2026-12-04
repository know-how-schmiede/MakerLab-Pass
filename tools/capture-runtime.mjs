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
const uploadRegression = process.argv.includes('--upload-regression');
const evidenceWorkflow = process.argv.includes('--evidence');
const trainingStatus = process.argv.includes('--training-status');
const portalTraining = process.argv.includes('--portal-training');
const trainingWorkflow = process.argv.includes('--training') || uploadRegression || trainingStatus || portalTraining || evidenceWorkflow;
const focusedAccounts = manualAccounts || accountFilters || roleAccess || permissionsMatrix || trainingWorkflow;
assert.ok([manualAccounts, accountFilters, roleAccess, permissionsMatrix, trainingWorkflow].filter(Boolean).length <= 1, 'Choose one focused account check');
if (trainingWorkflow) {
  assert.equal(new URL(url).hostname, '127.0.0.1', 'Training checks require an isolated local server');
  assert.equal(process.env.PREVIEW_ALLOW_TRAINING_CHANGES, 'synthetic', 'Allow synthetic course and record creation explicitly');
  assert.ok(process.env.PREVIEW_TRAINING_PARTICIPANT_EMAIL && /^\d+$/.test(process.env.PREVIEW_TRAINING_PARTICIPANT_ID || ''), 'Synthetic training participant required');
}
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
        if (await evaluate(`document.readyState === 'complete' && location.pathname === ${JSON.stringify(target.pathname)} && location.search === ${JSON.stringify(target.search)} && Boolean(document.querySelector('main'))`)) return;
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
      await writeFile(path.join(output, `${evidenceWorkflow ? 'zertifikate-mail' : portalTraining ? 'startseite-trainings' : trainingStatus ? 'einweisung-status' : trainingWorkflow ? 'einweisung-pdf' : 'konten'}-${name}-${mobile ? 'mobil' : 'desktop'}.png`), Buffer.from(shot.data, 'base64'));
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
    for (const [pathname, name] of (trainingWorkflow ? [] : manualAccounts ? [['/admin/accounts/new', 'anlage-ohne-email']] : permissionsMatrix ? [['/admin/settings/permissions', 'rechtematrix']] : roleAccess ? [['/admin', 'rollenfilter']] : accountFilters ? [['/admin', 'filter']] : [['/portal', 'uebersicht'], ['/profile', 'profil'], ['/admin', 'verwaltung'], ['/admin/settings', 'einstellungen']])) {
      for (const [width, mobile] of [[1440, false], [390, true]]) await captureAccount(pathname, name, width, mobile);
    }
    if (trainingWorkflow) {
      const waitFor = async (path, text) => {
        for (let attempt=0;attempt<400;attempt++) {
          if (await evaluate(`document.readyState==='complete' && location.pathname.startsWith(${JSON.stringify(path)}) && document.body.innerText.includes(${JSON.stringify(text)})`)) return;
          await delay(50);
        }
        throw new Error(`Training workflow failed: ${path} / ${text}`);
      };
      const submit = async (selector, values={}) => {
        assert.ok(await evaluate(`(() => {const f=document.querySelector(${JSON.stringify(selector)}); if(!f) throw new Error('Form missing'); for(const [key,value] of Object.entries(${JSON.stringify(values)})) {const e=f.elements.namedItem(key); if(!e) throw new Error('Field missing: '+key); if(e.type==='checkbox') e.checked=value; else e.value=value;} const ok=f.checkValidity(); if(ok) f.requestSubmit(); return ok;})()`), 'Training form invalid');
      };
      const signIn = async email => {
        await visit('/login');
        await submit('main form',{email,password:process.env.PREVIEW_ACCOUNT_PASSWORD});
        await waitFor('/portal','Hello');
      };
      const captureBoth = async (path,name) => {
        for(const [width,mobile] of [[1440,false],[390,true]]) await captureAccount(path,name,width,mobile);
      };
      if (evidenceWorkflow) {
        await captureBoth('/admin/settings/email','smtp-vorher');
        await submit('form:has(input[name=action][value=smtp])',{host:'smtp.synthetic.invalid',port:'587',transport:'starttls',username:'synthetic',password:'synthetic-mail-secret',from_name:'MakerLab Pass',from_address:'makerlab@example.edu'});
        await waitFor('/admin/settings/email','SMTP settings saved');
        await evaluate(`document.querySelector('button[value=test]').click()`);
        await waitFor('/admin/settings/email','Test queued');
        await delay(1200);
        await visit('/admin/settings/email');
        assert.ok(await evaluate(`document.body.innerText.includes('Last test: accepted')`),'Synthetic mail worker did not accept the test');
        assert.equal(await evaluate(`document.querySelector('[name=password]').value`),'','Stored SMTP password was rendered');
        await evaluate(`document.querySelector('button[value=enable]').click()`);
        await waitFor('/admin/settings/email','Email delivery enabled');
        await submit('form:has(input[name=training_id][value="0"])',{enabled:true,thresholds:'30, 7, 1',send_after:'00:00',timezone:'Europe/Berlin'});
        await waitFor('/admin/settings/email','Reminder rule saved');
        await captureBoth('/admin/settings/email','smtp');
        await captureBoth('/admin/settings/certificates','richtlinien');
        await captureBoth('/admin/settings/activities','taetigkeiten');
        await captureBoth('/expiry?scope=team','ablauf-verwaltung');
        await signIn(process.env.PREVIEW_TRAINING_PARTICIPANT_EMAIL);
        await captureBoth('/certificates','upload');
        const document = await command('DOM.getDocument');
        const fileInput = await command('DOM.querySelector',{nodeId:document.root.nodeId,selector:'input[type=file]'});
        await command('DOM.setFileInputFiles',{nodeId:fileInput.nodeId,files:[path.join(root,'tests/fixtures/training-reading-two-pages.pdf')]});
        await submit('form:has(input[type=file])');
        await waitFor('/certificates','Pending review');
        const certificateId = await evaluate(`document.querySelector('a[href$="/delete"]').getAttribute('href').split('/')[2]`);
        await signIn(process.env.PREVIEW_ACCOUNT_EMAIL);
        await captureBoth('/admin/certificates','pruefliste');
        const review = '/admin/certificates/'+certificateId;
        await captureBoth(review,'pruefung');
        const dates = await evaluate(`({completed_on:new Date().toISOString().slice(0,10),expires_on:new Date(Date.now()+30*86400000).toISOString().slice(0,10)})`);
        await submit('form:has(input[name=action][value=accept])',dates);
        await waitFor(review,'Personal instruction');
        assert.ok(await evaluate(`document.body.innerText.includes('Confirm personal instruction')`),'Required instruction was skipped');
        await submit('form:has(input[name=action][value=practice])',{confirmed:true});
        await waitFor(review,'Personal instruction confirmed');
        await signIn(process.env.PREVIEW_TRAINING_PARTICIPANT_EMAIL);
        await captureBoth('/certificates','anerkannt');
        assert.ok(await evaluate(`document.body.innerText.includes('Supervised use')`),'Activity did not become eligible');
        await captureBoth('/training','nachweis');
        assert.ok(await evaluate(`document.body.innerText.includes('External certificate')`),'Recognised record not listed');
        await captureBoth('/expiry','ablauf-eigen');
        const deletion='/certificates/'+certificateId+'/delete';
        await captureBoth(deletion,'loeschfolgen');
        assert.ok(await evaluate(`document.body.innerText.includes('Synthetic equipment use')`),'Deletion consequences omitted dependent activity');
        await submit('main form',{confirmed:true});
        await waitFor('/certificates','Certificate file deleted');
        assert.ok(await evaluate(`document.body.innerText.includes('Requirements not met')`),'Deleted evidence still grants activity eligibility');
        console.log('Evidence workflow passed: SMTP save/test/activation, rule save, real PDF upload, review, separate practice, recognised credit, expiry and deletion consequences; 1440/390 px. SMTP was simulated on the isolated preview server.');
      } else if (portalTraining) {
        await signIn(process.env.PREVIEW_TRAINING_PARTICIPANT_EMAIL);
        await command('Page.navigate',{url:url+'/'});
        await waitFor('/portal','Available training');
        for(const [width,mobile] of [[1440,false],[390,true]]) {
          await captureAccount('/portal','uebersicht',width,mobile);
          assert.ok(await evaluate(`document.querySelector('.signed-in-user').textContent.includes(${JSON.stringify(process.env.PREVIEW_TRAINING_PARTICIPANT_EMAIL)})`),'Signed-in identity missing');
          assert.ok(await evaluate(`document.querySelector('.account-status').children.length===3 && Boolean(document.querySelector('.account-status + .portal-trainings'))`),'Training list must follow the three account tiles');
          for(const state of ['valid','online','expired','revoked']) {
            assert.ok(await evaluate(`Boolean(document.querySelector('.portal-training-row [data-training-status="${state}"]'))`),`Homepage missing state: ${state}`);
          }
          assert.ok(await evaluate(`document.querySelector('.portal-training-row [data-training-status=valid]').parentElement.textContent.includes('Valid through')`),'Valid record expiry missing');
          if(!mobile) assert.ok(await evaluate(`Array.from(document.querySelectorAll('.portal-training-row')).every(row=>row.querySelector('.portal-training-name').getBoundingClientRect().right<=row.querySelector('.portal-training-actions').getBoundingClientRect().left)`),'Training names and actions must fit side by side');
        }
        await evaluate(`(() => {const row=Array.from(document.querySelectorAll('.portal-training-row')).find(row=>!row.querySelector('[data-training-status]'));if(!row) throw Error('New synthetic training required');row.querySelector('form').requestSubmit();})()`);
        await waitFor('/training/attempts/','Read the instruction');
        assert.ok(await evaluate(`document.querySelector('.signed-in-user').textContent.includes(${JSON.stringify(process.env.PREVIEW_TRAINING_PARTICIPANT_EMAIL)})`),'Identity lost during training');
        await visit('/portal');
        assert.ok(await evaluate(`Array.from(document.querySelectorAll('.portal-training-row')).some(row=>row.textContent.includes('New training') && row.textContent.includes('Continue training'))`),'Started training must be resumable');
        await submit('.session-controls form',{});
        await waitFor('/login','Sign in');
        assert.ok(await evaluate(`!document.querySelector('.signed-in-user')`),'Identity remains after sign-out');
        console.log('Personal homepage passed: root redirect, signed-in identity, training rows below tiles, four statuses/expiry, actual start/resume and sign-out; desktop/mobile layout checked.');
      } else if (trainingStatus) {
        await signIn(process.env.PREVIEW_TRAINING_PARTICIPANT_EMAIL);
        await captureBoth('/training','liste');
        for(const state of ['valid','online','expired','revoked']) {
          assert.ok(await evaluate(`Boolean(document.querySelector('.training-module [data-training-status="${state}"]'))`),`Missing training state: ${state}`);
        }
        assert.ok(await evaluate(`document.querySelector('.training-module [data-training-status=valid]').textContent.includes('OK')`),'Valid training has no OK marker');
        assert.ok(await evaluate(`document.querySelector('.training-module [data-training-status=online]').textContent.includes('Online part completed')`),'Online completion not distinguished');
        assert.ok(await evaluate(`(() => {const table=document.querySelector('.training-records-table');const region=table?.closest('[role=region]');return table?.getBoundingClientRect().width>=660 && region?.tabIndex===0 && region.scrollWidth>region.clientWidth;})()`),'Mobile record table must keep readable columns in a focusable scroll region');
        await submit('.session-controls form',{});
        await waitFor('/login','Sign in');
        await captureBoth('/','homepage');
        assert.ok(await evaluate(`document.querySelector('footer').textContent.includes(${JSON.stringify('Version '+version)})`),'Homepage footer does not show central version');
        console.log('Training completion markers and homepage footer passed: OK, online only, expired and revoked; desktop/mobile labels and overflow checked.');
      } else if (uploadRegression) {
        await visit('/admin/training');
        await submit('main form',{code:`synthetic-upload-${Date.now()}`,title:'Synthetic battery PDF upload check',language_code:'de'});
        await waitFor('/admin/training/versions/','Training details');
        const editor=await evaluate('location.pathname');
        const document=await command('DOM.getDocument');
        const field=await command('DOM.querySelector',{nodeId:document.root.nodeId,selector:'input[type=file]'});
        await command('DOM.setFileInputFiles',{nodeId:field.nodeId,files:[path.join(root,'docu/einweisungen_bsp/Sicherheitseinweisung_Akkus_nov26.pdf')]});
        await submit('form[enctype="multipart/form-data"]');
        await waitFor(editor,'PDF uploaded: 33 pages');
        await captureBoth(editor,'upload-akkus');
        assert.ok(await evaluate(`document.body.innerText.includes('Sicherheitseinweisung_Akkus_nov26.pdf') && document.body.innerText.includes('Page 1 of 33')`),'Battery PDF upload did not persist');
        assert.ok(await evaluate(`[...document.images].every(i=>i.complete && i.naturalWidth>0)`),'Uploaded battery PDF preview failed');
        console.log('Real browser multipart upload passed: battery PDF, 1.6 MB, all 33 pages persisted and previewed; desktop/mobile layout verified.');
      } else {
        await captureBoth('/admin/settings/training','vorgaben');
        await visit('/admin/training');
        await submit('main form',{code:`synthetic-browser-${Date.now()}`,title:'Synthetic workshop training',language_code:'en'});
        await waitFor('/admin/training/versions/','Training details');
        const editor = await evaluate('location.pathname');
        const versionId = editor.split('/').at(-1);
        await submit('form:has(input[name=action][value=settings])',{title:'Synthetic PDF instruction',contact:'Synthetic training team',validity_days:'30',pass_percent:'100',requires_quiz:true,requires_practice:true,requires_staff_confirmation:false});
        await waitFor(editor,'Training version saved.');
        assert.equal(await evaluate(`Boolean(document.querySelector('[name=content]'))`),false,'Text page editor still present');
        const document = await command('DOM.getDocument');
        const field = await command('DOM.querySelector',{nodeId:document.root.nodeId,selector:'input[type=file]'});
        await command('DOM.setFileInputFiles',{nodeId:field.nodeId,files:[path.join(root,'tests/fixtures/training-reading-two-pages.pdf')]});
        await submit('form[enctype="multipart/form-data"]');
        await waitFor(editor,'PDF uploaded: 2 pages');
        await visit(editor);
        await submit('form:has(input[name=question_id][value="0"])',{position:'1',question_text:'Which answer is used in this synthetic test?',answer_1:'The first answer',answer_2:'The second answer',correct:'1'});
        await waitFor(editor,'Question 1');
        await captureBoth(editor,'editor');
        await submit('form:has(input[name=action][value=publish])',{reviewed:true});
        await waitFor(editor,'This version is read-only.');
        await signIn(process.env.PREVIEW_TRAINING_PARTICIPANT_EMAIL);
        await captureBoth('/training','katalog');
        await submit(`form[action="/training/versions/${versionId}/start"]`);
        await waitFor('/training/attempts/','Read the instruction');
        const attemptPath = await evaluate('location.pathname');
        const pagePath = await evaluate(`new URL(document.querySelector('main a[href*="/pages/"]').href).pathname`);
        await captureBoth(pagePath,'seite-1');
        assert.ok(await evaluate(`[...document.images].every(i=>i.complete && i.naturalWidth>0)`),'Broken PDF page image');
        assert.ok(await evaluate(`document.images[0].naturalHeight>document.images[0].naturalWidth`),'Portrait page not preserved');
        assert.ok(await evaluate(`(() => {document.querySelector('[data-pdf-zoom=in]').click(); const box=document.querySelector('[data-pdf-canvas]'); const ok=box.scrollWidth>box.clientWidth && document.documentElement.scrollWidth<=innerWidth; document.querySelector('[data-pdf-zoom=fit]').click(); return ok && document.querySelector('[data-pdf-scale]').textContent==='100%';})()`),'PDF zoom or contained scrolling failed');
        await submit('main section form');
        await waitFor(attemptPath+'/pages/','Page 2 of 2');
        const secondPage = await evaluate('location.pathname');
        await captureBoth(secondPage,'seite-2');
        assert.ok(await evaluate(`document.images[0].naturalWidth>document.images[0].naturalHeight`),'Landscape page not preserved');
        await submit('main section form');
        await waitFor(attemptPath,'2 of 2 pages');
        await captureBoth(attemptPath,'lesebestaetigung');
        assert.equal(await evaluate(`document.querySelector('[name=reading_name]').value`),'','Name was prefilled');
        await submit('form:has(input[name=action][value=reading])',{reading_name:'Wrong Name',confirm:true});
        await waitFor(attemptPath,'Enter your full name as shown');
        assert.equal(await evaluate(`document.body.innerText.includes('Take quiz')`),false,'Wrong name accepted');
        await submit('form:has(input[name=action][value=reading])',{reading_name:'Synthetic User',confirm:true});
        await waitFor(attemptPath,'Take quiz');
        await captureBoth(attemptPath+'/quiz','quiz');
        const answers = await evaluate(`[...document.querySelectorAll('input[type=radio]')].map(e=>({name:e.name,value:e.value}))`);
        await submit('main section form',{[answers[1].name]:answers[1].value});
        await waitFor(attemptPath,'Quiz not passed');
        await visit(attemptPath+'/quiz');
        await submit('main section form',{[answers[0].name]:answers[0].value});
        await waitFor(attemptPath,'Quiz passed');
        assert.equal(await evaluate(`document.body.innerText.includes('Valid record')`),false,'Premature completion');
        await captureBoth('/training','persoenliche-einweisung-offen');
        assert.ok(await evaluate(`document.body.innerText.includes('Online part processed · personal instruction pending')`),'Personal instruction not marked in list');
        await signIn(process.env.PREVIEW_ACCOUNT_EMAIL);
        const personPath=`/admin/accounts/${process.env.PREVIEW_TRAINING_PARTICIPANT_ID}/training`;
        await captureBoth(personPath,'teambestaetigung');
        await evaluate(`document.querySelector('button[value=practice]').click()`);
        await waitFor(personPath,'Training updated.');
        await waitFor(personPath,'Valid');
        await signIn(process.env.PREVIEW_TRAINING_PARTICIPANT_EMAIL);
        await captureBoth(attemptPath,'abschluss');
        assert.ok(await evaluate(`document.body.innerText.includes('Valid record')`),'Completion record missing');
        assert.equal(await evaluate(`(async()=>{const csrf=document.querySelector('[name=csrf]').value;return (await fetch(${JSON.stringify(personPath)},{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({csrf,action:'practice',attempt_id:${JSON.stringify(attemptPath.split('/').at(-1))}})})).status;})()`),403,'Participant forged team confirmation');
        console.log('PDF training workflow passed: simple editor, real two-page PDF import, portrait/landscape page reading, empty name field, wrong name rejected, explicit acknowledgement, optional quiz, personal-instruction list marker, final record and permission denial; desktop/mobile labels and overflow checked.');
      }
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
