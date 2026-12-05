// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8773';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-help-'));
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
        await writeFile(`docu/screenshots/help-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  await mkdir('docu/screenshots',{recursive:true});
  const user=await newPage(),pending=await newPage(),forced=await newPage(),publicPage=await newPage();
  await user.login(2);
  assert.equal(await user.evaluate('document.documentElement.lang'),'en');
  assert.equal(await user.evaluate(`!!document.querySelector('[data-first-steps]')`),true);
  assert.equal(await user.evaluate(`document.querySelectorAll('[data-first-steps] .quick-start li').length`),4);
  assert.ok(await user.evaluate(`document.querySelector('[data-first-steps] .quick-start').textContent.trim().split(/\\s+/).length`)<=130);
  await user.capture('erstanmeldung-en');
  await user.visit(origin+'/help');await user.capture('hauptseite-en');
  for(const topic of ['profile','training','messages']){
    await user.visit(origin+'/help/'+topic);
    assert.equal(await user.evaluate(`document.querySelector('.help-guide ol li')!==null`),true);
  }
  await user.visit(origin+'/profile#interface-language');
  await user.submit('form[action$="/profile/language"]',{ui_language:'de'});
  await user.waitFor(`document.documentElement.lang==='de'`);
  await user.evaluate(`document.querySelector('[data-footer-help]').click()`);
  await user.waitFor(`location.pathname==='/help' && document.querySelector('h1').textContent==='Hilfe'`);
  await user.capture('hauptseite-de');
  await user.visit(origin+'/help/training');await user.capture('einweisungen-de');
  assert.equal(await user.evaluate(`document.querySelector('.help-guide').textContent.includes('Bestätigungshaken')`),true);
  await user.visit(origin+'/help/profile');
  assert.equal(await user.evaluate(`document.querySelector('main').textContent.includes('Spracheinstellungen')`),true);
  await user.visit(origin+'/help/messages');
  assert.equal(await user.evaluate(`document.querySelector('.help-guide').textContent.includes('berechtigte MakerLab-Team')`),true);
  await user.visit(origin+'/portal');
  assert.equal(await user.evaluate(`document.querySelector('[data-first-steps]').textContent.includes('Deine n')`),true);
  await user.submit('[data-first-steps] form');
  await user.waitFor(`!document.querySelector('[data-first-steps]')`);
  assert.equal(await user.evaluate(`document.querySelector('[data-footer-help]').textContent`),'Hilfe');
  await user.capture('ausgeblendet');
  await user.submit('header form');await user.waitFor(`location.pathname==='/login'`);
  await user.login(2);
  assert.equal(await user.evaluate(`!!document.querySelector('[data-first-steps]')`),false);
  assert.equal(await user.evaluate('document.documentElement.lang'),'de');
  await publicPage.visit(origin+'/help');
  assert.equal(await publicPage.evaluate('document.documentElement.lang'),'en');
  assert.equal(await publicPage.evaluate(`document.querySelector('main').textContent.includes('Alex Example')`),false);
  await publicPage.login(2);
  assert.equal(await publicPage.evaluate(`!!document.querySelector('[data-first-steps]')`),false);
  await pending.login(3);
  assert.equal(await pending.evaluate(`!!document.querySelector('[data-first-steps]')`),true);
  assert.equal(await pending.evaluate(`!!document.querySelector('[data-first-steps] a[href="/profile"]')`),false);
  await pending.capture('wartendes-konto');
  await forced.visit(origin+'/login');
  await forced.submit('main form',{email:'test-4@hs-pforzheim.de',password:'synthetic-password-123'});
  await forced.waitFor(`location.pathname==='/password/first'`);
  await forced.evaluate(`document.querySelector('[data-footer-help]').click()`);
  await forced.waitFor(`location.pathname==='/help'`);
  assert.equal(await forced.evaluate(`document.querySelector('main').textContent.includes('Set your personal password')`),true);
  await forced.visit(origin+'/password/first');
  await forced.submit('main form',{current_password:'synthetic-password-123',password:'synthetic-personal-password-789',password_confirmation:'synthetic-personal-password-789'});
  await forced.waitFor(`location.pathname==='/login'`);
  await forced.submit('main form',{email:'test-4@hs-pforzheim.de',password:'synthetic-personal-password-789'});
  await forced.waitFor(`location.pathname==='/portal' && !!document.querySelector('[data-first-steps]')`);
  console.log('English first steps, public footer help, all guides, German preference, persistent dismissal, account isolation and required-password flow verified.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
