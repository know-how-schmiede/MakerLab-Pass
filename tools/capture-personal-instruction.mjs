// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8778';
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
        await writeFile(`docu/screenshots/personal-instruction-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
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
  await admin.visit(origin+'/admin/training/versions/2');
  const upload = async filename=>{
    const root=await admin.command('DOM.getDocument');
    const {nodeId}=await admin.command('DOM.querySelector',{nodeId:root.root.nodeId,selector:'[data-checklist-editor] input[type=file]'});
    await admin.command('DOM.setFileInputFiles',{nodeId,files:[path.resolve(filename)]});
    await admin.submit('[data-checklist-editor] form');
    await admin.waitFor(`document.readyState==='complete' && !!document.querySelector('[data-checklist-editor]')`);
  };
  await writeFile('.local/browser-personal-invalid.md','# Leere Kategorie\n');
  await upload('.local/browser-personal-invalid.md');
  assert.ok(await admin.evaluate(`document.querySelector('[role=alert]').textContent.includes('mindestens einen Checkpunkt')`));
  await writeFile('.local/browser-personal.md','# Sicherheit\n- Not-Aus gemeinsam besprochen\n- Zulässige Materialien erklärt\n\n# Durchführung\n- Testauftrag gemeinsam durchgeführt\n');
  await upload('.local/browser-personal.md');
  assert.equal(await admin.evaluate(`document.querySelectorAll('[data-checklist-editor] input[type=checkbox]').length`),3);
  await admin.capture('checklist-preview');
  await admin.visit(origin+'/portal');
  assert.ok(await admin.evaluate(`document.querySelector('[data-personal-tasks]').textContent.includes('Sam Teilnehmer')`));
  await admin.capture('staff-dashboard');
  await admin.visit(origin+'/admin/training/attempts/1/personal');
  const submitProtocol=async(action, selected, confirmed=false)=>{
    await admin.evaluate(`(()=>{const form=document.querySelector('[data-personal-form]');for(const box of form.querySelectorAll('[name=checked]'))box.checked=${JSON.stringify(selected)}.includes(box.value);form.elements.notes.value='Testauftrag gemeinsam durchgeführt. Rückfragen wurden besprochen.';form.elements.confirmed.checked=${confirmed};form.requestSubmit(form.querySelector('button[value=${action}]'));})()`);
    await delay(400);
  };
  await submitProtocol('save',['1']);
  await admin.waitFor(`document.readyState==='complete' && document.querySelectorAll('[name=checked]:checked').length===1`);
  await admin.capture('staff-draft');
  // Reject an incomplete finalization; preserve input and stay in the draft.
  await submitProtocol('confirm',['1'],true);
  await admin.waitFor(`!!document.querySelector('[role=alert]')`);
  assert.ok(await admin.evaluate(`document.querySelector('[role=alert]').textContent.includes('alle Checkpunkte')`));
  // A real native confirmation dialog must support cancel and accept.
  const cancelled=submitProtocol('confirm',['1','2','3'],true);
  await delay(400);await admin.command('Page.handleJavaScriptDialog',{accept:false});await cancelled;
  assert.ok(await admin.evaluate(`!!document.querySelector('button[value=confirm]')`));
  const accepted=submitProtocol('confirm',['1','2','3'],true);
  await delay(400);await admin.command('Page.handleJavaScriptDialog',{accept:true});await accepted;
  await admin.waitFor(`document.body.innerText.includes('Die Teilnehmerbestätigung steht aus')`);
  await admin.capture('staff-waiting');
  await user.visit(origin+'/portal');
  assert.ok(await user.evaluate(`!!document.querySelector('[data-personal-pending]')`));
  await user.visit(origin+'/training/attempts/1');
  await user.capture('participant-confirmation');
  await user.submit('form[action$="/personal/confirm"]',{participant_name:'Falscher Name',confirmed:true});
  await user.waitFor(`!!document.querySelector('[role=alert]')`);
  assert.ok(await user.evaluate(`!!document.querySelector('input[name=participant_name]')`));
  await user.submit('form[action$="/personal/confirm"]',{participant_name:'Sam Teilnehmer',confirmed:true});
  await user.waitFor(`document.body.innerText.includes('Teilnahme bestätigt von')`);
  assert.equal(await user.evaluate(`document.querySelectorAll('input[name=participant_name]').length`),0);
  await user.capture('participant-completed');
  await admin.visit(origin+'/portal');
  assert.equal(await admin.evaluate(`document.querySelectorAll('[data-personal-tasks]').length`),0);
  await admin.visit(origin+'/admin/training/attempts/1/personal');
  assert.equal(await admin.evaluate(`document.querySelectorAll('button[value=confirm]').length`),0);
  // English remains available independently of the uploaded content language.
  await user.visit(origin+'/profile');
  await user.submit('form[action="/profile/language"]',{ui_language:'en'});
  await user.visit(origin+'/training/attempts/1');
  assert.ok(await user.evaluate(`document.body.innerText.includes('Participation confirmed by')`));
  assert.equal(await user.evaluate(`fetch('/admin/training/attempts/1/personal').then(r=>r.status)`),403);
  console.log('Verified MD upload/errors/preview; staff dashboard, draft, required checkpoints, native cancel/accept; participant dashboard, full-name confirmation in the same module, completed record and staff removal; DE/EN, desktop/mobile labels, assets, version and layout. Twelve screenshots captured.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
