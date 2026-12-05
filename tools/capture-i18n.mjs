// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8767';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-i18n-'));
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
        await writeFile(`docu/screenshots/language-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  await mkdir('docu/screenshots',{recursive:true});
  const user=await newPage(),otherSession=await newPage(),admin=await newPage();
  await user.login(2);await otherSession.login(2);await admin.login(1);
  assert.equal(await user.evaluate('document.documentElement.lang'),'en');
  await user.visit(origin+'/profile');
  await user.submit('form[action="/profile/language"]',{ui_language:'de'});
  await user.waitFor(`document.documentElement.lang==='de'`);
  assert.equal(await user.evaluate(`document.querySelector('[name=ui_language]').value`),'de');
  await user.capture('profil-de');
  await otherSession.visit(origin+'/portal');
  assert.equal(await otherSession.evaluate('document.documentElement.lang'),'de');
  await user.visit(origin+'/portal');await user.capture('startseite-de');
  await user.visit(origin+'/training');
  assert.equal(await user.evaluate(`document.querySelector('h1').textContent`),'Meine Einweisungen.');
  assert.equal(await user.evaluate(`document.querySelector('h3').textContent`),'Synthetic training');
  await user.submit('form[action="/training/versions/1/start"]');
  await user.waitFor(`location.pathname==='/training/attempts/1'`);
  assert.equal(await user.evaluate(`document.querySelector('h1').textContent`),'Synthetic training');
  await user.evaluate(`document.querySelector('a[href^="/training/attempts/1/pages/"]').click()`);
  await user.waitFor(`document.querySelector('.pdf-page-image')?.complete`);
  await user.capture('pdf-de');
  await user.visit(origin+'/messages/1');
  await user.command('Emulation.setFocusEmulationEnabled',{enabled:true});
  await user.waitFor(`document.querySelector('[data-chat-unread]').dataset.count==='0'`);
  assert.equal(await user.evaluate(`document.querySelector('#message-2 .chat-body').textContent`),'Your English chat text stays unchanged.');
  assert.equal(await user.evaluate(`document.querySelector('#message-2 [data-delivery]').textContent`),'Gelesen');
  await user.capture('chat-de');
  await user.command('Network.enable');
  await user.command('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
  await user.submit('.chat-compose',{body:'Keep this draft unchanged'});
  await user.waitFor(`document.querySelector('#chat-status').textContent==='Verbindung fehlgeschlagen. Versuche es erneut.'`);
  assert.equal(await user.evaluate(`document.querySelector('[name=body]').value`),'Keep this draft unchanged');
  await user.command('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  await user.visit(origin+'/portal');
  assert.equal(await admin.evaluate('document.documentElement.lang'),'en');
  await admin.visit(origin+'/messages/1');await admin.submit('.chat-compose',{body:'A new message while the portal is open'});
  await user.waitFor(`document.querySelector('[data-chat-unread]').dataset.count==='1'`);
  assert.equal(await user.evaluate(`document.querySelector('[data-chat-unread-label]').textContent`),'1 ungelesene Nachricht');
  await admin.visit(origin+'/profile');await admin.submit('form[action="/profile/language"]',{ui_language:'de'});
  await admin.visit(origin+'/admin/settings/permissions');await admin.capture('berechtigungen-de');
  await admin.evaluate(`document.querySelector('.permission-check input:not(:disabled)').click()`);
  assert.equal(await admin.evaluate(`['Erlaubt','Nicht erlaubt'].includes(document.querySelector('.permission-check input:not(:disabled)').nextElementSibling.textContent)`),true);
  await admin.visit(origin+'/admin/accounts/2');
  assert.equal(await admin.evaluate('document.documentElement.lang'),'de');
  assert.equal(await admin.evaluate(`document.querySelector('header .signed-in-user').textContent.includes('Robin Admin')`),true);
  await user.submit('header .session-controls form');
  await user.waitFor(`location.pathname==='/login'`);
  assert.equal(await user.evaluate('document.documentElement.lang'),'en');
  await user.login(2);assert.equal(await user.evaluate('document.documentElement.lang'),'de');
  await user.visit(origin+'/profile');await user.submit('form[action="/profile/language"]',{ui_language:'en'});
  await user.waitFor(`document.documentElement.lang==='en'`);await user.capture('profil-en');
  await otherSession.visit(origin+'/portal');assert.equal(await otherSession.evaluate('document.documentElement.lang'),'en');
  console.log('PASS: saved German/English across logout and sessions, separate accounts, PDF content unchanged, German chat receipts/polling/offline error, localized matrix controls, desktop/mobile layouts.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
