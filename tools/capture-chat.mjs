// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const origin='http://127.0.0.1:8766';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-chat-'));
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
  assert.ok(port);
  const browser=await connect((await(await fetch(`http://127.0.0.1:${port}/json/version`)).json()).webSocketDebuggerUrl);
  const newPage=async()=>{
    const {browserContextId}=await browser('Target.createBrowserContext');
    const {targetId}=await browser('Target.createTarget',{url:'about:blank',browserContextId});
    const targets=await(await fetch(`http://127.0.0.1:${port}/json/list`)).json();
    const command=await connect(targets.find(t=>t.id===targetId).webSocketDebuggerUrl);
    await command('Page.enable');
    const evaluate=async expression=>{const result=await command('Runtime.evaluate',{expression,returnByValue:true,awaitPromise:true});assert.ok(!result.exceptionDetails,JSON.stringify(result.exceptionDetails));return result.result.value;};
    const waitFor=async expression=>{for(let n=0;n<100;n++){if(await evaluate(expression))return;await delay(100);}throw Error('Condition failed: '+expression+'; '+await evaluate('document.body.innerText.slice(0,2000)'));};
    const visit=async url=>{await command('Page.navigate',{url});await waitFor(`document.readyState==='complete' && location.href===${JSON.stringify(url)}`);};
    const submit=async(selector,values={})=>{await evaluate(`(()=>{const form=document.querySelector(${JSON.stringify(selector)});if(!form)throw Error('Form missing');for(const[key,value]of Object.entries(${JSON.stringify(values)})){const field=form.elements.namedItem(key);if(field.type==='checkbox')field.checked=value;else field.value=value;}if(!form.checkValidity())throw Error('Invalid form');form.requestSubmit();})()`);await delay(400);};
    const capture=async name=>{
      for(const [width,mobile]of[[1440,false],[390,true]]){
        await command('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:1,mobile});await delay(200);
        const state=await evaluate(`({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.complete||!i.naturalWidth).length,labels:[...document.querySelectorAll('input:not([type=hidden]),select,textarea')].every(e=>e.labels.length>0),title:document.title})`);
        assert.ok(state.scroll<=state.width,`${name} overflow ${width}`);assert.equal(state.broken,0);assert.ok(state.labels);assert.ok(state.title.includes(version));
        const metrics=await command('Page.getLayoutMetrics');const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:Math.ceil(metrics.cssContentSize.height),scale:1}});
        await writeFile(`docu/screenshots/chat-team-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  await mkdir('docu/screenshots',{recursive:true});
  const participant=await newPage(),contact=await newPage(),staff=await newPage();
  await contact.login(1);await contact.visit(origin+'/admin/settings/chat');await contact.capture('einstellungen');
  assert.equal(await contact.evaluate(`document.querySelector('[name=unread_delay_minutes]').value`),'60');
  assert.equal(await contact.evaluate(`document.querySelector('[name=mail_enabled]').checked`),false);
  await contact.visit(origin+'/messages');await contact.capture('postfach');
  await contact.visit(origin+'/messages/new');await contact.capture('neue-nachricht');
  await participant.login(2);
  await participant.command('Emulation.setFocusEmulationEnabled',{enabled:true});
  await participant.visit(origin+'/messages/1?focus=2');
  await participant.waitFor(`document.querySelector('#message-2') && !document.querySelector('#message-2').hasAttribute('data-read-ticket')`);
  await participant.capture('nutzer');
  await staff.login(3);await staff.visit(origin+'/messages/1?team=1');await staff.capture('team');
  assert.equal(await staff.evaluate(`document.querySelectorAll('.chat-system').length`),2);
  assert.equal(await participant.evaluate(`document.querySelector('.chat-user').getBoundingClientRect().right>document.querySelector('.chat-system').getBoundingClientRect().right`),true);
  assert.equal(await staff.evaluate(`document.querySelector('.chat-user').getBoundingClientRect().right>document.querySelector('.chat-system').getBoundingClientRect().right`),true);
  assert.notEqual(await staff.evaluate(`getComputedStyle(document.querySelector('.chat-user .chat-body')).color`),await staff.evaluate(`getComputedStyle(document.querySelector('.chat-system .chat-body')).color`));
  assert.notEqual(await staff.evaluate(`getComputedStyle(document.querySelector('.chat-room-heading')).color`),'rgb(255, 255, 255)');
  await participant.command('Emulation.setFocusEmulationEnabled',{enabled:false});
  const {targetId:blank}=await browser('Target.createTarget',{url:'about:blank',browserContextId:participant.browserContextId});
  await browser('Target.activateTarget',{targetId:blank});
  await contact.visit(origin+'/messages/1');
  await participant.waitFor(`!document.hasFocus()`);
  const unique='Browser foreground check '+Date.now();
  await contact.submit('.chat-compose',{body:unique});
  await participant.waitFor(`document.querySelector('.chat-feed').innerText.includes(${JSON.stringify(unique)})`);
  assert.equal(await participant.evaluate(`document.querySelector('.chat-feed').lastElementChild.hasAttribute('data-read-ticket')`),true);
  assert.equal(await participant.evaluate(`fetch('/messages/unread').then(r=>r.json()).then(d=>d.unread)`),1);
  await participant.command('Page.bringToFront');
  await participant.command('Emulation.setFocusEmulationEnabled',{enabled:true});
  await participant.waitFor(`!document.querySelector('.chat-feed').lastElementChild.hasAttribute('data-read-ticket')`);
  await contact.waitFor(`document.querySelector('.chat-feed').lastElementChild.querySelector('[data-delivery]').textContent==='Read'`);
  await participant.command('Network.enable');
  await participant.command('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
  await participant.submit('.chat-compose',{body:'Keep this draft after a connection failure'});
  await participant.waitFor(`document.querySelector('.chat-compose button').disabled===false`);
  assert.equal(await participant.evaluate(`document.querySelector('[name=body]').value`),'Keep this draft after a connection failure');
  await participant.command('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  await participant.submit('.chat-compose');
  await participant.waitFor(`document.querySelector('[name=body]').value===''`);
  console.log('PASS: independent accounts, focused visible receipt, background arrival stays unread, sender receives Read across sessions, offline draft retained and retried. No real mail sent.');
  await browser('Browser.close');
}finally{for(const socket of sockets)socket.close();chrome.kill();}
