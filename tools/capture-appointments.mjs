// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8793';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-appointments-'));
const chrome=spawn('C:/Program Files/Google/Chrome/Application/chrome.exe',[
  '--headless=new','--disable-gpu','--no-sandbox','--no-first-run','--disable-extensions',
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
      if(process.env.APPOINTMENT_CAPTURE_NAMES && !process.env.APPOINTMENT_CAPTURE_NAMES.split(',').includes(name))return;
      for(const [width,mobile]of[[1440,false],[390,true]]){
        await command('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:1,mobile});await delay(200);
        const state=await evaluate(`({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length,labels:[...document.querySelectorAll('input:not([type=hidden]),select,textarea')].every(e=>e.labels.length>0),title:document.title})`);
        assert.ok(state.scroll<=state.width,`${name} overflow ${width}`);assert.equal(state.broken,0);assert.ok(state.labels);assert.ok(state.title.includes(version));
        assert.equal(await evaluate(`!!document.querySelector('header .wordmark .brand-tagline')`),true);
        assert.equal(await evaluate(`!!document.querySelector('nav .session-controls')`),false);
        assert.equal(await evaluate(`!!document.querySelector('header .header-login') !== !!document.querySelector('header .session-controls')`),true);
        const height=await evaluate('Math.ceil(document.body.getBoundingClientRect().bottom + scrollY)');const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height,scale:1}});
        await writeFile(`docu/screenshots/appointments-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  await mkdir('docu/screenshots',{recursive:true});


  const staff=await newPage();await staff.login(5);
  await staff.visit(origin+'/instruction-appointments/new');
  await staff.evaluate(`document.querySelector('[name=max_participants]').value='8'`);
  await staff.capture('erstellen');
  await staff.capture('kapazitaet-erstellen');
  await staff.submit('form.appointment-editor',{date:'2091-05-10',time:'13:15',duration_minutes:'90',location:'Testwerkstatt 3',max_participants:'8'});
  await staff.waitFor(`location.pathname==='/instruction-appointments/3'`);
  assert.ok(await staff.evaluate(`document.querySelector('main').textContent.includes('Lena Muster')`));
  await staff.visit(origin+'/instruction-appointments/1/edit');
  await staff.submit('form.appointment-editor',{date:'2090-05-10',time:'11:00',duration_minutes:'75',location:'MakerLab · Werkraum 2',max_participants:'1'});
  await staff.waitFor(`location.pathname==='/instruction-appointments/1'`);

  const user=await newPage();await user.login(2);
  await user.evaluate(`fetch('/help/first-steps/dismiss',{method:'POST',body:new URLSearchParams({csrf:document.querySelector('input[name=csrf]').value})})`);
  await user.visit(origin+'/portal');
  assert.equal(await user.evaluate(`document.querySelector('#instruction-invitations').open`),false);
  await user.evaluate(`document.querySelector('#instruction-invitations').open=true`);
  assert.equal(await user.evaluate(`document.querySelectorAll('#instruction-invitations .appointment-roster').length`),0);
  await user.evaluate(`document.querySelector('[data-appointment="1"] button[value=book]').click()`);
  await user.waitFor(`location.pathname==='/instruction-appointments/1' && document.querySelector('main').textContent.includes('Du bist angemeldet')`);
  await user.visit(origin+'/portal#instruction-invitations');
  await user.waitFor(`document.querySelector('#instruction-invitations').open`);
  await user.capture('buchung');

  await staff.visit(origin+'/instruction-appointments');
  assert.ok(await staff.evaluate(`document.querySelector('[data-appointment="1"]').textContent.includes('Mia Beispiel')`));
  assert.ok(await staff.evaluate(`document.querySelector('[data-appointment="2"]').textContent.includes('2 gebuchte Plätze')`));
  await staff.capture('verwaltung');
  await staff.visit(origin+'/instruction-appointments/2');
  assert.equal(await staff.evaluate(`document.querySelectorAll('[name=present]:checked').length`),0);
  await staff.evaluate(`(()=>{const form=document.querySelector('[data-group-instruction]');form.querySelector('[name=present]').checked=true;form.querySelector('[name=checked]').checked=true;form.querySelector('button[value=save]').click();})()`);
  await staff.waitFor(`document.querySelector('main').textContent.includes('Gruppenentwurf gespeichert')`);
  assert.equal(await staff.evaluate(`document.querySelectorAll('[name=present]:checked').length`),1);
  assert.equal(await staff.evaluate(`document.querySelectorAll('[name=checked]:checked').length`),1);
  await staff.capture('anwesenheit');
  await staff.evaluate(`(()=>{const form=document.querySelector('[data-group-instruction]');for(const input of form.querySelectorAll('[name=checked]'))input.checked=true;form.querySelector('[name=confirmed]').checked=true;form.querySelector('button[value=confirm]').click();})()`);
  await staff.waitFor(`document.querySelector('main').textContent.includes('Gruppeneinweisung dokumentiert')`);
  assert.ok(await staff.evaluate(`document.querySelector('main').textContent.includes('Nicht erschienen')`));
  await staff.capture('gruppe-bestaetigt');
  // Repeat the displayed completed group in English.
  await staff.evaluate(`fetch('/profile/language',{method:'POST',body:new URLSearchParams({csrf:document.querySelector('input[name=csrf]').value,ui_language:'en'})})`);
  await staff.visit(origin+'/instruction-appointments/2');
  await staff.waitFor(`document.documentElement.lang==='en'`);
  assert.ok(await staff.evaluate(`document.querySelector('main').textContent.includes('Waiting for participant confirmation')`));
  await staff.capture('group-en');

  const present=await newPage();await present.login(3);
  await present.evaluate(`fetch('/help/first-steps/dismiss',{method:'POST',body:new URLSearchParams({csrf:document.querySelector('input[name=csrf]').value})})`);
  await present.visit(origin+'/instruction-appointments/2');
  await present.capture('teilnehmer');
  const protocol=await present.evaluate(`document.querySelector('main a[href*="/training/attempts/"]').href`);
  await present.visit(protocol);
  await present.waitFor(`!!document.querySelector('[name=participant_name]')`);
  await present.submit('form:has([name=participant_name])',{participant_name:'Noah Test',confirmed:true});
  await present.waitFor(`!document.querySelector('[name=participant_name]')`);
  await present.visit(origin+'/portal#instruction-invitations');
  await present.waitFor(`document.querySelector('#instruction-invitations').open`);
  assert.equal(await present.evaluate(`document.querySelectorAll('#instruction-invitations [data-appointment]').length`),0);
  assert.equal(await present.evaluate(`!!document.querySelector('[data-personal-pending]')`),false);
  await present.capture('hinweise-erledigt');
  await staff.visit(origin+'/instruction-appointments');
  assert.equal(await staff.evaluate(`!!document.querySelector('[data-appointment="2"]')`),true);

  const absent=await newPage();await absent.login(4);
  await absent.visit(origin+'/instruction-appointments/2');
  assert.ok(await absent.evaluate(`document.querySelector('main').textContent.includes('Nicht erschienen')`));
  assert.equal(await absent.evaluate(`!!document.querySelector('main a[href*="/training/attempts/"]')`),false);
  assert.equal(await absent.evaluate(`!!document.querySelector('[name=present]')`),false);
  await absent.capture('nicht-erschienen');
  await absent.visit(origin+'/portal');
  assert.equal(await absent.evaluate(`!!document.querySelector('[data-personal-pending]')`),false);
  assert.equal(await absent.evaluate(`!!document.querySelector('#instruction-invitations [data-appointment="2"]')`),true);
  await absent.visit(origin+'/instruction-appointments/1?scope=own');
  assert.ok(await absent.evaluate(`document.querySelector('main').textContent.includes('Ausgebucht')`));
  assert.equal(await absent.evaluate(`!!document.querySelector('button[value=book]')`),false);
  assert.equal(await absent.evaluate(`document.querySelector('[data-appointment-capacity]').dataset.appointmentCapacity`),'1');
  await absent.capture('kapazitaet-voll');
  await absent.evaluate(`fetch('/profile/language',{method:'POST',body:new URLSearchParams({csrf:document.querySelector('input[name=csrf]').value,ui_language:'en'})})`);
  await absent.visit(origin+'/instruction-appointments/1?scope=own');
  assert.ok(await absent.evaluate(`document.querySelector('main').textContent.includes('Fully booked')`));
  await absent.capture('capacity-full-en');
  await user.visit(origin+'/instruction-appointments/1?scope=own');
  await user.evaluate(`document.querySelector('button[value=unbook]').click()`);
  await user.waitFor(`document.querySelector('main').textContent.includes('Buchung storniert')`);
  await absent.visit(origin+'/instruction-appointments/1?scope=own');
  assert.equal(await absent.evaluate(`!!document.querySelector('button[value=book]')`),true);
  await absent.evaluate(`document.querySelector('button[value=book]').click()`);
  await absent.waitFor(`document.querySelector('main').textContent.includes('You are booked')`);
  await present.visit(origin+'/appointments');
  assert.equal(await present.evaluate(`document.querySelector('h1').textContent`),'Termine');
  assert.equal(await present.evaluate(`document.querySelectorAll('[data-appointment-table] tbody tr[data-appointment]').length`),3);
  assert.equal(await present.evaluate(`document.querySelector('nav.account-nav [aria-current=page]').getAttribute('href')`),'/appointments');
  assert.equal(await present.evaluate(`document.querySelector('[data-appointment-table]').textContent.includes('Kim Probe')`),false);
  assert.equal(await present.evaluate(`document.querySelector('[data-appointment-table]').textContent.includes('Mia Beispiel')`),false);
  await present.capture('tabelle-de');
  await present.capture('kapazitaet-tabelle');
  await present.evaluate(`fetch('/profile/language',{method:'POST',body:new URLSearchParams({csrf:document.querySelector('input[name=csrf]').value,ui_language:'en'})})`);
  await present.visit(origin+'/appointments');
  assert.equal(await present.evaluate(`document.querySelector('h1').textContent`),'Appointments');
  await present.capture('table-en');
  const personalDetail=await present.evaluate(`document.querySelector('[data-appointment-table] [data-appointment="2"] a').href`);
  await present.visit(personalDetail);
  assert.equal(await present.evaluate(`document.querySelectorAll('nav.account-nav [aria-current=page]').length`),1);
  assert.equal(await present.evaluate(`document.querySelector('nav.account-nav [aria-current=page]').getAttribute('href')`),'/appointments');
  assert.equal(await present.evaluate(`document.querySelector('main > p a').getAttribute('href')`),'/appointments');
  console.log('PASS: booking/group workflow and personal appointment table include all three dates after completion, protect participant names, preserve personal detail navigation, DE/EN 1440/390 px.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
