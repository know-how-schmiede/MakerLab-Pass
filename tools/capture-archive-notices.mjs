// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8771';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-archive-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',[
  '--headless=new','--disable-gpu','--no-first-run','--disable-extensions',
  '--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{windowsHide:true,stdio:'ignore'});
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
  const newPage=async(existing)=>{
    const {browserContextId}=existing || await browser('Target.createBrowserContext');
    const {targetId}=existing || await browser('Target.createTarget',{url:'about:blank',browserContextId});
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
        assert.ok(state.scroll<=state.width,`${name} overflow ${width}`);assert.equal(state.broken,0);assert.ok(state.labels);assert.ok(state.title.includes(version));assert.ok(!state.title.includes('<form'));
        assert.equal(await evaluate(`!!document.querySelector('header .wordmark .brand-tagline')`),true);
        assert.equal(await evaluate(`!!document.querySelector('nav .session-controls')`),false);
        assert.equal(await evaluate(`!!document.querySelector('header .header-login') !== !!document.querySelector('header .session-controls')`),true);
        const metrics=await command('Page.getLayoutMetrics');const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:Math.ceil(metrics.cssContentSize.height),scale:1}});
        await writeFile(`docu/screenshots/archive-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId,targetId};
  };


  await mkdir('docu/screenshots',{recursive:true});
  const admin=await newPage(), user=await newPage(), pending=await newPage();
  await admin.login(1); await user.login(2); await pending.login(3);
  await admin.visit(origin+'/admin/training/versions/1');
  await admin.evaluate(`document.querySelector('[data-version-archive] [name=archive_reason]').closest('details').open=true`);
  assert.equal(await admin.evaluate(`document.querySelector('[data-version-archive] [name=archive_reason]').required`),true);
  assert.equal(await admin.evaluate(`document.querySelector('[data-version-archive] [name=archive_reason]').checkValidity()`),false);
  const reason='Sicherheitsregeln wurden erg\u00e4nzt.\nBitte absolviere die aktuelle Fassung v2.';
  await admin.evaluate(`document.querySelector('[data-version-archive] [name=archive_reason]').value=${JSON.stringify(reason)}`);
  await admin.capture('grund-eingeben');
  await admin.submit('[data-version-archive]');
  await admin.waitFor(`!document.querySelector('[data-version-archive] [name=archive_reason]') && !!document.querySelector('.archive-reason')`);
  assert.equal(await admin.evaluate(`document.querySelector('.archive-reason').textContent`),reason);
  await user.visit(origin+'/training');
  assert.equal(await user.evaluate(`document.querySelector('[data-archived-version="1"] .archive-reason').textContent`),reason);
  assert.equal(await user.evaluate(`document.querySelectorAll('a[href="#archived-version-1"]').length`),2);
  assert.equal(await user.evaluate(`document.querySelectorAll('[data-training-status=valid]').length`),3);
  assert.ok(await user.evaluate(`document.querySelector('[data-archived-version="1"]').textContent.includes('aktuelle Einweisung')`));
  await user.capture('meine-einweisungen');
  await user.visit(origin+'/portal');
  assert.equal(await user.evaluate(`!!document.querySelector('a[href="/training#archived-instructions"]')`),true);
  await user.visit(origin+'/training/attempts/1');
  assert.equal(await user.evaluate(`!!document.querySelector('[data-archived-version="1"]')`),true);
  await pending.visit(origin+'/training');
  assert.equal(await pending.evaluate(`document.querySelectorAll('[data-archived-version]').length`),2);
  assert.ok(await pending.evaluate(`document.querySelector('[data-archived-version="3"]').textContent.includes('Keine aktuelle Fassung')`));
  assert.ok(await pending.evaluate(`document.querySelector('[data-archived-version="3"]').textContent.includes('Kein Grund hinterlegt')`));
  await pending.capture('ohne-ersatz');
  assert.equal(await pending.evaluate(`fetch('/training/versions/1/start',{method:'POST',headers:{'Content-Type':'application/x-www-form-urlencoded'},body:new URLSearchParams({csrf:document.querySelector('[name=csrf]').value})}).then(r=>r.status)`),409);
  await user.visit(origin+'/profile');
  await user.submit('form[action="/profile/language"]',{ui_language:'en'});
  await user.visit(origin+'/training');
  assert.ok(await user.evaluate(`document.querySelector('[data-archived-version="1"]').textContent.includes('Archived instruction')`));
  assert.equal(await user.evaluate(`document.querySelector('[data-archived-version="1"] .archive-reason').textContent`),reason);
  await user.capture('english');
  await user.evaluate(`document.querySelector('[data-archived-version="1"] a').click()`);
  await user.waitFor(`location.hash==='#training-1'`);
  await user.submit('form[action="/training/versions/2/start"]');
  await user.waitFor(`location.pathname==='/training/attempts/4'`);
  assert.equal(await user.evaluate(`!!document.querySelector('[data-archived-version]')`),false);
  assert.equal(await user.evaluate(`!!document.querySelector('input[name=reading_name]')`),false);
  assert.ok(await user.evaluate(`document.body.textContent.includes('Open every page before confirming')`));

  await admin.visit(origin+'/admin/training/versions/2');
  const moduleForm='form[action="/admin/training/1/archive"]';
  await admin.evaluate(`document.querySelector(${JSON.stringify(moduleForm)}).closest('details').open=true`);
  assert.equal(await admin.evaluate(`document.querySelector(${JSON.stringify(moduleForm)}).querySelector('[name=archive_reason]').required`),true);
  assert.equal(await admin.evaluate(`document.querySelector(${JSON.stringify(moduleForm)}).checkValidity()`),false);
  await admin.capture('modul-grund');
  const moduleReason='Das gesamte Modul wurde ersetzt. Bitte kontaktiere das MakerLab-Team.';
  await admin.submit(moduleForm,{archive_reason:moduleReason});
  await admin.waitFor(`location.pathname==='/admin/training'`);
  await admin.visit(origin+'/admin/training/versions/2');
  assert.equal(await admin.evaluate(`Array.from(document.querySelectorAll('.archive-reason')).some(e=>e.textContent===${JSON.stringify(moduleReason)})`),true);
  await user.visit(origin+'/profile');
  await user.submit('form[action="/profile/language"]',{ui_language:'de'});
  await user.visit(origin+'/training');
  assert.equal(await user.evaluate(`Array.from(document.querySelectorAll('[data-archived-version] .archive-reason')).every(e=>e.textContent===${JSON.stringify(moduleReason)})`),true);
  assert.equal(await user.evaluate(`document.querySelectorAll('[data-archived-version] a').length`),0);
  assert.equal(await user.evaluate(`Array.from(document.querySelectorAll('[data-archived-version]')).every(e=>e.querySelectorAll('p').length<=3)`),true);
  await user.capture('modul-hinweis');
  console.log('Required archive reason, persisted multiline reason, own-history notice/markers, valid record preservation, portal hint, completed attempt, legacy fallback/no replacement, blocked old start, EN/DE and fresh replacement attempt verified. Twelve screenshots captured, including the module archive reason and compact module notice.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
