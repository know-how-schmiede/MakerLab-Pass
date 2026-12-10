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
        await writeFile(`docu/screenshots/enrollment-064-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId,targetId};
  };
  const page=await newPage();
  await page.login(1);
  await page.visit(origin+'/admin/nfc-reader');
  assert.equal(await page.evaluate(`!!document.querySelector('[name=code]')`),false);
  await page.capture('leer');
  await page.visit(origin+'/admin/settings');
  await page.submit('#nfc-reader-test form',{enabled:true});
  const keyFor=async station=>{
    await page.visit(origin+'/admin/settings/stations');
    const selector=`form[action$="/${station}/enrollment-key"]`;
    await page.evaluate(`(()=>{const form=document.querySelector(${JSON.stringify(selector)});form.querySelector('[name=confirm]').checked=true;form.requestSubmit(form.querySelector('[value=issue]'));})()`);
    await page.waitFor(`!!document.querySelector('[data-enrollment-key]')`);
    return page.evaluate(`document.querySelector('[data-enrollment-key]').textContent`);
  };
  const token=await keyFor(1);
  await keyFor(2);
  const machine=async(endpoint,body={reader_ready:true})=>{
    const response=await fetch(origin+'/api/enrollment-station/'+endpoint,{method:'POST',headers:{'Content-Type':'application/json','X-MakerLab-Enrollment':'1','Authorization':'Bearer '+token},body:JSON.stringify(body)});
    assert.ok(response.ok,`Machine ${endpoint}: ${response.status}`);return response.json();
  };
  await machine('poll');
  let heartbeat=setInterval(()=>machine('poll').catch(()=>{}),1000);
  try {
    await page.visit(origin+'/admin/nfc-reader');
    assert.ok(await page.evaluate(`document.querySelector('[name=station_id]').textContent.includes('Verfügbar')`));
    assert.ok(await page.evaluate(`document.querySelector('[name=station_id]').textContent.includes('Nicht erreichbar')`));
    await page.capture('uebersicht');
    await page.submit('main form',{account_id:'2',station_id:'1'});
    await page.waitFor(`location.pathname==='/admin/accounts/2/cards' && document.querySelector('[name=station_id]').value==='1'`);
    await page.capture('auswahl');
    await page.submit('form:has([name=station_id])',{station_id:'1'});
    await page.waitFor(`!!document.querySelector('[data-nfc-scan][data-state=pending]')`);
    const review=await page.evaluate('location.href');
    await page.capture('warten');
    const other=await newPage();await other.login(1);await other.visit(origin+'/admin/nfc-reader');
    assert.ok(await other.evaluate(`document.querySelector('[name=station_id] [value="1"]').disabled`));
    await other.capture('belegt');
    const job=await machine('poll');
    await machine('capture',{job_id:job.job_id,uid:'01020304'});
    await page.waitFor(`!!document.querySelector('[data-nfc-uid]')`);
    await page.capture('pruefen');
    await page.submit('[data-nfc-save]',{confirm_save:true,label:'Testkarte'});
    await page.waitFor(`location.pathname==='/admin/accounts/2/cards'`);
    assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 1 von 1')`));
    assert.equal((await machine('poll')).job_id,null);
    await page.capture('gespeichert');
    await page.submit('form:has([name=station_id])',{station_id:'1'});
    await page.waitFor(`!!document.querySelector('[data-nfc-scan][data-state=pending]')`);
    await machine('poll',{reader_ready:false});
    await page.waitFor(`!document.querySelector('[data-nfc-error]').hidden`);
    assert.equal(await page.evaluate(`!!document.querySelector('[data-nfc-uid]')`),false);
    await page.capture('abbruch');
    await page.submit('[data-nfc-cancel]');
    await page.waitFor(`location.pathname==='/admin/accounts/2/cards'`);
    assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 1 von 1')`));
    const deletionPath=await page.evaluate(`new URL(document.querySelector('a[href$="/delete"]').href).pathname`);
    await page.visit(origin+deletionPath);
    await page.capture('loeschen');
    await page.visit(origin+'/admin/accounts/2/cards');
    assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 1 von 1')`));
    await page.visit(origin+deletionPath);
    await page.submit('main form',{confirmed:true});
    await page.waitFor(`location.pathname==='/admin/accounts/2/cards'`);
    assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 0 von 1')`));
    await page.capture('geloescht');
    await machine('poll');
    await page.submit('form:has([name=station_id])',{station_id:'1'});
    await page.waitFor(`!!document.querySelector('[data-nfc-scan][data-state=pending]')`);
    const fresh=await machine('poll');
    await machine('capture',{job_id:fresh.job_id,uid:'01020304'});
    await page.waitFor(`!!document.querySelector('[data-nfc-uid]')`);
    await page.submit('[data-nfc-save]',{confirm_save:true,label:'Neu registrierte Testkarte'});
    await page.waitFor(`location.pathname==='/admin/accounts/2/cards'`);
    assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Aktive Karten: 1 von 1')`));
    assert.equal(await page.evaluate(`fetch(${JSON.stringify(deletionPath)},{credentials:'same-origin'}).then(r=>r.status)`),404);
    await page.capture('neu-registriert');
    await page.visit(origin+'/admin/accounts/3/cards');
    assert.ok(await page.evaluate(`document.querySelector('main').textContent.includes('Erstpasswortwechsel')`));
    await page.capture('kontohinweis');
    console.log('Verified explicit card deletion/cancellation, full fresh registration of same UID, unused old card number and account-readiness notice.');
    for (const endpoint of ['pair','poll','capture']) {
      assert.equal((await fetch(origin+'/api/nfc-reader/'+endpoint,{method:'POST',headers:{'Content-Type':'application/json'},body:'{}'})).status,404);
    }
    console.log('Verified station overview/account preselection, removed pairing API, available/offline/busy, explicit save and reader failure; desktop/mobile.');
  } finally {clearInterval(heartbeat);}
} finally {
  for(const socket of sockets)socket.close();
  chrome.kill();
}
