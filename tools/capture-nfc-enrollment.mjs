// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8772';
const httpTest=process.argv.includes('--http-test');
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-nfc-enroll-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',[
  '--headless=new','--disable-gpu','--no-first-run','--disable-extensions',
  '--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{windowsHide:true,stdio:'ignore'});
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
const sockets=[];
let confirmDialogs=true;
async function connect(url){
  const socket=new WebSocket(url);sockets.push(socket);
  await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
  let sequence=0;const pending=new Map();
  socket.onmessage=({data})=>{const message=JSON.parse(data);if(message.method==='Page.javascriptDialogOpening'){socket.send(JSON.stringify({id:++sequence,method:'Page.handleJavaScriptDialog',params:{accept:confirmDialogs}}));return;}const item=pending.get(message.id);if(!item)return;pending.delete(message.id);clearTimeout(item.timer);message.error?item.reject(Error(JSON.stringify(message.error))):item.resolve(message.result);};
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
        await writeFile(`docu/screenshots/nfc-enroll-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId,targetId};
  };
  const page=await newPage();
  const machine=async(endpoint,body={},token)=>{
    const response=await fetch(origin+'/api/nfc-reader/'+endpoint,{method:'POST',
      headers:{'Content-Type':'application/json','X-MakerLab-Enrollment':'1',...(httpTest?{'X-MakerLab-HTTP-Test':'1'}:{}),...(token?{'Authorization':'Bearer '+token}:{})},body:JSON.stringify(body)});
    assert.ok(response.ok,`Machine endpoint ${endpoint}: ${response.status}`);
    return response.json();
  };
  await page.login(1);
  if(httpTest){
    const denied=await fetch(origin+'/api/nfc-reader/pair',{method:'POST',headers:{'Content-Type':'application/json','X-MakerLab-Enrollment':'1','X-MakerLab-HTTP-Test':'1'},body:JSON.stringify({name:'Disabled test reader'})});
    assert.equal(denied.status,403);
    await page.visit(origin+'/admin/settings');
    assert.equal(await page.evaluate(`document.querySelector('#nfc-reader-test [name=enabled]').checked`),false);
    await page.capture('http-off');
    await page.submit('#nfc-reader-test form',{enabled:true});
    await page.waitFor(`document.querySelector('#nfc-reader-test [name=enabled]').checked`);
    await page.capture('http-on');
  }
  await page.visit(origin+'/admin/nfc-cards');await page.capture('register');
  assert.equal(await page.evaluate(`document.querySelector('nav [aria-current="page"]').textContent.includes('NFC-Karten verwalten')`),true);
  const paired=await machine('pair',{name:'Synthetic Contactless Reader'});
  await page.visit(origin+'/admin/nfc-reader');
  await page.submit('main form',{code:paired.code});
  await page.waitFor(`document.querySelector('main').textContent.includes('Synthetic Contactless Reader')`);
  await page.capture('reader');
  await page.visit(origin+'/admin/accounts/2');
  assert.ok(await page.evaluate(`!!document.querySelector('main a[href$="/cards#scan"]')`));
  await page.visit(origin+'/admin/accounts/2/cards');
  await page.capture('account');
  confirmDialogs=false;
  await page.submit('[data-nfc-enrollment]');
  assert.equal(await page.evaluate('location.pathname'),'/admin/accounts/2/cards');
  assert.equal((await machine('poll',{},paired.token)).job_id,null);
  confirmDialogs=true;
  await page.submit('[data-nfc-enrollment]');
  await page.waitFor(`!!document.querySelector('[data-nfc-scan][data-state="pending"]')`);
  await page.capture('waiting');
  const pending=await machine('poll',{},paired.token);
  assert.ok(pending.job_id);
  await machine('capture',{job_id:pending.job_id,uid:'04010203040506'},paired.token);
  await page.waitFor(`!!document.querySelector('[data-nfc-uid]')`);
  await page.capture('review');
  await page.submit('[data-nfc-save]',{label:'Neue Studienkarte',confirm_save:true});
  await page.waitFor(`location.pathname==='/admin/accounts/2/cards'`);
  assert.equal(await page.evaluate(`document.querySelector('main').textContent.includes('04010203040506')`),false);
  assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 1 von 1')`));
  await page.capture('saved');
  await page.visit(origin+'/admin/accounts/3/cards');
  assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 2 von 3')`));
  assert.equal(await page.evaluate(`document.querySelector('[data-nfc-mode]').value`),'add');
  await page.submit('[data-nfc-enrollment]');
  await page.waitFor(`!!document.querySelector('[data-nfc-scan][data-state="pending"]')`);
  const employee=await machine('poll',{},paired.token);
  await machine('capture',{job_id:employee.job_id,uid:'55667788'},paired.token);
  await page.waitFor(`!!document.querySelector('[data-nfc-uid]')`);
  await page.submit('[data-nfc-save]',{label:'Dritte Teamkarte',confirm_save:true});
  await page.waitFor(`location.pathname==='/admin/accounts/3/cards'`);
  assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 3 von 3')`));
  assert.equal(await page.evaluate(`document.querySelector('[data-nfc-mode]').value`),'replace');
  await page.capture('employee');
  await page.submit('[data-nfc-enrollment]');
  await page.waitFor(`!!document.querySelector('[data-nfc-scan][data-state="pending"]')`);
  const offline=await machine('poll',{},paired.token);
  await machine('capture',{job_id:offline.job_id,uid:'A1B2C3D4'},paired.token);
  await page.waitFor(`!!document.querySelector('[data-nfc-uid]')`);
  await page.command('Network.enable');
  await page.command('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
  await page.waitFor(`!document.querySelector('[data-nfc-uid]') && !document.querySelector('[data-nfc-error]').hidden`);
  await page.command('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  await page.submit('[data-nfc-cancel]');
  await page.waitFor(`location.pathname==='/admin/accounts/3/cards'`);
  assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 3 von 3')`));
  await page.command('Emulation.setScriptExecutionDisabled',{value:true});
  await page.visit(origin+'/admin/accounts/2/cards');
  assert.ok(await page.evaluate(`!!document.querySelector('[data-nfc-confirm-fallback]') && !document.querySelector('[data-nfc-confirm-fallback]').hidden`));
  await page.command('Emulation.setScriptExecutionDisabled',{value:false});
  await page.visit(origin+'/admin/nfc-cards?q=Neue');
  assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Gefundene Karten: 1')`));
  if(httpTest){
    await page.visit(origin+'/admin/settings');
    await page.submit('#nfc-reader-test form',{enabled:false});
    await page.waitFor(`!document.querySelector('#nfc-reader-test [name=enabled]').checked`);
    const revoked=await fetch(origin+'/api/nfc-reader/poll',{method:'POST',headers:{'Content-Type':'application/json','X-MakerLab-Enrollment':'1','X-MakerLab-HTTP-Test':'1','Authorization':'Bearer '+paired.token},body:'{}'});
    assert.equal(revoked.status,403);
    await page.visit(origin+'/admin/accounts/3/cards');
    assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 3 von 3')`));
    console.log('Verified HTTP backend switch: default off, explicit enable, full enrollment flow and revoke on disable with saved cards preserved.');
  }
  console.log('Verified: pairing, confirmation cancel/accept, explicit replacement, three employee cards, offline UID removal, native fallback and register filter.');
} finally {
  for(const socket of sockets)socket.close();
  chrome.kill();
}
