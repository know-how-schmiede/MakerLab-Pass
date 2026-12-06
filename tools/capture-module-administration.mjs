// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8771';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-modules-'));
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
        await writeFile(`docu/screenshots/modules-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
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
  const active=page=>page.evaluate(`Array.from(document.querySelectorAll('.account-nav [aria-current=page]')).map(a=>a.getAttribute('href'))`);
  await admin.visit(origin+'/training');
  await admin.evaluate(`document.querySelector('a[href="/admin/training"]').click()`);
  await admin.waitFor(`location.pathname==='/admin/training' && document.querySelector('.module-table')`);
  assert.deepEqual(await active(admin),['/admin/training']);
  assert.equal(await admin.evaluate(`document.querySelectorAll('.module-table tbody tr').length`),3);
  assert.equal(await admin.evaluate(`document.querySelectorAll('.module-table thead th').length`),7);
  assert.equal(await admin.evaluate(`!!document.querySelector('[name=code]')`),false);
  assert.ok(await admin.evaluate(`document.querySelector('.module-table').textContent.includes('2026-12-06 10:30')`));
  await admin.capture('tabelle');
  await admin.command('Emulation.setDeviceMetricsOverride',{width:390,height:1000,deviceScaleFactor:1,mobile:true});
  assert.equal(await admin.evaluate(`document.querySelector('.table-scroll').scrollWidth>document.querySelector('.table-scroll').clientWidth`),true);
  await admin.evaluate(`document.querySelector('.table-scroll').scrollLeft=2000`);
  assert.ok(await admin.evaluate(`document.querySelector('.table-scroll').scrollLeft>0`));
  await admin.evaluate(`document.querySelector('a[href="/admin/training/new"]').click()`);
  await admin.waitFor(`location.pathname==='/admin/training/new' && document.querySelector('[name=code]')`);
  assert.deepEqual(await active(admin),['/admin/training']);
  await admin.capture('neu');
  await admin.submit('main form',{code:'browser-module',language_code:'en',title:'Browser test module'});
  await admin.waitFor(`location.pathname.startsWith('/admin/training/versions/')`);
  assert.deepEqual(await active(admin),['/admin/training']);
  const editorUrl=await admin.evaluate('location.href');
  assert.equal(await admin.evaluate(`!!document.querySelector('form[action$="/version"]')`),true);
  await admin.capture('editor');
  await admin.visit(origin+'/admin/training/new');
  await admin.submit('main form',{code:'browser-module',language_code:'en',title:'Retained test title'});
  await admin.waitFor(`!!document.querySelector('.notice.error')`);
  assert.equal(await admin.evaluate(`document.querySelector('[name=title]').value`),'Retained test title');
  assert.ok(await admin.evaluate(`document.querySelector('.notice.error').textContent.includes('Modulcode')`));
  await admin.capture('fehler');
  await admin.visit(editorUrl);
  await admin.submit('form[action$="/version"]',{language_code:'fr'});
  await admin.waitFor(`location.href!==${JSON.stringify(editorUrl)} && location.pathname.startsWith('/admin/training/versions/')`);
  assert.ok(await admin.evaluate(`document.querySelector('.account-heading').textContent.includes('fr')`));
  await admin.visit(origin+'/admin/training');
  assert.equal(await admin.evaluate(`document.querySelectorAll('.module-table tbody tr').length`),5);
  await admin.visit(origin+'/profile');
  await admin.submit('form[action="/profile/language"]',{ui_language:'en'});
  await admin.visit(origin+'/admin/training');
  assert.ok(await admin.evaluate(`document.querySelector('.module-table').textContent.includes('Last changed')`));
  assert.deepEqual(await active(admin),['/admin/training']);
  await user.visit(origin+'/training');
  assert.equal(await user.evaluate(`!!document.querySelector('a[href="/admin/training"]')`),false);
  assert.equal(await user.evaluate(`fetch('/admin/training/new').then(r=>r.status)`),403);
  console.log('Module table, seven columns, correct active menu, separate form, creation/editor, duplicate validation, copied language, EN/DE, participant denial and mobile table scrolling verified. Eight screenshots captured.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
