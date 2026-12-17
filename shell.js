'use strict';
(()=>{
 const allowed=new Set(['guest','world','explore','close','interior','workshop','naturalist','library','shared-observatory','session']);
 const frame=document.getElementById('visit'),loading=document.getElementById('loading'),status=document.getElementById('loading-status'),retry=document.getElementById('retry');
 const pending=new Map();let worker=null,seq=0,ready=false,activeURL='',startupTimer=null;
 function parse(){const raw=location.hash.slice(1),at=raw.indexOf('?');const name=(at<0?raw:raw.slice(0,at))||'guest';const query=at<0?'':raw.slice(at);return allowed.has(name)&&query.length<2048?{name,query}:{name:'guest',query:''}}
 function open(){if(!ready)return;const {name,query}=parse(),dest=name+'.html'+query;if(dest===activeURL)return;activeURL=dest;
  // Replacing the frame, instead of setting its src after the first page,
  // avoids extra nested history entries. The top-level hash owns navigation.
  const previous=document.getElementById('visit'),next=document.createElement('iframe');next.id='visit';next.title='FieldStation — guest world';next.src=dest;previous.replaceWith(next);next.addEventListener('load',()=>{document.title=next.contentDocument?.title||'FieldStation — A first visit'},{once:true});
 }
 function rejectAll(message){for(const {reject,timer} of pending.values()){clearTimeout(timer);reject(Error(message))}pending.clear()}
 function fail(text){clearTimeout(startupTimer);worker?.terminate();worker=null;ready=false;rejectAll('Guest world unavailable');status.textContent=text;loading.hidden=false;document.getElementById('visit').hidden=true;retry.hidden=false;}
 function request(path,method='GET'){
  if(!ready||!worker)return Promise.reject(Error('World is not ready'));
  if(pending.size>=64)return Promise.reject(Error('World is busy'));
  return new Promise((resolve,reject)=>{const id=++seq,timer=setTimeout(()=>{pending.delete(id);reject(Error('Observation timed out'))},12000);pending.set(id,{resolve,reject,timer});worker.postMessage({type:'request',id,path,method})});
 }
 window.FieldStation=Object.freeze({request,navigate(name,query=''){
  if(!allowed.has(name)||typeof query!=='string'||query.length>=2048||query&&!query.startsWith('?'))return false;
  const hash='#'+name+query;if(location.hash===hash)open();else location.hash=hash;return true;
 }});
 function start(){retry.hidden=true;loading.hidden=false;status.textContent='Preparing your own little world…';ready=false;activeURL='';
  try{worker=new Worker('./worker.mjs',{type:'module',name:'fieldstation-world'});}catch(e){fail('This browser could not start the world. Try a current browser.');return;}
  startupTimer=setTimeout(()=>fail('The runtime took too long to load. Check your connection and try again.'),120000);
  worker.onmessage=e=>{const m=e.data;if(m.type==='progress'){status.textContent=m.text;return;}
   if(m.type==='ready'){clearTimeout(startupTimer);ready=true;loading.hidden=true;open();return;}
   if(m.type==='fatal'){console.error('FieldStation startup:',m.text);fail('The world could not be opened. Check your internet connection or try again.');return;}
   if(m.type==='response'){const item=pending.get(m.id);if(!item)return;clearTimeout(item.timer);pending.delete(m.id);item.resolve(m);}
  };
  worker.onerror=e=>{console.error('FieldStation worker:',e.message);fail('The browser runtime could not be loaded. You can retry, or download the local edition.')};
 }
 retry.addEventListener('click',start);window.addEventListener('hashchange',open);window.addEventListener('pagehide',e=>{if(!e.persisted){worker?.terminate();rejectAll('Visit ended')}});start();
})();
