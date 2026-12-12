// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8784';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-ui-cleanup-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',[
  '--headless=new','--disable-gpu','--no-first-run','--disable-extensions',
  '--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{windowsHide:true,stdio:['ignore','ignore','pipe']});
chrome.stderr.on('data', chunk=>process.stderr.write(chunk));
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const sockets=[];
async function connect(url){
  const socket=new WebSocket(url);sockets.push(socket);
  await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
  let sequence=0;const pending=new Map();
  socket.onmessage=({data})=>{const message=JSON.parse(data),item=pending.get(message.id);if(!item)return;pending.delete(message.id);clearTimeout(item.timer);message.error?item.reject(Error(JSON.stringify(message.error))):item.resolve(message.result);};
  return (method,params={})=>new Promise((resolve,reject)=>{const id=++sequence;const timer=setTimeout(()=>reject(Error(method+' timeout')),20000);pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params}));});
}
try{
  let port;
  for(let n=0;n<100;n++){try{port=(await readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await delay(100);}}
  assert.ok(port);await delay(500);
  const browser=await connect((await(await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl);
  const newPage=async()=>{
    const {browserContextId}=await browser('Target.createBrowserContext');
    const {targetId}=await browser('Target.createTarget',{url:'about:blank',browserContextId});
    const targets=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    const command=await connect(targets.find(t=>t.id===targetId).webSocketDebuggerUrl);
    await command('Page.enable');
    const evaluate=async expression=>{const result=await command('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});assert.ok(!result.exceptionDetails,JSON.stringify(result.exceptionDetails));return result.result.value;};
    const waitFor=async expression=>{for(let n=0;n<250;n++){if(await evaluate(expression))return;await delay(100);}throw Error('Condition failed: '+expression+'; '+await evaluate('document.body.innerText.slice(0,2000)'));};
    const visit=async url=>{await command('Page.navigate',{url});await waitFor(`document.readyState==='complete' && location.href===${JSON.stringify(url)}`);};
    const submit=async(selector,values={})=>{await evaluate(`(()=>{const form=document.querySelector(${JSON.stringify(selector)});if(!form)throw Error('Form missing');for(const[key,value]of Object.entries(${JSON.stringify(values)})){const field=form.elements.namedItem(key);if(field.type==='checkbox')field.checked=value;else field.value=value;}if(!form.checkValidity())throw Error('Invalid form');form.requestSubmit();})()`);await delay(400);};
    const capture=async name=>{
      for(const [width,mobile]of[[1440,false],[390,true]]){
        await command('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:1,mobile});await delay(200);
        const state=await evaluate(`({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length,labels:[...document.querySelectorAll('input:not([type=hidden]),select,textarea')].every(e=>e.labels.length>0),title:document.title})`);
        assert.ok(state.scroll<=state.width,`${name} overflow ${width}`);assert.equal(state.broken,0);assert.ok(state.labels);assert.ok(state.title.includes(version));
        assert.equal(await evaluate(`!!document.querySelector('header .wordmark .brand-tagline')`),true);
        assert.equal(await evaluate(`!!document.querySelector('nav .session-controls')`),false);
        assert.equal(await evaluate(`!!document.querySelector('header .header-login') !== !!document.querySelector('header .session-controls')`),true);
        const metrics=await command('Page.getLayoutMetrics');const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:Math.ceil(metrics.cssContentSize.height),scale:1}});
        await writeFile(`docu/screenshots/ui-cleanup-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  await mkdir('docu/screenshots',{recursive:true});
  const admin=await newPage(), user=await newPage(), staff=await newPage();
  await admin.login(1); await staff.login(7); await user.login(2);
  const pairs=async(page,selector,columns)=>{
    const result=await page.evaluate(`(()=>{const table=document.querySelector(${JSON.stringify(selector)});const rows=[...table.querySelectorAll('tr.record-main-row')];return {count:rows.length,paired:rows.every(r=>r.nextElementSibling?.classList.contains('record-status-row')&&r.nextElementSibling.querySelector('td').colSpan===${columns}&&document.getElementById(r.getAttribute('aria-describedby'))===r.nextElementSibling.querySelector('td')),buttons:[...table.querySelectorAll('tbody a')].every(a=>a.classList.contains('button'))};})()`);
    assert.ok(result.count>0);assert.ok(result.paired);assert.ok(result.buttons);
  };
  const compact=async page=>{
    const layout=await page.evaluate(`(()=>{const f=document.querySelector('.compact-filters'),q=f.querySelector('[name=q]').getBoundingClientRect(),b=f.querySelector('button').getBoundingClientRect();return {height:f.closest('.form-card').getBoundingClientRect().height,columns:getComputedStyle(f.querySelector('.compact-filter-grid')).gridTemplateColumns.split(' ').length,searchNextToButton:b.left>=q.right&&Math.abs(q.bottom-b.bottom)<3};})()`);
    assert.equal(layout.columns,4);assert.ok(layout.searchNextToButton);return layout;
  };
  await admin.visit(origin+'/admin/settings/logs');
  assert.equal(await admin.evaluate(`document.querySelectorAll('.log-settings details[open]').length`),0);
  assert.equal(await admin.evaluate(`document.querySelector('#daily-logs').compareDocumentPosition(document.querySelector('.log-settings')) & Node.DOCUMENT_POSITION_FOLLOWING`),4);
  assert.equal(await admin.evaluate(`!!(document.querySelector('.log-settings').compareDocumentPosition(document.querySelector('main > section:last-child')) & Node.DOCUMENT_POSITION_FOLLOWING)`),true);
  const tabs=await admin.evaluate(`[...document.querySelectorAll('.settings-tabs a')].map(a=>new URL(a.href).pathname)`);
  assert.equal(tabs[0],'/admin/settings');assert.ok(tabs[1].endsWith('/permissions'));assert.ok(tabs.at(-1).includes('webpage'));
  assert.equal(await admin.evaluate(`[...document.querySelectorAll('.settings-tabs a')].every(a=>getComputedStyle(a).borderTopStyle==='solid'&&parseFloat(getComputedStyle(a).borderRadius)>0)`),true);
  await admin.capture('protokolle');
  await admin.visit(origin+'/admin');
  const accountFilter=await compact(admin);assert.ok(accountFilter.height<330,JSON.stringify(accountFilter));
  assert.equal(await admin.evaluate(`!!document.querySelector('.create-action svg')`),true);
  await pairs(admin,'.account-table',6);await admin.capture('konten');
  await admin.visit(origin+'/admin/nfc-cards');await compact(admin);await pairs(admin,'.nfc-card-table',5);await admin.capture('nfc-karten');
  await admin.submit('[data-card-id="1"] form');
  await admin.waitFor(`document.querySelector('[data-card-id="1"] form input[name=action]')?.value==='activate'`);
  await admin.submit('[data-card-id="1"] form');
  await admin.waitFor(`document.querySelector('[data-card-id="1"] form input[name=action]')?.value==='block'`);
  await admin.visit(origin+'/admin/training');await compact(admin);await pairs(admin,'.module-table',6);await admin.capture('module');
  await admin.visit(origin+'/admin/personal-instructions');await compact(admin);await pairs(admin,'.instruction-task-table',4);await admin.capture('persoenliche-einweisungen');
  await user.visit(origin+'/portal');
  if(await user.evaluate(`!!document.querySelector('form[action="/help/first-steps/dismiss"]')`))await user.submit('form[action="/help/first-steps/dismiss"]');
  assert.equal(await user.evaluate(`document.querySelector('#portal-available-training').open`),false);
  assert.equal(await user.evaluate(`document.querySelector('[data-portal-chat-scope=own]').hidden`),false);
  assert.equal(await user.evaluate(`!!document.querySelector('[data-portal-chat-scope=team]')`),false);
  const unread=await user.evaluate(`fetch('/messages/unread').then(r=>r.json()).then(d=>d.unread_own)`);assert.ok(unread>0);
  await user.capture('nutzer-uebersicht');
  assert.equal(await user.evaluate(`fetch('/messages/unread').then(r=>r.json()).then(d=>d.unread_own)`),unread);
  await user.visit(origin+'/training');
  assert.equal(await user.evaluate(`document.querySelector('#available-modules').open`),false);
  assert.equal(await user.evaluate(`document.querySelector('#training-records').open`),true);
  assert.ok(await user.evaluate(`document.querySelectorAll('.training-records-table tbody strong').length>0`));await user.capture('meine-einweisungen');
  await user.visit(origin+'/training#available-modules');assert.equal(await user.evaluate(`document.querySelector('#available-modules').open`),true);
  await user.visit(origin+'/portal');
  await user.evaluate(`window.__uiIntervals=[];const original=window.setInterval;window.setInterval=(callback,ms,...args)=>{window.__uiIntervals.push({callback,ms});return original(callback,ms,...args)};`);
  await user.evaluate(`new Promise((resolve,reject)=>{const s=document.createElement('script');s.src='/static/chat.js?ui-check';s.onload=resolve;s.onerror=reject;document.head.append(s)})`);
  await user.evaluate(`window.__uiFetch=window.fetch;window.fetch=async()=>new Response(JSON.stringify({unread:0,unread_own:0,unread_team:0}),{headers:{'Content-Type':'application/json'}});window.__uiIntervals.find(i=>i.ms===15000).callback();`);
  await user.waitFor(`document.querySelector('[data-portal-chat-scope=own]').hidden`);
  await user.evaluate(`window.fetch=async()=>new Response(JSON.stringify({unread:2,unread_own:2,unread_team:0}),{headers:{'Content-Type':'application/json'}});window.__uiIntervals.find(i=>i.ms===15000).callback();`);
  await user.waitFor(`!document.querySelector('[data-portal-chat-scope=own]').hidden && document.querySelector('[data-portal-chat-scope=own] [data-chat-unread]').dataset.count==='2'`);
  await user.evaluate(`window.fetch=window.__uiFetch`);
  await admin.visit(origin+'/portal');assert.equal(await admin.evaluate(`document.querySelector('[data-portal-chat-scope=team]').hidden`),false);
  await staff.visit(origin+'/admin/settings/logs');assert.ok(await staff.evaluate(`document.title.includes('403')`));
  console.log('PASS: log ordering and closed actions, settings tabs, compact 4-column filters, paired rows/buttons on four lists, NFC block/unblock, closed training sections/deep link, bold records, unread notices/poll updates without read receipts, scoped team notices, desktop/mobile.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
