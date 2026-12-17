'use strict';
// Loaded before the original page scripts. Existing /api/... reads become
// in-process worker requests; ordinary assets remain static relative URLs.
(()=>{
 const ownURL=new URL(location.href),base=new URL('./',ownURL);
 if(window===window.parent||!window.parent.FieldStation){
  // A bookmarked individual page opens a fresh top-level visit.
  const page=ownURL.pathname.split('/').pop().replace(/\.html$/,'');
  if(page!=='index')location.replace(new URL('./#'+page+ownURL.search,base));
  return;
 }
 const host=window.parent.FieldStation,nativeFetch=window.fetch.bind(window);
 window.fetch=(input,init={})=>{
  const url=typeof input==='string'?input:input instanceof URL?input.href:input?.url;
  const u=new URL(url,ownURL);
  const apiPath=typeof url==='string'&&url.startsWith('/api/')?url:null;
  if(!apiPath)return nativeFetch(input,init);
  const method=(init.method||input?.method||'GET').toUpperCase();
  const signal=init.signal||input?.signal;
  if(signal?.aborted)return Promise.reject(new DOMException('Aborted','AbortError'));
  return new Promise((resolve,reject)=>{
   let settled=false;
   function finish(fn,v){if(settled)return;settled=true;signal?.removeEventListener('abort',abort);fn(v)}
   function abort(){finish(reject,new DOMException('Aborted','AbortError'))}
   signal?.addEventListener('abort',abort,{once:true});
   host.request(apiPath,method).then(r=>finish(resolve,new Response(method==='HEAD'?null:r.body,{status:r.status,headers:{'Content-Type':r.content_type}})),e=>finish(reject,e));
  });
 };
 document.addEventListener('click',e=>{
  if(e.defaultPrevented||e.button!==0||e.metaKey||e.ctrlKey||e.shiftKey||e.altKey)return;
  const anchor=e.target.closest?.('a[href]');if(!anchor||anchor.target==='_blank'||anchor.hasAttribute('download'))return;
  const u=new URL(anchor.href,ownURL);
  if(u.origin!==base.origin||!u.pathname.startsWith(base.pathname))return;
  const file=u.pathname.slice(base.pathname.length);
  if(!/^[a-z-]+\.html$/.test(file))return;
  if(host.navigate(file.replace(/\.html$/,''),u.search)){e.preventDefault()}
 });
 // A browser's visibility state follows the tab. The worker remains owned by
 // the parent during page turns; no child page is permitted to create a world.
})();
