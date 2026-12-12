// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8790';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-backup-ui-'));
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
        await writeFile(`docu/screenshots/backup-hiwi-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  await mkdir('docu/screenshots',{recursive:true});

  const admin=await newPage(), hiwi=await newPage(), destination=await newPage();
  await admin.login(1);await hiwi.login(2);
  await admin.visit(origin+'/admin/settings/backups');await admin.capture('datensicherung');
  assert.equal(await admin.evaluate(`document.querySelector('.settings-tabs [aria-current=page]').textContent`),'Datensicherung');
  const exported=await admin.evaluate(`fetch('/admin/settings/backups/export',{method:'POST',body:new URLSearchParams({csrf:document.querySelector('input[name=csrf]').value})}).then(async r=>({status:r.status,cache:r.headers.get('Cache-Control'),bytes:(await r.arrayBuffer()).byteLength}))`);
  assert.equal(exported.status,200);assert.equal(exported.cache,'no-store');assert.ok(exported.bytes>1000);
  const privateData=async page=>assert.equal(await page.evaluate(`/PRIVATE-FIRST|PRIVATE-LAST|PRIVATE-STREET/.test(document.body.innerHTML)`),false);
  await hiwi.visit(origin+'/admin');await privateData(hiwi);await hiwi.capture('hiwi-konten');
  assert.equal(await hiwi.evaluate(`!!document.querySelector('a[href="/admin/accounts/3/training"]')`),true);
  await hiwi.visit(origin+'/admin/accounts/3/training');await privateData(hiwi);await hiwi.capture('hiwi-einweisungen');
  assert.equal(await hiwi.evaluate(`document.body.innerText.includes('Persönliche Einweisung noch erforderlich')`),true);
  await hiwi.visit(origin+'/admin/personal-instructions');await privateData(hiwi);await hiwi.capture('hiwi-aufgaben');
  assert.equal(await hiwi.evaluate(`[...document.querySelectorAll('main a')].some(a=>a.textContent.includes('Einweisung durchf'))`),false);
  await hiwi.command('Page.navigate',{url:origin+'/messages/new?recipient=3'});await hiwi.waitFor(`document.readyState==='complete' && location.pathname.startsWith('/messages/') && !location.pathname.endsWith('/new')`);await privateData(hiwi);await hiwi.capture('hiwi-chat');
  await destination.visit('http://127.0.0.1:8791/login');
  await destination.submit('main form',{email:'test-1@hs-pforzheim.de',password:'synthetic-password-123'});
  await destination.waitFor(`location.pathname==='/portal'`);
  await destination.visit('http://127.0.0.1:8791/admin/settings/backups');
  const {root}=await destination.command('DOM.getDocument');
  const {nodeId}=await destination.command('DOM.querySelector',{nodeId:root.nodeId,selector:'input[name=backup]'});
  await destination.command('DOM.setFileInputFiles',{nodeId,files:[path.resolve('.test-artifacts/v0610-browser-backup.zip')]});
  await destination.submit('form[enctype="multipart/form-data"]',{password:'synthetic-password-123',confirm:'RESTORE',replace:true});
  await destination.waitFor(`location.pathname==='/login'`);
  assert.equal(await destination.evaluate(`document.body.innerText.includes('Backup imported')`),true);
  await destination.submit('main form',{email:'test-1@hs-pforzheim.de',password:'synthetic-password-123'});
  await destination.waitFor(`location.pathname==='/portal'`);
  await destination.visit('http://127.0.0.1:8791/admin/settings/backups');
  assert.ok(await destination.evaluate(`document.querySelectorAll('a[href*="/backups/safety/"]').length>0`));
  console.log('PASS: database export, confirmed import into a second installation, sign-out/new sign-in, safety download link, Hiwi email/training/chat without private profile fields, German desktop/mobile.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
