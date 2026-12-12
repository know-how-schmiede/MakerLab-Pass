// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8771';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-training-sections-'));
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
        const metrics=await command('Page.getLayoutMetrics');const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:Math.ceil(metrics.cssContentSize.height),scale:1}});
        await writeFile(`docu/screenshots/training-sections-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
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
  await admin.visit(origin+'/admin/training/versions/1');
  if(await admin.evaluate(`!!document.querySelector('[data-version-archive]')`)){
    await admin.submit('[data-version-archive]',{archive_reason:'Synthetic content update. Please review version 2.'});
    await admin.waitFor(`!document.querySelector('[data-version-archive]')`);
  }
  const state=()=>user.evaluate(`Array.from(document.querySelectorAll('details.training-section')).map(d=>({id:d.id,open:d.open,label:d.querySelector('summary').innerText.trim()}))`);
  const click=async(page,selector)=>{
    const point=await page.evaluate(`(()=>{const e=document.querySelector(${JSON.stringify(selector)});e.scrollIntoView({block:'center'});const b=e.getBoundingClientRect();return {x:b.x+b.width/2,y:b.y+b.height/2};})()`);
    await page.command('Input.dispatchMouseEvent',{type:'mousePressed',button:'left',clickCount:1,...point});
    await page.command('Input.dispatchMouseEvent',{type:'mouseReleased',button:'left',clickCount:1,...point});
    await delay(120);
  };
  const assertDefault=async()=>{
    assert.deepEqual((await state()).map(d=>d.id),['training-records','available-modules','training-attempts','archived-instructions']);
    assert.deepEqual((await state()).map(d=>d.open),[true,false,false,false]);
    assert.deepEqual((await state()).map(d=>d.label),['Deine Nachweise','Verf\u00fcgbare Module','Deine Durchl\u00e4ufe','Archivierte Einweisungen']);
  };
  await user.visit(origin+'/training'); await assertDefault();
  await user.capture('standard');
  await user.command('Page.bringToFront');
  await user.evaluate(`document.querySelector('#training-attempts>summary').focus()`);
  await user.command('Input.dispatchKeyEvent',{type:'keyDown',key:'Enter',code:'Enter',windowsVirtualKeyCode:13,text:'\r',unmodifiedText:'\r'});
  await user.command('Input.dispatchKeyEvent',{type:'keyUp',key:'Enter',code:'Enter',windowsVirtualKeyCode:13});
  assert.equal(await user.evaluate(`document.querySelector('#training-attempts').open`),true);
  await click(user,'#training-attempts>summary');
  await click(user,'#training-records>summary'); await click(user,'#available-modules>summary');
  assert.deepEqual((await state()).map(d=>d.open),[false,false,false,false]);
  await user.capture('geschlossen');
  await user.visit(origin+'/training#archived-instructions');
  assert.equal(await user.evaluate(`document.querySelector('#archived-instructions').open`),true);
  await click(user,'#archived-instructions>summary');
  if(!await user.evaluate(`document.querySelector('#training-records').open`))await click(user,'#training-records>summary');
  await click(user,'#training-records a[href="#archived-version-1"]');
  assert.equal(await user.evaluate(`document.querySelector('#archived-instructions').open`),true);
  await click(user,'#archived-instructions>summary');
  if(!await user.evaluate(`document.querySelector('#training-records').open`))await click(user,'#training-records>summary');
  await click(user,'#training-records a[href="#archived-version-1"]');
  assert.equal(await user.evaluate(`document.querySelector('#archived-instructions').open`),true);
  if(await user.evaluate(`document.querySelector('#available-modules').open`))await click(user,'#available-modules>summary');
  await click(user,'[data-archived-version="1"] a[href="/training#training-1"]');
  assert.equal(await user.evaluate(`document.querySelector('#available-modules').open`),true);
  await user.visit(origin+'/portal');
  await user.visit(origin+'/training#archived-instructions');
  assert.equal(await user.evaluate(`document.querySelector('#archived-instructions').open`),true);
  await user.visit(origin+'/training?defaults=1'); await assertDefault();
  await user.command('Emulation.setScriptExecutionDisabled',{value:true});
  await user.visit(origin+'/training?native=1'); await assertDefault();
  await click(user,'#archived-instructions>summary');
  assert.equal(await user.evaluate(`document.querySelector('#archived-instructions').open`),true);
  await user.command('Emulation.setScriptExecutionDisabled',{value:false});
  await admin.visit(origin+'/training');
  assert.equal(await admin.evaluate(`document.querySelectorAll('details.training-section').length`),4);
  await click(admin,'#archived-instructions>summary');
  assert.ok(await admin.evaluate(`document.querySelector('#archived-instructions').innerText.includes('Keine archivierten Einweisungen')`));
  console.log('Four sections in requested order, default states, independent mouse/keyboard toggles, reload defaults, archive/repeated fragment/module links, native no-JS controls and empty archive verified at desktop/mobile sizes. Four screenshots captured.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
