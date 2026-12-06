// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8771';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-navigation-'));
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
        const height=await evaluate(`Math.ceil(document.querySelector('.account-nav').getBoundingClientRect().bottom+scrollY+12)`);
        const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height,scale:1}});
        await writeFile(`docu/screenshots/navigation-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId,targetId};
  };


  await mkdir('docu/screenshots',{recursive:true});
  const admin=await newPage(), user=await newPage(), staff=await newPage();
  await admin.login(1); await user.login(2); await staff.login(3);
  const active=page=>page.evaluate(`Array.from(document.querySelectorAll('.account-nav [aria-current=page]')).map(a=>a.getAttribute('href'))`);
  await admin.visit(origin+'/portal');
  assert.equal(await admin.evaluate(`document.querySelectorAll('[data-menu-personal] .menu-item').length`),6);
  assert.equal(await admin.evaluate(`document.querySelectorAll('[data-menu-admin] .menu-item').length`),7);
  assert.equal(await admin.evaluate(`document.querySelector('[data-chat-scope=own] [data-chat-unread]').dataset.count`),'1');
  assert.equal(await admin.evaluate(`document.querySelector('[data-chat-scope=team] [data-chat-unread]').dataset.count`),'1');
  await admin.capture('admin');
  for(const width of[1440,1024,390]){
    await admin.command('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:1,mobile:width<640});await delay(100);
    const layout=await admin.evaluate(`(()=>{const own=Array.from(document.querySelectorAll('[data-menu-personal] a')).map(a=>a.getBoundingClientRect()),team=Array.from(document.querySelectorAll('[data-menu-admin] a')).map(a=>a.getBoundingClientRect());return {ownTop:own.map(b=>Math.round(b.top)),teamTop:team.map(b=>Math.round(b.top)),ownBottom:Math.max(...own.map(b=>b.bottom)),teamStart:Math.min(...team.map(b=>b.top)),overflow:document.documentElement.scrollWidth>innerWidth}})()`);
    assert.ok(!layout.overflow);assert.ok(layout.teamStart>layout.ownBottom);
    if(width===1440){assert.equal(new Set(layout.ownTop).size,1);assert.equal(new Set(layout.teamTop).size,1);}
  }
  await admin.command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
  await admin.command('Page.bringToFront');
  await admin.evaluate(`document.querySelector('[data-menu-personal] a:last-child').focus()`);
  await admin.command('Input.dispatchKeyEvent',{type:'keyDown',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
  await admin.command('Input.dispatchKeyEvent',{type:'keyUp',key:'Tab',code:'Tab',windowsVirtualKeyCode:9});
  assert.equal(await admin.evaluate(`document.activeElement===document.querySelector('[data-menu-admin] a')`),true);
  await admin.visit(origin+'/admin/training');assert.deepEqual(await active(admin),['/admin/training']);
  await admin.capture('module');
  for(const [path,target]of[['/expiry','/expiry'],['/expiry?scope=team','/expiry?scope=team'],['/attendance','/attendance'],['/attendance?scope=team','/attendance?scope=team']]){
    await admin.visit(origin+path);assert.deepEqual(await active(admin),[target]);
  }
  await admin.command('Page.navigate',{url:origin+'/messages?scope=own'});
  await admin.waitFor(`location.pathname==='/messages/2' && !!document.querySelector('[data-chat-conversation]')`);
  await admin.evaluate(`document.querySelector('.chat-feed').scrollIntoView({block:'center'})`);
  assert.deepEqual(await active(admin),['/messages?scope=own']);
  assert.equal(await admin.evaluate(`document.querySelector('.chat-back').getAttribute('href')`),'/messages?scope=own');
  await admin.waitFor(`document.querySelector('[data-chat-scope=own] [data-chat-unread]').dataset.count==='0'`);
  assert.equal(await admin.evaluate(`document.querySelector('[data-chat-scope=team] [data-chat-unread]').dataset.count`),'1');
  await admin.evaluate(`document.querySelector('.chat-page-heading a').click()`);
  await admin.waitFor(`location.pathname==='/messages' && location.search===''`);
  assert.deepEqual(await active(admin),['/messages?scope=team']);
  await admin.visit(origin+'/messages/1?team=1');
  await admin.evaluate(`document.querySelector('.chat-feed').scrollIntoView({block:'center'})`);
  assert.deepEqual(await active(admin),['/messages?scope=team']);
  await admin.waitFor(`document.querySelector('[data-chat-scope=team] [data-chat-unread]').dataset.count==='0'`);
  await user.visit(origin+'/portal');
  assert.equal(await user.evaluate(`!!document.querySelector('[data-menu-admin]')`),false);
  assert.equal(await user.evaluate(`document.querySelectorAll('[data-menu-personal] .menu-item').length`),6);
  await user.capture('teilnehmer');
  assert.equal(await user.evaluate(`fetch('/admin/training').then(r=>r.status)`),403);
  await staff.visit(origin+'/portal');
  assert.equal(await staff.evaluate(`document.querySelectorAll('[data-menu-admin] .menu-item').length`),5);
  assert.equal(await staff.evaluate(`!!document.querySelector('[data-menu-admin] a[href="/admin/training"]')`),false);
  await staff.capture('staff');
  await admin.visit(origin+'/profile');
  await admin.submit('form[action="/profile/language"]',{ui_language:'en'});
  await admin.visit(origin+'/portal');
  assert.equal(await admin.evaluate(`document.querySelector('#personal-menu-heading').textContent`),'Personal');
  assert.equal(await admin.evaluate(`document.querySelector('#admin-menu-heading').textContent`),'Administration');
  await admin.capture('english');
  console.log('Personal/admin row placement, desktop two-row layout, mobile wrapping, roles, active scopes, keyboard order, live separate unread counters, private chat return link, EN/DE and denied routes verified. Ten screenshots captured.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
