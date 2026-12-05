// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8772';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-instruction-navigation-'));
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
        await writeFile(`docu/screenshots/instruction-navigation-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  await mkdir('docu/screenshots',{recursive:true});
  const user=await newPage(),admin=await newPage();
  await user.login(2);await admin.login(1);
  await user.visit(origin+'/training');
  await user.submit('form[action$="/training/versions/1/start"]');
  await user.waitFor(`location.pathname==='/training/attempts/1'`);
  assert.equal(await user.evaluate(`document.querySelector('main').textContent.includes('Einweisung weiterlesen')`),true);
  assert.equal(await user.evaluate(`document.querySelector('main').textContent.includes('PDF weiterlesen')`),false);
  await user.capture('fortschritt');
  await user.evaluate(`document.querySelector('main a[href*="/pages/"]').click()`);
  await user.waitFor(`document.querySelector('[data-reading-navigation=top] .reading-position')?.textContent.includes('Seite 1 von 2')`);
  const firstPath=await user.evaluate('location.pathname');
  assert.equal(await user.evaluate(`document.querySelectorAll('[data-reading-navigation]').length`),2);
  assert.equal(await user.evaluate(`document.querySelector('[data-reading-navigation=bottom] button').disabled`),true);
  await user.capture('seite-1');
  await user.submit('[data-reading-navigation=bottom] form');
  await user.waitFor(`document.querySelector('[data-reading-navigation=bottom] .reading-position')?.textContent.includes('Seite 2 von 2')`);
  const secondPath=await user.evaluate('location.pathname');
  assert.equal(await user.evaluate(`document.querySelector('[data-reading-navigation=bottom] [data-reading-previous]').getAttribute('href')`),firstPath);
  await user.capture('seite-2');
  await user.evaluate(`document.querySelector('[data-reading-navigation=bottom] [data-reading-previous]').click()`);
  await user.waitFor(`location.pathname===${JSON.stringify(firstPath)} && document.querySelectorAll('[data-reading-next][href]').length===2`);
  await user.capture('zurueck');
  await user.evaluate(`document.querySelector('[data-reading-navigation=bottom] [data-reading-next]').click()`);
  await user.waitFor(`location.pathname===${JSON.stringify(secondPath)} && !!document.querySelector('[data-reading-navigation=bottom] form')`);
  await user.submit('[data-reading-navigation=bottom] form');
  await user.waitFor(`location.pathname==='/training/attempts/1' && !!document.querySelector('[data-reading-name]')`);
  await user.capture('bestaetigung');
  // Review before confirming must use GET links and keep the explicit final step.
  await user.evaluate(`document.querySelector('main a[href*="/pages/"]').click()`);
  await user.waitFor(`location.pathname===${JSON.stringify(firstPath)}`);
  await user.evaluate(`document.querySelector('[data-reading-navigation=bottom] [data-reading-next]').click()`);
  await user.waitFor(`location.pathname===${JSON.stringify(secondPath)} && !document.querySelector('[data-reading-navigation] form')`);
  await user.evaluate(`document.querySelector('[data-reading-navigation=bottom] [data-reading-finish]').click()`);
  await user.waitFor(`location.pathname==='/training/attempts/1' && !!document.querySelector('[data-reading-name]')`);
  await user.submit('main form',{reading_name:'Alex Example',confirm:true});
  await user.waitFor(`location.pathname==='/training/attempts/1' && !document.querySelector('[data-reading-name]')`);
  assert.equal(await user.evaluate(`document.querySelector('main').textContent.includes('Einweisung ansehen')`),true);
  await user.evaluate(`document.querySelector('main a[href*="/pages/"]').click()`);
  await user.waitFor(`location.pathname===${JSON.stringify(firstPath)}`);
  await user.evaluate(`document.querySelector('[data-reading-navigation=bottom] [data-reading-next]').click()`);
  await user.waitFor(`location.pathname===${JSON.stringify(secondPath)} && !document.querySelector('[data-reading-navigation] form')`);
  assert.equal(await user.evaluate(`document.querySelector('[data-reading-navigation=bottom] [data-reading-finish]').textContent.includes('Fortschritt')`),true);
  await user.capture('rueckblick');
  await admin.visit(origin+'/admin/training/versions/1');
  assert.equal(await admin.evaluate(`document.querySelector('main').textContent.includes('Einweisungsunterlage')`),true);
  assert.equal(await admin.evaluate(`document.querySelector('main').textContent.includes('Einweisung herunterladen')`),true);
  console.log('Top/bottom backward navigation, unlocked forward links, explicit acknowledgement, completed review and instruction labels verified.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
