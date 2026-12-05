// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8772';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-instruction-gallery-'));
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
        assert.ok(state.scroll<=state.width,`${name} overflow ${width}`);
        assert.equal(await evaluate(`(()=>{const dialog=document.querySelector('[data-instruction-gallery-dialog][open]');if(!dialog)return true;const box=dialog.getBoundingClientRect();return box.left>=0 && box.top>=0 && box.right<=innerWidth+1 && box.bottom<=innerHeight+1;})()`),true,'Gallery exceeds viewport');assert.equal(state.broken,0);assert.ok(state.labels);assert.ok(state.title.includes(version));
        assert.equal(await evaluate(`!!document.querySelector('header .wordmark .brand-tagline')`),true);
        assert.equal(await evaluate(`!!document.querySelector('nav .session-controls')`),false);
        assert.equal(await evaluate(`!!document.querySelector('header .header-login') !== !!document.querySelector('header .session-controls')`),true);
        const metrics=await command('Page.getLayoutMetrics');const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:await evaluate(`!!document.querySelector('[data-instruction-gallery-dialog][open]')`)?1000:Math.ceil(metrics.cssContentSize.height),scale:1}});
        await writeFile(`docu/screenshots/instruction-gallery-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  const key=async(page,keyName,code,modifiers=0)=>{
    await page.command('Input.dispatchKeyEvent',{type:'keyDown',key:keyName,code:keyName,windowsVirtualKeyCode:code,modifiers});
    await page.command('Input.dispatchKeyEvent',{type:'keyUp',key:keyName,code:keyName,windowsVirtualKeyCode:code,modifiers});
    await delay(150);
  };
  const ready=async(page,number)=>page.waitFor(`document.querySelector('[data-instruction-gallery-dialog]').open && document.querySelector('[data-instruction-gallery-dialog]').dataset.loading==='false' && document.querySelector('[data-gallery-controls] .reading-position')?.textContent.includes('Seite ${number} von 2') && document.querySelector('.gallery-image')?.naturalWidth>0`);
  await mkdir('docu/screenshots',{recursive:true});
  const user=await newPage(),admin=await newPage();
  await user.login(2);await admin.login(1);
  await user.visit(origin+'/training');
  await user.submit('form[action$="/training/versions/1/start"]');
  await user.waitFor(`location.pathname==='/training/attempts/1'`);
  await user.command('Network.enable');
  await user.command('Network.emulateNetworkConditions',{offline:false,latency:650,downloadThroughput:-1,uploadThroughput:-1});
  await user.evaluate(`document.querySelector('[data-instruction-gallery]').click()`);
  await key(user,'Escape',27);
  await delay(900);
  assert.equal(await user.evaluate(`document.querySelector('[data-instruction-gallery-dialog]').open`),false);
  assert.equal(await user.evaluate(`document.querySelector('[data-gallery-stage]').children.length`),0);
  await user.command('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  await user.evaluate(`document.querySelector('[data-instruction-gallery]').click()`);
  await ready(user,1);
  assert.equal(await user.evaluate('location.pathname'),'/training/attempts/1');
  assert.equal(await user.evaluate(`document.querySelector('[data-gallery-stage] form')===null`),true);
  await user.capture('geoeffnet');
  // Native modal focus must stay inside the dialog even when tabbing repeatedly.
  for(let i=0;i<16;i++){
    await key(user,'Tab',9);
    assert.equal(await user.evaluate(`document.querySelector('[data-instruction-gallery-dialog]').contains(document.activeElement)`),true);
  }
  for(let i=0;i<10;i++){
    await key(user,'Tab',9,8);
    assert.equal(await user.evaluate(`document.querySelector('[data-instruction-gallery-dialog]').contains(document.activeElement)`),true);
  }
  await user.evaluate(`document.querySelector('[data-gallery-stage]').focus()`);
  await key(user,'ArrowRight',39);await ready(user,2);
  const secondURL=await user.evaluate(`document.querySelector('[data-gallery-controls] form').action`);
  await key(user,'ArrowLeft',37);await ready(user,1);
  assert.equal(await user.evaluate(`document.querySelector('[data-gallery-controls] [data-reading-next]').tagName`),'A');
  await key(user,'ArrowRight',39);await ready(user,2);
  await user.capture('seite-2');
  await user.evaluate(`document.querySelector('[data-gallery-zoom=in]').click();document.querySelector('[data-gallery-zoom=in]').click()`);
  assert.equal(await user.evaluate(`document.querySelector('[data-gallery-scale]').textContent`),'200%');
  assert.equal(await user.evaluate(`document.querySelector('[data-gallery-stage]').scrollWidth>document.querySelector('[data-gallery-stage]').clientWidth`),true);
  await user.capture('zoom');
  await user.evaluate(`document.querySelector('[data-gallery-zoom=fit]').click()`);
  assert.equal(await user.evaluate(`document.querySelector('[data-gallery-scale]').textContent`),'100%');
  await key(user,'Escape',27);
  await user.waitFor(`!document.querySelector('[data-instruction-gallery-dialog]').open && document.activeElement.matches('[data-instruction-gallery]')`);
  assert.equal(await user.evaluate(`document.querySelector('[data-training-attempt-content]').textContent.includes('1 von 2')`),true);
  await user.evaluate(`document.querySelector('[data-instruction-gallery]').click()`);await ready(user,2);
  await user.command('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
  await user.evaluate(`document.querySelector('[data-gallery-controls] [data-reading-previous]').click()`);
  await user.waitFor(`!document.querySelector('[data-gallery-retry]').hidden && document.querySelector('[data-gallery-stage]').children.length===0`);
  assert.equal(await user.evaluate(`document.querySelector('[data-gallery-status]').textContent.includes('konnte nicht geladen')`),true);
  await user.capture('fehler');
  await user.command('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  await user.evaluate(`document.querySelector('[data-gallery-retry]').click()`);await ready(user,1);
  await key(user,'ArrowRight',39);await ready(user,2);
  await user.command('Network.emulateNetworkConditions',{offline:true,latency:0,downloadThroughput:0,uploadThroughput:0});
  await user.evaluate(`document.querySelector('[data-gallery-controls] [data-reading-finish]').click()`);
  await user.waitFor(`!document.querySelector('[data-gallery-retry]').hidden`);
  await user.evaluate(`document.querySelector('[data-gallery-close]').click()`);
  await user.waitFor(`!document.querySelector('[data-instruction-gallery-dialog]').open && document.querySelector('[data-training-attempt-content]').textContent.includes('Fortschritt konnte nicht aktualisiert')`);
  assert.equal(await user.evaluate('location.pathname'),'/training/attempts/1');
  await user.command('Network.emulateNetworkConditions',{offline:false,latency:0,downloadThroughput:-1,uploadThroughput:-1});
  await user.evaluate(`document.querySelector('[data-instruction-gallery]').click()`);await ready(user,2);
  await user.evaluate(`document.querySelector('[data-gallery-controls] [data-reading-finish]').click()`);
  await user.waitFor(`!document.querySelector('[data-instruction-gallery-dialog]').open && !!document.querySelector('[data-reading-name]') && document.activeElement.matches('[data-reading-name]')`);
  assert.equal(await user.evaluate(`document.querySelector('[data-reading-name]').value`),'');
  assert.equal(await user.evaluate(`document.querySelector('input[name=confirm]').checked`),false);
  await user.capture('bestaetigung');
  await user.evaluate(`document.querySelector('[data-reading-name]').value='Alex Example';document.querySelector('input[name=confirm]').checked=true;document.querySelector('[data-instruction-gallery]').click()`);
  await ready(user,1);await key(user,'ArrowRight',39);await ready(user,2);
  await user.evaluate(`document.querySelector('[data-gallery-controls] [data-reading-finish]').click()`);
  await user.waitFor(`!document.querySelector('[data-instruction-gallery-dialog]').open && document.activeElement.matches('[data-reading-name]')`);
  assert.equal(await user.evaluate(`document.querySelector('[data-reading-name]').value`),'Alex Example');
  assert.equal(await user.evaluate(`document.querySelector('input[name=confirm]').checked`),true);
  await user.submit('main form',{reading_name:'Alex Example',confirm:true});
  await user.waitFor(`!document.querySelector('[data-reading-name]') && document.querySelector('[data-instruction-gallery]').textContent.includes('ansehen')`);
  await user.evaluate(`document.querySelector('[data-instruction-gallery]').click()`);await ready(user,1);
  await key(user,'ArrowRight',39);await ready(user,2);
  assert.equal(await user.evaluate(`document.querySelectorAll('[data-gallery-controls] form').length`),0);
  await user.capture('rueckblick');
  await user.evaluate(`document.querySelector('[data-gallery-close]').click()`);
  await user.waitFor(`!document.querySelector('[data-instruction-gallery-dialog]').open`);
  await user.visit(secondURL);
  await user.evaluate(`document.querySelector('[data-instruction-gallery]').click()`);await ready(user,2);
  await key(user,'Escape',27);await user.waitFor(`location.pathname==='/training/attempts/1'`);
  await user.evaluate(`document.querySelector('[data-instruction-gallery]').click()`);await ready(user,1);
  await admin.visit(origin+'/admin/accounts/2');
  await admin.evaluate(`(()=>{const button=document.querySelector('button[name=action][value=block]');button.form.requestSubmit(button);})()`);
  await admin.waitFor(`document.body.textContent.includes('gesperrt')`);
  await key(user,'ArrowRight',39);
  await user.waitFor(`location.pathname==='/login' && !document.querySelector('[data-instruction-gallery-dialog]')`);
  console.log('Modal sizing/focus, cancelled loading, keyboard, zoom, updated progress, offline retry, explicit confirmation, completed review and revoked session verified.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
