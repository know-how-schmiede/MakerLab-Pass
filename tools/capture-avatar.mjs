// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8770';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-avatar-'));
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
      await evaluate(`[...document.images].forEach(image=>image.loading='eager')`);
      await waitFor(`[...document.images].every(image=>image.hidden || image.complete && image.naturalWidth>0)`);
      for(const [width,mobile]of[[1440,false],[390,true]]){
        await command('Emulation.setDeviceMetricsOverride',{width,height:1000,deviceScaleFactor:1,mobile});await delay(200);
        const state=await evaluate(`({width:innerWidth,scroll:document.documentElement.scrollWidth,broken:[...document.images].filter(i=>!i.hidden&&(!i.complete||!i.naturalWidth)).length,labels:[...document.querySelectorAll('input:not([type=hidden]),select,textarea')].every(e=>e.labels.length>0),title:document.title})`);
        assert.ok(state.scroll<=state.width,`${name} overflow ${width}`);assert.equal(state.broken,0);assert.ok(state.labels);assert.ok(state.title.includes(version));
        assert.equal(await evaluate(`(()=>{const picture=document.querySelector('[data-avatar-preview] .avatar');const text=document.querySelector('[data-avatar-preview] + div');return !picture||!text||picture.getBoundingClientRect().right<=text.getBoundingClientRect().left;})()`),true,`${name} avatar overlaps text ${width}`);
        assert.equal(await evaluate(`!!document.querySelector('header .wordmark .brand-tagline')`),true);
        assert.equal(await evaluate(`!!document.querySelector('nav .session-controls')`),false);
        assert.equal(await evaluate(`!!document.querySelector('header .header-login') !== !!document.querySelector('header .session-controls')`),true);
        const metrics=await command('Page.getLayoutMetrics');const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:Math.ceil(metrics.cssContentSize.height),scale:1}});
        await writeFile(`docu/screenshots/avatar-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId};
  };
  await mkdir('docu/screenshots',{recursive:true});
  const admin=await newPage(),user=await newPage(),stranger=await newPage();
  await admin.login(1);await user.login(2);await stranger.login(4);
  await user.visit(origin+'/profile');
  assert.equal(await user.evaluate(`document.querySelector('[data-avatar-preview] .avatar').textContent.trim()`),'AE');
  assert.equal(await user.evaluate(`!!document.querySelector('[data-avatar-preview] img')`),false);
  await user.capture('initialen');
  const choosePicture=async(page,color)=>{
    await page.evaluate(`(async()=>{
      const canvas=document.createElement('canvas');canvas.width=400;canvas.height=300;
      const context=canvas.getContext('2d');context.fillStyle=${JSON.stringify(color)};context.fillRect(0,0,400,300);
      context.fillStyle='#ffc20a';context.beginPath();context.moveTo(200,40);context.lineTo(310,150);context.lineTo(200,260);context.lineTo(90,150);context.closePath();context.fill();
      const blob=await new Promise(resolve=>canvas.toBlob(resolve,'image/png'));
      const transfer=new DataTransfer();transfer.items.add(new File([blob],'synthetic-avatar.png',{type:'image/png'}));
      const input=document.querySelector('[data-avatar-upload] input[type=file]');input.files=transfer.files;input.dispatchEvent(new Event('change',{bubbles:true}));
    })()`);
    await page.waitFor(`document.querySelector('[data-avatar-preview-status]').textContent.includes('Vorschau') && document.querySelector('[data-avatar-preview] img').naturalWidth>0`);
  };
  await choosePicture(user,'#176b83');
  assert.equal(await user.evaluate(`document.querySelector('[data-avatar-preview] img').src.startsWith('blob:')`),true);
  await user.capture('vorschau');
  await user.submit('[data-avatar-upload]');
  await user.waitFor(`document.querySelector('.notice')?.textContent.includes('Profilbild gespeichert')`);
  const userImage=await user.evaluate(`document.querySelector('[data-avatar-preview] img').src`);
  assert.equal(await stranger.evaluate(`fetch(${JSON.stringify(userImage)}).then(response=>response.status)`),403);
  await user.submit('[data-postal-address]',{street_address:'Synthetic Street 12',address_extra:'Building B',postal_code:'00123',city:'Example City',country:'Example Country'});
  await user.waitFor(`document.querySelector('.notice')?.textContent.includes('Postanschrift gespeichert')`);
  assert.equal(await user.evaluate(`document.querySelector('[name=postal_code]').value`),'00123');
  await user.capture('profil');
  // Verify a failed picture request really reveals the initials underneath it.
  await user.evaluate(`document.querySelector('[data-avatar-preview] img').src='/accounts/999999/avatar.png'`);
  await user.waitFor(`document.querySelector('[data-avatar-preview] img').hidden`);
  assert.equal(await user.evaluate(`document.querySelector('[data-avatar-preview] .avatar>span').textContent`),'AE');
  await user.visit(origin+'/messages');
  assert.equal(await user.evaluate(`document.querySelector('.chat-room-heading .avatar').textContent.trim()`),'ML');
  await user.submit('.chat-compose',{body:'Synthetic question for the MakerLab team'});
  await user.waitFor(`location.pathname.startsWith('/messages/') && Number.isInteger(Number(location.pathname.split('/')[2]))`);
  const conversationPath=await user.evaluate('location.pathname');
  await admin.visit(origin+'/profile');await choosePicture(admin,'#693b85');
  await admin.submit('[data-avatar-upload]');
  await admin.waitFor(`document.querySelector('.notice')?.textContent.includes('Profilbild gespeichert')`);
  await admin.visit(origin+conversationPath+'?team=1');
  await admin.submit('.chat-compose',{body:'Synthetic reply from Robin Admin'});
  await admin.waitFor(`document.querySelector('.chat-feed').textContent.includes('Synthetic reply')`);
  await admin.capture('chat-team');
  await user.visit(origin+conversationPath);
  await user.waitFor(`document.querySelectorAll('.chat-author .avatar img').length===2`);
  assert.equal(await user.evaluate(`document.querySelector('.chat-room-heading .avatar').textContent.trim()`),'ML');
  assert.equal(await user.evaluate(`document.querySelector('main').textContent.includes('Synthetic Street')`),false);
  await user.capture('chat-user');
  await user.visit(origin+'/profile');
  await user.submit('.avatar-delete-form');
  await user.waitFor(`!document.querySelector('[data-avatar-preview] img')`);
  assert.equal(await user.evaluate(`document.querySelector('[name=street_address]').value`),'Synthetic Street 12');
  await user.capture('entfernt');
  await admin.visit(origin+conversationPath+'?team=1');
  assert.equal(await admin.evaluate(`document.querySelector('.chat-room-heading .avatar').textContent.trim()`),'AE');
  assert.equal(await admin.evaluate(`!!document.querySelector('.chat-room-heading .avatar img')`),false);
  await admin.visit(origin+'/admin/accounts/2');
  assert.equal(await admin.evaluate(`document.querySelector('.postal-address').textContent.includes('Synthetic Street 12')`),true);
  await user.visit(origin+'/profile');
  await user.submit('[data-postal-address]',{street_address:'',address_extra:'',postal_code:'',city:'',country:''});
  await user.waitFor(`document.querySelector('.notice')?.textContent.includes('Postanschrift gespeichert')`);
  await admin.visit(origin+'/admin/accounts/2');
  assert.equal(await admin.evaluate(`!!document.querySelector('.postal-address')`),false);
  console.log('Initials, local preview, upload, private avatar access, address persistence, team identity and removal verified.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
