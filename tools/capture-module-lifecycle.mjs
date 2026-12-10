// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8779';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-module-filters-'));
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
  let endpoint;
  for(let n=0;n<100;n++){try{endpoint=await(await fetch(`http://127.0.0.1:${port}/json/version`)).json();break;}catch{await delay(100);}}
  assert.ok(endpoint,'Chrome debugging endpoint did not become available');
  const browser=await connect(endpoint.webSocketDebuggerUrl);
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
        await writeFile(`docu/screenshots/module-lifecycle-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId,targetId};
  };




  await mkdir('docu/screenshots',{recursive:true});
  const admin=await newPage(), user=await newPage();
  await admin.login(1); await user.login(2);
  await admin.visit(origin+'/admin/training/versions/1');
  assert.ok(await admin.evaluate(`document.querySelector('[data-version-archive] button').textContent.includes('Nur Version 1 (de) archivieren')`));
  assert.equal(await admin.evaluate(`document.querySelectorAll('input[name=confirm_all_versions]').length`),0);
  await admin.evaluate(`document.querySelector('[data-version-archive]').closest('details').open=true`);
  await admin.capture('version-scope');
  await admin.submit('[data-version-archive]',{archive_reason:'Version 1 durch Version 2 ersetzt.'});
  await admin.waitFor(`document.body.innerText.includes('Nur Version 1 (de) wurde archiviert')`);
  await admin.visit(origin+'/admin/training');
  const status=async id=>admin.evaluate(`document.querySelector('a[href="/admin/training/versions/${id}"]').closest('tr').children[5].textContent`);
  assert.equal((await status(1)).trim(),'Archiviert');
  assert.equal((await status(2)).trim(),'Veröffentlicht');
  await admin.capture('version-isolated');
  await user.visit(origin+'/training');
  await user.submit('form[action="/training/versions/2/start"]');
  await user.waitFor(`location.pathname==='/training/attempts/1'`);
  await admin.visit(origin+'/admin/training/1/lifecycle');
  assert.equal(await admin.evaluate(`document.querySelectorAll('[data-module-versions] li').length`),3);
  await admin.capture('module-confirmation');
  // Bypass browser validation to verify that the server requires the explicit scope acknowledgement.
  await admin.evaluate(`(()=>{const form=document.querySelector('[data-module-archive] form');form.elements.archive_reason.value='Modul vollständig stilllegen';form.noValidate=true;form.requestSubmit();})()`);
  await admin.waitFor(`!!document.querySelector('[role=alert]')`);
  assert.ok(await admin.evaluate(`document.querySelector('[role=alert]').textContent.includes('Bestätige ausdrücklich')`));
  await admin.visit(origin+'/admin/training/1/lifecycle');
  await admin.submit('[data-module-archive] form',{archive_reason:'Modul versehentlich als Ganzes archiviert.',confirm_all_versions:true});
  await admin.waitFor(`!!document.querySelector('[data-module-reactivate]')`);
  await admin.capture('module-blocked');
  await user.visit(origin+'/training/attempts/1');
  assert.equal(await user.evaluate(`document.querySelectorAll('form[action$="/start"]').length`),0);
  await admin.visit(origin+'/admin/training/versions/2');
  assert.equal(await admin.evaluate(`document.querySelectorAll('[data-version-archive]').length`),0);
  assert.ok(await admin.evaluate(`document.body.innerText.includes('Das gesamte Modul ist archiviert')`));
  await admin.visit(origin+'/admin/training/1/lifecycle');
  await admin.submit('[data-module-reactivate] form',{reactivation_reason:'Nur V1 sollte archiviert bleiben. V2 wird weiter benötigt.',confirm_reactivation:true});
  await admin.waitFor(`!!document.querySelector('[data-module-archive]')`);
  await admin.capture('module-restored');
  await admin.visit(origin+'/admin/training');
  assert.equal((await status(1)).trim(),'Archiviert');
  assert.equal((await status(2)).trim(),'Veröffentlicht');
  await user.visit(origin+'/training/attempts/1');
  assert.ok(await user.evaluate(`document.body.innerText.includes('Read the instruction')`));
  assert.equal(await user.evaluate(`fetch('/admin/training/1/lifecycle').then(r=>r.status)`),403);
  await admin.visit(origin+'/profile');
  await admin.submit('form[action="/profile/language"]',{ui_language:'en'});
  await admin.visit(origin+'/admin/training/1/lifecycle');
  assert.ok(await admin.evaluate(`document.body.innerText.includes('Archive entire module — all versions and languages')`));
  console.log('Verified V1-only archive keeps V2 published, separate whole-module confirmation and server acknowledgement, raw statuses, reactivation preserving V1 archive and V2 availability, DE/EN, permissions and desktop/mobile layout. Ten screenshots captured.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
