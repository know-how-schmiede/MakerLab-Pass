// Isolated synthetic browser sessions. Never contacts an SMTP server.
import {spawn} from 'node:child_process';
import {mkdtemp,readFile,writeFile,mkdir} from 'node:fs/promises';
import os from 'node:os';
import path from 'node:path';
import assert from 'node:assert/strict';
const version=(await readFile('version.py','utf8')).match(/__version__ = "([^"]+)"/)[1];
const origin='http://127.0.0.1:8771';
const profile=await mkdtemp(path.join(os.tmpdir(),'makerlab-webpage-content-'));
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
        assert.ok(state.scroll<=state.width,`${name} overflow ${width}`);assert.equal(state.broken,0);assert.ok(state.labels);assert.ok(state.title.includes(version));
        assert.equal(await evaluate(`!!document.querySelector('header .wordmark .brand-tagline')`),true);
        assert.equal(await evaluate(`!!document.querySelector('nav .session-controls')`),false);
        assert.equal(await evaluate(`!!document.querySelector('header .header-login') !== !!document.querySelector('header .session-controls')`),true);
        const metrics=await command('Page.getLayoutMetrics');const result=await command('Page.captureScreenshot',{format:'png',captureBeyondViewport:true,clip:{x:0,y:0,width,height:Math.ceil(metrics.cssContentSize.height),scale:1}});
        await writeFile(`docu/screenshots/webpage-content-${name}-${mobile?'mobil':'desktop'}.png`,Buffer.from(result.data,'base64'));
      }
      console.log(name+': desktop/mobile labels, assets and layout verified');
      await command('Emulation.setDeviceMetricsOverride',{width:1440,height:1000,deviceScaleFactor:1,mobile:false});
    };
    const login=async id=>{await visit(origin+'/login');await submit('main form',{email:`test-${id}@hs-pforzheim.de`,password:'synthetic-password-123'});await waitFor(`location.pathname==='/portal'`);};
    return {command,evaluate,waitFor,visit,submit,capture,login,browserContextId,targetId};
  };
  const click=async(page,selector)=>{
    const position=await page.evaluate(`(()=>{const element=document.querySelector(${JSON.stringify(selector)});if(!element)throw Error('Missing click target');element.scrollIntoView({block:'center'});const box=element.getBoundingClientRect();return {x:box.x+box.width/2,y:box.y+box.height/2};})()`);
    await page.command('Input.dispatchMouseEvent',{type:'mousePressed',button:'left',clickCount:1,...position});
    await page.command('Input.dispatchMouseEvent',{type:'mouseReleased',button:'left',clickCount:1,...position});
    await delay(400);
  };
  const openedPage=async(contextId,path)=>{
    for(let i=0;i<100;i++){
      const {targetInfos}=await browser('Target.getTargets');
      const target=targetInfos.find(target=>target.type==='page' && target.browserContextId===contextId && target.url===origin+path);
      if(target){const page=await newPage({targetId:target.targetId,browserContextId:contextId});await page.waitFor(`document.readyState==='complete'`);return page;}
      await delay(100);
    }
    throw Error('New page not found: '+path);
  };
  await mkdir('docu/screenshots',{recursive:true});
  const admin=await newPage(),user=await newPage(),publicPage=await newPage();
  await admin.login(1);await user.login(2);
  await publicPage.visit(origin+'/login');
  await admin.visit(origin+'/admin/settings/webpage');
  assert.equal(await admin.evaluate(`document.querySelector('[name=link_0_url]').value`),'https://makerlab.example.org/');
  const imprint='# Synthetic MakerLab\n\n**Local test content**\n\n## Contact\n\n- Example Street 12\n- Example City\n\n[Contact by email](mailto:lab@example.org)\n\n| Area | Contact |\n| --- | --- |\n| Workshop | MakerLab team |';
  const privacy='# Synthetic privacy page\n\nThis text is test data.\n\n## Profile information\n\n- Account details\n- Training records\n\n**Questions:** [Contact](mailto:privacy@example.org)\n\n> Local preview only.';
  const values={imprint_markdown:imprint,privacy_markdown:privacy,imprint_url:'',privacy_url:''};
  for(let i=0;i<5;i++)Object.assign(values,{[`link_${i}_title`]:['MakerLab Homepage','Workshops','Contact window','Opening hours','Contact'][i],
    [`link_${i}_url`]:origin+['/impressum?mode=same','/datenschutz?mode=tab','/impressum?mode=window','/datenschutz?mode=hours','/impressum?mode=contact'][i],
    [`link_${i}_opening`]:['same','tab','window','same','tab'][i]});
  await admin.evaluate(`(()=>{const form=document.querySelector('[data-webpage-settings]');for(const[key,value]of Object.entries(${JSON.stringify(values)}))form.elements.namedItem(key).value=value;})()`);
  await click(admin,'button[name=preview_document][value=imprint]');
  const preview=await openedPage(admin.browserContextId,'/admin/settings/webpage/preview');
  assert.equal(await preview.evaluate(`document.querySelector('.notice').textContent.includes('nicht gespeichert')`),true);
  assert.equal(await preview.evaluate(`!!document.querySelector('.legal-content strong')`),true);
  await preview.capture('vorschau');
  assert.equal(await publicPage.evaluate(`fetch(${JSON.stringify(origin+'/impressum')}).then(response=>response.status)`),404);
  await browser('Target.closeTarget',{targetId:preview.targetId});
  await admin.submit('[data-webpage-settings]');
  await admin.waitFor(`document.querySelector('.notice')?.textContent.includes('gespeichert')`);
  assert.equal(await admin.evaluate(`document.querySelectorAll('footer nav a').length`),8);
  await admin.capture('einstellungen');
  await publicPage.visit(origin+'/impressum');
  assert.equal(await publicPage.evaluate(`document.querySelectorAll('footer nav a').length`),8);
  assert.equal(await publicPage.evaluate(`!!document.querySelector('.legal-content table')`),true);
  await publicPage.capture('impressum');
  await publicPage.visit(origin+'/datenschutz');await publicPage.capture('datenschutz');
  await user.visit(origin+'/portal');await user.capture('footer');
  const tab=await publicPage.evaluate(`document.querySelectorAll('footer nav a')[1].getAttribute('target')`);
  assert.equal(tab,'_blank');
  await click(user,'.footer-custom-links a:nth-child(1)');await user.waitFor(`location.search==='?mode=same'`);
  assert.equal(await user.evaluate(`document.querySelector('.signed-in-user').textContent.includes('Alex Example')`),true);
  await click(publicPage,'.footer-custom-links a:nth-child(2)');
  const newTab=await openedPage(publicPage.browserContextId,'/datenschutz?mode=tab');
  assert.equal(await newTab.evaluate(`window.opener===null && document.referrer===''`),true);
  await browser('Target.closeTarget',{targetId:newTab.targetId});
  await click(publicPage,'.footer-custom-links a:nth-child(3)');
  const newWindow=await openedPage(publicPage.browserContextId,'/impressum?mode=window');
  assert.equal(await newWindow.evaluate(`window.opener===null && document.referrer===''`),true);
  const mainBounds=await browser('Browser.getWindowForTarget',{targetId:publicPage.targetId});
  const popupBounds=await browser('Browser.getWindowForTarget',{targetId:newWindow.targetId});
  assert.notEqual(popupBounds.windowId,mainBounds.windowId);
  await browser('Target.closeTarget',{targetId:newWindow.targetId});
  // A blocked requested popup must retain the ordinary protected _blank anchor.
  await publicPage.evaluate(`window.open=()=>null`);
  await click(publicPage,'.footer-custom-links a:nth-child(3)');
  const fallback=await openedPage(publicPage.browserContextId,'/impressum?mode=window');
  assert.equal(await fallback.evaluate(`window.opener===null`),true);
  await browser('Target.closeTarget',{targetId:fallback.targetId});
  const otherAdmin=await newPage();await otherAdmin.login(1);await otherAdmin.visit(origin+'/admin/settings/webpage');
  await admin.submit('[data-webpage-settings]',{link_4_title:'Updated contact'});
  await admin.waitFor(`document.querySelector('.notice')?.textContent.includes('gespeichert')`);
  await otherAdmin.submit('[data-webpage-settings]',{link_4_title:'Stale contact'});
  await otherAdmin.waitFor(`document.querySelector('.notice.error')?.textContent.includes('anderen Sitzung')`);
  assert.equal(await otherAdmin.evaluate(`document.querySelector('[name=link_4_title]').value`),'Updated contact');
  await otherAdmin.capture('konflikt');
  console.log('Legacy values, unpublished preview, Markdown, five titled links, same/tab/window, popup fallback and concurrent edit guard verified.');
} finally {for(const socket of sockets)socket.close();chrome.kill();}
