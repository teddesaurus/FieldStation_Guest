'use strict';
const $=id=>document.getElementById(id), select=$('site'), still=$('still'), ctx=$('canvas').getContext('2d');
const initial=new URLSearchParams(location.search).get('site');
if([...select.options].some(o=>o.value===initial))select.value=initial;
still.checked=matchMedia('(prefers-reduced-motion: reduce)').matches;
const labels={oak:'Oak',fern:'Fern',bluestem:'Bluestem',clover:'Clover',goldenrod:'Goldenrod',sedge:'Sedge',pondweed:'Pondweed',oyster_fungus:'Oyster fungus',earthworm:'Earthworm',field_mouse:'Field mouse',dragonfly:'Dragonfly',frog:'Frog',snail:'Aquatic snail',bumblebee:'Bumblebee',grasshopper:'Grasshopper'};
const sprite=v=>({oak:v.stage==='adult'?'oak-'+scene.season:'seedling',oyster_fungus:'fungus',earthworm:'worm',field_mouse:'mouse',bluestem:'grass',dragonfly:v.stage==='aquatic_nymph'?'nymph':'dragonfly'})[v.species]||v.species;
const assets={};let scene=null,request=0,raf=0,failed=0;
const el=(tag,cls,txt)=>{const e=document.createElement(tag);if(cls)e.className=cls;if(txt!==undefined)e.textContent=txt;return e;};
const title=s=>s.replaceAll('_',' ').replace(/\b\w/g,c=>c.toUpperCase());
const pct=v=>Math.round(v*100)+'%';
function datum(name,value){const d=el('div','datum');d.append(el('small','',name),el('strong','',value));return d}
function block(h,p){const d=el('div','note-block');d.append(el('h3','',h),el('p','',p));return d;}
function update(s){
 scene=s;const o=s.conditions;
 $('where').textContent=select.selectedOptions[0].textContent;
 $('time').textContent='Day '+s.day+' · '+String(Math.floor(s.minute/60)).padStart(2,'0')+':'+String(s.minute%60).padStart(2,'0')+' · '+title(s.period);
 $('patch-title').textContent=title(s.habitat)+' · '+title(s.patch);
 const items=[datum('Season',title(s.season)),datum('Air at patch',o.temperature_c.toFixed(1)+' °C'),datum('Light proxy',pct(o.relative_light)),datum('Weather',o.rain_mm>0?'Rain':'No rain')];
 if(s.surface==='water')items.push(datum('Water clarity',pct(o.clarity)));
 else items.push(datum('Moisture proxy',pct(o.relative_moisture)));
 $('conditions').replaceChildren(...items);
 const forms=$('forms');forms.replaceChildren();
 if(!s.forms.length)forms.append(el('p','empty','No form is identifiable in this close look. Life may still be present.'));
 for(const v of s.forms){const card=el('div','form-card'),p=el('div'),a=el('a','',(labels[v.species]||title(v.species))+' · '+v.id);
  a.href='./naturalist.html?species='+encodeURIComponent(v.species)+'&id='+encodeURIComponent(v.id);
  if(CloseArt.paths[sprite(v)]){const im=el('img');im.alt='';im.src=CloseArt.paths[sprite(v)];card.append(im);}
  p.append(a,el('span','',title(v.stage)+' · '+title(v.zone)));if(v.cue)p.append(el('span','cue',v.cue));
  card.append(p);forms.append(card);
 }
 $('development').replaceChildren();if(s.developments.length){
  const d=block('Recorded development','Latest daily ecological record (not a witnessed emergence):');
  for(const v of s.developments)d.append(el('p','',title(v.species)+' · '+v.id+' · '+title(v.stage||v.kind)));
  $('development').append(d);
 }
 const ground=$('ground');ground.replaceChildren();
 if(s.surface==='earth')ground.append(block('The soil beneath','Mixed litter in this habitat: '+s.litter_mass.toFixed(3)+' model mass units. '+(s.deadwood.length?s.deadwood.length+' local deadwood record(s).':'No local deadwood is identified in this view.')));
 else ground.append(block('Beneath the surface','Submerged forms are only shown when the patch detection proxy allows them. Ripples are illustrative; clarity is modeled.'));
 $('status').textContent='World tick '+s.tick+' · '+(failed?'Some painted layers unavailable. ':'')+'Read-only patch view.';
 if(still.checked)render(0);
}
function render(t){if(scene)CloseArt.draw(ctx,scene,assets,still.checked?0:t)}
function loop(t){render(t);raf=requestAnimationFrame(loop)}
function motion(){cancelAnimationFrame(raf);if(still.checked)render(0);else raf=requestAnimationFrame(loop)}
async function refresh(){
 const seq=++request,site=select.value;
 try{const r=await fetch('/api/close?site='+encodeURIComponent(site),{cache:'no-store'});if(!r.ok)throw Error('Unavailable');const s=await r.json();if(seq===request)update(s);}
 catch(e){if(seq===request)$('status').textContent='Patch unavailable. '+(scene?'Previous view held, not current.':'Try again shortly.')}
}
for(const [k,path] of Object.entries(CloseArt.paths)){const im=new Image();im.onload=()=>{assets[k]=im;if(still.checked)render(0)};im.onerror=()=>{failed++;if(scene)$('status').textContent='World tick '+scene.tick+' · Some painted layers unavailable.'};im.src=path;}
select.addEventListener('change',()=>{history.replaceState(null,'','./close.html?site='+encodeURIComponent(select.value));$('status').textContent='Changing patch…';refresh()});
still.addEventListener('change',motion);motion();refresh();setInterval(refresh,5000);
