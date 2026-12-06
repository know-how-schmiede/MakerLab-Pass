// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8766';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-chat-management-'));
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
        await writeFile(`docu/screenshots/chat-management-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  await mkdir('docu/screenshots',{recursive:true});
  const admin=await newPage(),user=await newPage(),staff=await newPage();
  for(const [page,id]of[[admin,1],[user,2],[staff,3]]){
    await page.login(id);await page.visit(origin+'/profile');
    await page.submit('form[action="/profile/language"]',{ui_language:'de'});
  }
  await admin.visit(origin+'/admin');await admin.capture('konten');
  await admin.evaluate(`document.querySelector('a[href="/messages/new?recipient=2"]').click()`);
  await admin.waitFor(`location.pathname==='/messages/1'`);
  assert.equal(await admin.evaluate(`document.querySelector('.chat-room-heading h2').textContent`),'Alex Example');
  await user.visit(origin+'/messages/1');await staff.visit(origin+'/messages/1?team=1');
  assert.equal(await staff.evaluate(`!!document.querySelector('.chat-delete-link')`),false);
  await staff.command('Network.enable');
  await staff.command('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
  await user.evaluate(`document.querySelector('.chat-delete-link').click()`);
  await user.waitFor(`location.pathname==='/messages/1/delete'`);
  await user.capture('loeschen-nutzer');
  assert.equal(await user.evaluate(`document.querySelector('main').textContent.includes('alle MakerLab-Teammitglieder')`),true);
  await user.submit('main form',{confirm:true});
  await user.waitFor(`location.pathname==='/messages' && !document.querySelector('[data-chat-conversation]')`);
  await admin.waitFor(`document.querySelector('.chat-feed').children.length===0 && document.querySelector('.chat-compose').hidden`);
  assert.equal(await admin.evaluate(`document.querySelector('[data-chat-scope=team] [data-chat-unread]').dataset.count`),'0');
  await staff.command('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  await staff.waitFor(`document.querySelector('.chat-feed').children.length===0 && document.querySelector('.chat-compose').hidden`);
  await admin.visit(origin+'/admin');
  await admin.evaluate(`document.querySelector('a[href="/messages/new?recipient=2"]').click()`);
  await admin.waitFor(`location.pathname==='/messages/new'`);
  assert.equal(await admin.evaluate(`document.querySelector('[name=history_revision]').value`),'1');
  await admin.submit('.chat-compose',{body:'New conversation after permanent deletion'});
  await admin.waitFor(`location.pathname==='/messages/2'`);
  await admin.capture('neuer-chat');
  assert.equal(await admin.evaluate(`document.querySelectorAll('.chat-message').length`),1);
  await user.visit(origin+'/messages/2');
  await user.waitFor(`location.pathname==='/messages/2'`);
  await admin.evaluate(`document.querySelector('.chat-delete-link').click()`);
  await admin.waitFor(`location.pathname==='/messages/2/delete'`);
  await admin.capture('loeschen-team');
  await user.submit('.chat-compose',{body:'Message arriving after the confirmation was opened'});
  await admin.submit('main form',{confirm:true});
  await admin.waitFor(`document.querySelector('.notice.error')?.textContent.includes('Neue Nachrichten')`);
  await admin.capture('konflikt');
  await admin.visit(origin+'/messages/2?team=1');
  assert.equal(await admin.evaluate(`document.querySelectorAll('.chat-message').length`),2);
  await admin.evaluate(`document.querySelector('.chat-delete-link').click()`);
  await admin.waitFor(`location.pathname==='/messages/2/delete'`);
  await admin.submit('main form',{confirm:true});
  await admin.waitFor(`location.pathname==='/messages' && document.querySelector('.notice')?.textContent.includes('dauerhaft')`);
  await user.waitFor(`document.querySelector('.chat-feed').children.length===0 && document.querySelector('.chat-compose').hidden`);
  console.log('PASS: account-row shortcut, owner and team confirmation, no staff deletion permission, both sides cleared including reconnected offline tab, fresh conversation ID, concurrent-message protection, desktop/mobile.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
