// Isolated browser QA only. The preview gateway supplies a synthetic identity.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const portal='https://127.0.0.1:8777',terminal='https://127.0.0.1:8778';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-stations-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',[
  '--headless=new','--disable-gpu','--no-first-run','--disable-extensions','--ignore-certificate-errors',
  '--remote-debugging-port=0',`--user-data-dir=${profile}`,'about:blank'],{windowsHide:true,stdio:'ignore'});
const delay=ms=>new Promise(resolve=>setTimeout(resolve,ms));
let socket;
try{
  let port;
  for(let n=0;n<100;n++){try{port=(await readFile(path.join(profile,'DevToolsActivePort'),'utf8')).split('\n')[0];break;}catch{await delay(100);}}
  assert.ok(port);
  const targets=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
  socket=new WebSocket(targets.find(t=>t.type==='page').webSocketDebuggerUrl);
  await new Promise((resolve,reject)=>{socket.onopen=resolve;socket.onerror=reject;});
  const pending=new Map();let sequence=0;
  socket.onmessage=({data})=>{const message=JSON.parse(data),item=pending.get(message.id);if(!item)return;pending.delete(message.id);clearTimeout(item.timer);message.error?item.reject(Error(JSON.stringify(message.error))):item.resolve(message.result);};
  const command=(method,params={})=>new Promise((resolve,reject)=>{const id=++sequence;const timer=setTimeout(()=>reject(Error(method+' timeout')),20000);pending.set(id,{resolve,reject,timer});socket.send(JSON.stringify({id,method,params}));});
  const evaluate=async expression=>{const result=await command('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});assert.ok(!result.exceptionDetails,JSON.stringify(result.exceptionDetails));return result.result.value;};
  const waitFor=async expression=>{for(let n=0;n<100;n++){if(await evaluate(expression))return;await delay(100);}const state=await evaluate('({url:location.href,text:document.body.innerText.slice(0,1200)})');throw Error('Condition failed: '+expression+'; page: '+JSON.stringify(state));};
  const visit=async url=>{await command('Page.navigate',{url});await waitFor(`document.readyState==='complete' && location.href===${JSON.stringify(url)}`);};
  const submit=async(selector,values={})=>{assert.ok(await evaluate(`(()=>{const form=document.querySelector(${JSON.stringify(selector)});if(!form)throw Error('Form missing');for(const[key,value]of Object.entries(${JSON.stringify(values)})){const field=form.elements.namedItem(key);if(field.type==='checkbox')field.checked=value;else field.value=value;}if(!form.checkValidity())return false;form.requestSubmit();return true;})()`));await delay(400);};
  const capture=async name=>{
    for(const [width,mobile]of[[1440,false],[390,true]]){
      await command('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:1,mobile});await delay(250);
      const state=await evaluate(`({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length,labels:[...document.querySelectorAll('input:not([type=hidden]),select,textarea')].every(e=>e.labels.length>0),title:document.title})`);
      assert.ok(state.scroll<=state.width,`${name} overflow ${width}`);assert.equal(state.broken,0);assert.ok(state.labels);assert.ok(state.title.includes('0.5.0'));
      const metrics=await command('Page.getLayoutMetrics');const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:Math.ceil(metrics.cssContentSize.height),scale:1}});
      await writeFile(`docu/screenshots/nfc-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
    }
    console.log(name+': desktop/mobile labels, assets and layout verified');
  };
  const scan=async uid=>{await evaluate(`fetch('/api/scan',{method:'POST',headers:{'Content-Type':'application/json','X-MakerLab-Reader':'1'},body:JSON.stringify({uid:${JSON.stringify(uid)},request_id:crypto.randomUUID()})}).then(r=>{if(!r.ok)throw Error('Scan rejected');return r.json()})`);await delay(1200);};
  await command('Page.enable');await mkdir('docu/screenshots',{recursive:true});
  await visit(portal+'/login');await submit('main form',{email:'test-1@hs-pforzheim.de',password:'synthetic-password-123'});
  await waitFor(`location.pathname==='/portal'`);
  await visit(portal+'/admin/settings/stations');await capture('stationen');
  await visit(portal+'/admin/accounts/2/cards');
  await submit('form:has(input[name=action][value=assign])',{uid:'A1B2C3D4',label:'Synthetic spare'});
  await waitFor(`document.body.innerText.includes('Synthetic spare')`);await capture('karten');
  await visit(portal+'/attendance?scope=team');await capture('anwesenheit');
  await visit(terminal+'/terminal');await delay(1200);await capture('ruhezustand');
  assert.equal(await evaluate(`document.body.innerText.trim()`),'');
  await scan('01020304');await capture('scan');
  await evaluate(`document.querySelector('button[value=in]').click()`);await waitFor(`document.body.innerText.includes('You have an open visit.')`);
  await capture('kommen');await delay(2200);await scan('01020304');
  await evaluate(`document.querySelector('button[value=out]').click()`);await waitFor(`document.body.innerText.includes('You are currently checked out.')`);
  await scan('05060708');await evaluate(`document.querySelector('details').open=true`);
  await submit('form[action="/terminal/login"]',{password:'synthetic-password-123'});await waitFor(`location.pathname==='/terminal/staff'`);
  await submit('main form[method=get]',{q:'Synthetic'});await waitFor(`document.body.innerText.includes('test-2@hs-pforzheim.de')`);await capture('teamsuche');
  await visit(terminal+'/terminal/people/2');await capture('team-nachweise');
  await visit(terminal+'/terminal/certificates/1/file');await capture('pdf-pruefung');
  await visit(terminal+'/terminal/people/2');
  await submit('form:has(input[name=action][value=practice])',{confirmed:true});await waitFor(`document.body.innerText.includes('Confirmation saved')`);
  const dates={completed_on:new Date().toISOString().slice(0,10),expires_on:new Date(Date.now()+30*86400000).toISOString().slice(0,10),confirmed:true};
  await submit('form:has(input[name=action][value=accept])',dates);await waitFor(`document.querySelector('input[value=certificate_practice]')!==null`);
  await submit('form:has(input[name=action][value=certificate_practice])',{confirmed:true});await waitFor(`document.body.innerText.includes('Confirmation saved')`);
  await capture('team-bestaetigt');
  await command('Network.enable');await command('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});await delay(1300);
  assert.equal(await evaluate(`document.querySelector('#terminal-content').innerText`),'');
  await command('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});await delay(1500);
  await waitFor(`document.body.innerText.includes('Synthetic User')`);
  await delay(31000);await waitFor(`location.pathname==='/terminal' && document.body.innerText.trim()===''`);
  console.log('PASS: explicit arrival/departure, password staff login, search, protected PDF images, practice and external recognition, offline privacy clearing and real inactivity timeout. Browser device identity simulated; real mTLS tested separately.');
  await command('Browser.close');
}finally{socket?.close();chrome.kill();}
