'use strict';
const status=document.getElementById('world-status');
async function read(){
 try{const r=await fetch('/api/visit',{cache:'no-store'});if(!r.ok)throw Error();const s=await r.json();
 const time=String(Math.floor(s.minute/60)).padStart(2,'0')+':'+String(s.minute%60).padStart(2,'0');
 status.textContent='Day '+s.day+' · '+time+' · '+s.season+' · '+(s.clock_error?'Clock stopped unexpectedly':s.clock==='frozen'?'Still view':'Ecology running')+' · No inhabitant';
 }catch(e){status.textContent='Guest world unavailable. Refresh the outer tab to begin again.'}
}
read();setInterval(read,5000);
