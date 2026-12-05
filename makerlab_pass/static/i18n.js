// Only UI message IDs are translated. User text and content are left intact.
(() => {
  const messages=JSON.parse(document.querySelector('#ui-translations')?.textContent || '{}');
  window.makerlabTranslate=(message,values={})=>{
    const translated=messages[message] ?? message;
    return translated.replace(/%\((\w+)\)s/g,(match,key)=>String(values[key] ?? match));
  };
})();
