(() => {
 const name=document.getElementById('resident-name'),activity=document.getElementById('resident-activity'),world=document.getElementById('world-time');
 async function refresh(){try{
  const r=await fetch('/api/resident/public',{cache:'no-store'});if(!r.ok)throw Error();const a=await r.json();
  name.textContent=a.withheld?'Resident data withheld':a.active?(a.name||'Unnamed bear'):'No resident yet';
  activity.textContent=a.withheld?'This ecology-only publication does not include resident information.':a.active?(a.activity==='unavailable'?'Private time':a.activity||'No activity shared'):'This world has no initialized resident.';
 }catch(e){name.textContent='Resident status unavailable';activity.textContent='Could not retrieve shared activity.'}
 if(world){try{const r=await fetch('/api/now',{cache:'no-store'});if(!r.ok)throw Error();const s=await r.json(),m=s.minute;world.textContent=`Day ${s.day} · ${String(Math.floor(m/60)).padStart(2,'0')}:${String(m%60).padStart(2,'0')} · ${s.biosphere.season}`;}catch(e){world.textContent='World time unavailable';}}
 }
 refresh();setInterval(refresh,5000);
})();
