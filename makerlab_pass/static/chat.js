// Read receipts are explicit: foreground + focus + a visible incoming bubble.
(() => {
  const badge=document.querySelector('[data-chat-unread]');
  const panel=document.querySelector('[data-chat-conversation]');
  const updateBadge=value=>{if(badge){badge.textContent=value?` (${value})`:'';badge.dataset.count=value;}};
  const json=async(url,options={})=>{
    const response=await fetch(url,{cache:'no-store',signal:AbortSignal.timeout(8000),...options});
    if(response.redirected||response.status===403){const error=Error('Conversation unavailable. Sign in again or contact the team.');error.denied=true;throw error;}
    const data=await response.json();if(!response.ok)throw Error(data.error||'Your change could not be saved.');return data;
  };
  if(!panel){if(badge)setInterval(()=>json('/messages/unread').then(data=>updateBadge(data.unread)).catch(()=>{}),15000);return;}
  const id=panel.dataset.chatConversation,feed=panel.querySelector('.chat-feed'),form=panel.querySelector('form'),status=panel.querySelector('#chat-status');
  let after=Number(panel.dataset.lastSequence),polling=false,reading=false,sending=false,lastActivity=0,stopped=false;
  const fail=error=>{status.textContent=error.message;if(error.denied){stopped=true;feed.replaceChildren();form.hidden=true;}};
  const unreadElements=()=>[...feed.querySelectorAll('[data-read-ticket]')];
  const visible=element=>{
    const rect=element.getBoundingClientRect();return rect.bottom>0&&rect.top<innerHeight&&rect.right>0&&rect.left<innerWidth&&rect.height>0;
  };
  const acknowledge=async()=>{
    if(stopped||reading||document.visibilityState!=='visible'||!document.hasFocus())return;
    const elements=unreadElements().filter(visible).slice(0,50);if(!elements.length)return;
    reading=true;
    try{
      const data=await json(`/messages/${id}/read`,{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':panel.dataset.csrf},body:JSON.stringify({visible:true,focused:true,receipts:elements.map(e=>({id:Number(e.dataset.messageId),ticket:e.dataset.readTicket}))})});
      for(const value of data.read_ids){const element=feed.querySelector(`[data-message-id="${value}"]`);if(element){element.removeAttribute('data-read-ticket');element.querySelector('.chat-message-meta span').textContent='Read';}}
      updateBadge(data.unread);
    }catch(error){fail(error);}finally{reading=false;}
  };
  const observer=new IntersectionObserver(()=>acknowledge(),{threshold:0});
  const observe=()=>unreadElements().forEach(element=>observer.observe(element));
  const poll=async()=>{
    if(stopped||polling)return;polling=true;
    try{
      const data=await json(`/messages/${id}/updates?after=${after}`);
      const template=document.createElement('template');template.innerHTML=data.html;
      for(const element of [...template.content.children])if(!feed.querySelector(`#${element.id}`))feed.append(element);
      after=data.last_sequence;
      for(const value of data.read_ids){const state=feed.querySelector(`#message-${value} [data-delivery]`);if(state)state.textContent='Read';}
      updateBadge(data.unread);status.textContent='';observe();acknowledge();
      if(data.has_more)setTimeout(poll,0);
    }catch(error){fail(error);}finally{polling=false;}
  };
  form.addEventListener('submit',async event=>{
    event.preventDefault();if(sending||stopped||!form.checkValidity())return;sending=true;form.querySelector('button').disabled=true;
    try{const data=await json(form.action,{method:'POST',headers:{Accept:'application/json'},body:new FormData(form)});form.elements.body.value='';form.elements.client_message_id.value=data.client_message_id;await poll();feed.lastElementChild?.scrollIntoView({block:'nearest'});}
    catch(error){fail(error);}finally{sending=false;form.querySelector('button').disabled=false;}
  });
  for(const name of ['focus','visibilitychange','scroll','resize'])addEventListener(name,acknowledge,{passive:true});
  for(const name of ['pointerdown','keydown'])addEventListener(name,()=>{
    if(stopped||document.visibilityState!=='visible'||!document.hasFocus()||Date.now()-lastActivity<10000)return;
    lastActivity=Date.now();json('/messages/activity',{method:'POST',headers:{'Content-Type':'application/json','X-CSRF-Token':panel.dataset.csrf},body:'{}'}).catch(fail);
  },{passive:true});
  const focus=new URL(location.href).searchParams.get('focus');if(focus&&/^\d+$/.test(focus))feed.querySelector(`#message-${focus}`)?.scrollIntoView({block:'center'});
  observe();poll();setInterval(poll,4000);setInterval(acknowledge,1500);
})();
