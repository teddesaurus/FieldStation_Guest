// One dedicated worker, one disposable world. No network API or upload of state.
// Runtime is pinned, not a floating latest dependency. In production Pyodide
// downloads public runtime files from this CDN; all ecology runs locally.
import {loadPyodide} from 'https://cdn.jsdelivr.net/pyodide/v314.0.8/full/pyodide.mjs';
const runtimeURL='https://cdn.jsdelivr.net/pyodide/v314.0.8/full/';
let world=null,clock=null;
function send(id,status,body,content_type='application/json; charset=utf-8'){
 self.postMessage({type:'response',id,status,body,content_type});
}
function progress(text){self.postMessage({type:'progress',text})}
async function start(){
 try{
  progress('Loading the Python runtime…');
  const py=await loadPyodide({indexURL:runtimeURL});
  progress('Unfolding the world…');
  const r=await fetch(new URL('./kernel.zip',import.meta.url),{cache:'no-cache'});
  if(!r.ok)throw Error('The guest kernel could not be downloaded.');
  py.unpackArchive(await r.arrayBuffer(),'zip',{extractDir:'/fieldstation'});
  py.runPython('import sys; sys.path.insert(0, "/fieldstation")');
  const module=py.pyimport('browser_runtime');
  world=module.BrowserWorld();module.destroy();
  self.postMessage({type:'ready'});
  // No catch-up runs and no forced tasks. The clock advances only while this
  // tab exists and the browser permits the worker to run. Timers may pause.
  clock=setInterval(()=>{
   try{if(!world.tick()){clearInterval(clock);self.postMessage({type:'clock-error'})}}
   catch(e){clearInterval(clock);self.postMessage({type:'clock-error'})}
  },30000);
 }catch(error){self.postMessage({type:'fatal',text:String(error).slice(0,400)})}
}
self.onmessage=event=>{
 const m=event.data;if(!m||m.type!=='request'||!Number.isSafeInteger(m.id))return;
 if(!world){send(m.id,503,JSON.stringify({error:'World is not ready'}));return;}
 if(typeof m.path!=='string'||m.path.length>4096){send(m.id,400,JSON.stringify({error:'Invalid observation'}));return;}
 try{const response=JSON.parse(world.request_json(m.path,m.method||'GET'));send(m.id,response.status,response.body,response.content_type)}
 catch(error){send(m.id,503,JSON.stringify({error:'Guest view unavailable'}))}
};
start();
