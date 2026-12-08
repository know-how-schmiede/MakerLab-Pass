// Display only. Clear names on removal, expiry or any failed local request.
(() => {
  const logo=document.querySelector('#logo'),person=document.querySelector('#person'),name=document.querySelector('#name');
  let clearTimer;
  const clear=()=>{clearTimeout(clearTimer);name.textContent='';person.hidden=true;logo.hidden=false;};
  const tick=async()=>{
    try{
      const response=await fetch('/state',{cache:'no-store',signal:AbortSignal.timeout(1000),redirect:'error'});
      if(!response.ok)throw Error();
      const state=await response.json();
      clear();
      if(state.state==='person' && typeof state.name==='string' && state.lease_ms>0 && state.lease_ms<=3000){
        name.textContent=state.name;person.hidden=false;logo.hidden=true;
        clearTimer=setTimeout(clear,state.lease_ms);
      }
    }catch{clear();}
    setTimeout(tick,250);
  };
  addEventListener('offline',clear);
  addEventListener('pagehide',clear);
  addEventListener('pageshow',event=>{if(event.persisted){clear();location.reload();}});
  clear();tick();
})();
