// Read receipts are explicit: foreground + focus + a visible incoming bubble.
(() => {
  const t=window.makerlabTranslate;
  const badges=document.querySelectorAll('[data-chat-unread]');
  const panel=document.querySelector('[data-chat-conversation]');
  document.querySelector('#chat-user-search')?.addEventListener('input',event=>{
    const query=event.target.value.trim().toLocaleLowerCase();
    for(const entry of document.querySelectorAll('[data-chat-user]'))entry.hidden=!entry.textContent.toLocaleLowerCase().includes(query);
  });
  const updateBadge=data=>{
    for(const badge of badges){
      const link=badge.closest('[data-chat-scope]');
      const value=typeof data==='number'?data:(data[`unread_${link.dataset.chatScope}`]??data.unread);
      badge.textContent=value?` (${value})`:'';badge.dataset.count=value;
      const indicator=link.querySelector('[data-chat-indicator]');
      if(indicator){
        indicator.hidden=!value;
        indicator.querySelector('[data-chat-unread-label]').textContent=t(value===1?'%(count)s unread message':'%(count)s unread messages',{count:value});
      }
    }
    const own=typeof data==='number'?data:(data.unread_own??data.unread??0);
    const team=typeof data==='number'?data:(data.unread_team??0);
    for(const notice of document.querySelectorAll('[data-portal-chat-notice]'))notice.hidden=!(notice.dataset.portalChatScope==='team'?team:own);
    for(const empty of document.querySelectorAll('[data-portal-chat-empty]'))empty.hidden=!!(own+(empty.dataset.portalChatTeam==='yes'?team:0));
  };
  const json=async(url,options={})=>{
    let response;
    try{response=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(8000),...options});}
    catch{throw Error(t('Connection failed. Please try again.'));}
    if(response.redirected||response.status===403){const error=Error(t('Conversation unavailable. Sign in again or contact the team.'));error.denied=true;throw error;}
    const data=await response.json();if(!response.ok)throw Error(t(data.error||'Your change could not be saved.'));return data;
  };
  if(!panel){if(badges.length)setInterval(()=>json('/messages/unread').then(data=>updateBadge(data)).catch(()=>{}),15000);return;}
  const id=panel.dataset.chatConversation,feed=panel.querySelector('.chat-feed'),form=panel.querySelector('form'),status=panel.querySelector('#chat-status');
  const side=panel.dataset.team==='1'?'team=1&':'';
  const updateThread=data=>{const pill=document.querySelector('[aria-current=page] [data-thread-unread]');if(pill){pill.textContent=data.conversation_unread;pill.hidden=!data.conversation_unread;}};
  const markRead=element=>{element.removeAttribute('data-read-ticket');element.querySelector('[data-delivery]').textContent=element.dataset.readLabel||t(element.dataset.system==='true'?'Read':'Read by team');};
  let after=Number(panel.dataset.lastSequence),polling=false,reading=false,sending=false,lastActivity=0,stopped=false;
  const fail=error=>{status.textContent=error.message;if(error.denied){stopped=true;feed.replaceChildren();form.elements.body.value='';form.hidden=true;document.querySelector('.chat-sidebar')?.replaceChildren();document.querySelector('.chat-room-heading')?.replaceChildren();updateBadge(0);json('/messages/unread').then(data=>updateBadge(data)).catch(()=>{});}};
  const unreadElements=()=>[...feed.querySelectorAll('[data-read-ticket]')];
  const visible=element=>{
    const rect=element.getBoundingClientRect(),clip=feed.getBoundingClientRect();return rect.bottom>Math.max(0,clip.top)&&rect.top<Math.min(innerHeight,clip.bottom)&&rect.right>0&&rect.left<innerWidth&&rect.height>0;
  };
  const acknowledge=async()=>{
    if(stopped||reading||document.visibilityState!=='visible'||!document.hasFocus())return;
    const elements=unreadElements().filter(visible).slice(0,50);if(!elements.length)return;
    reading=true;
    try{
      const data=await json(`/messages/${id}/read?${side}`,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':panel.dataset.csrf},body:JSON.stringify({visible:true,focused:true,receipts:elements.map(e=>({id:Number(e.dataset.messageId),ticket:e.dataset.readTicket}))})});
      if(stopped)return;
      for(const value of data.read_ids){const element=feed.querySelector(`[data-message-id="${value}"]`);if(element)markRead(element);}
      updateBadge(data);
      updateThread(data);
    }catch(error){fail(error);}finally{reading=false;}
  };
  const observer=new IntersectionObserver(()=>acknowledge(),{root:feed,threshold:0});
  const observe=()=>unreadElements().forEach(element=>observer.observe(element));
  const poll=async()=>{
    if(stopped||polling)return;polling=true;
    try{
      const stickToEnd=feed.scrollHeight-feed.scrollTop-feed.clientHeight<80;
      const data=await json(`/messages/${id}/updates?${side}after=${after}`);
      if(stopped)return;
      const template=document.createElement('template');template.innerHTML=data.html;
      for(const element of [...template.content.children])if(!feed.querySelector(`#${element.id}`))feed.append(element);
      after=data.last_sequence;
      for(const value of data.read_ids){const element=feed.querySelector(`#message-${value}`);if(element)markRead(element);}
      if(stickToEnd)feed.scrollTop=feed.scrollHeight;
      updateBadge(data);updateThread(data);status.textContent='';observe();acknowledge();
      if(data.has_more)setTimeout(poll,0);
    }catch(error){fail(error);}finally{polling=false;}
  };
  form.addEventListener('submit',async event=>{
    event.preventDefault();if(sending||stopped||!form.checkValidity())return;sending=true;form.querySelector('button').disabled=true;
    try{const data=await json(form.action,{method:'POST',headers:{Accept:'application/json'},body:new FormData(form)});form.elements.body.value='';form.elements.client_message_id.value=data.client_message_id;await poll();feed.lastElementChild?.scrollIntoView({block:'nearest'});}
    catch(error){fail(error);}finally{sending=false;form.querySelector('button').disabled=false;}
  });
  for(const name of ['focus','visibilitychange','scroll','resize'])addEventListener(name,acknowledge,{passive:true});
  feed.addEventListener('scroll',acknowledge,{passive:true});
  for(const name of ['pointerdown','keydown'])addEventListener(name,()=>{
    if(stopped||document.visibilityState!=='visible'||!document.hasFocus()||Date.now()-lastActivity<10000)return;
    lastActivity=Date.now();json('/messages/activity',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':panel.dataset.csrf},body:'{}'}).catch(fail);
  },{passive:true});
  const focus=new URL(location.href).searchParams.get('focus');
  const target=focus&&/^\d+$/.test(focus)?feed.querySelector(`#message-${focus}`):feed.querySelector('[data-read-ticket]');
  if(target)feed.scrollTop=target.offsetTop-feed.offsetTop-20;else feed.scrollTop=feed.scrollHeight;
  observe();poll();setInterval(poll,4000);setInterval(acknowledge,1500);
})();
