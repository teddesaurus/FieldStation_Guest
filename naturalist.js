'use strict';
const root=document.getElementById('content'),statusLine=document.getElementById('status');
const pretty=v=>String(v??'unknown').replaceAll('_',' ');
const node=(t,text,cls)=>{const n=document.createElement(t);if(text!==undefined)n.textContent=text;if(cls)n.className=cls;return n};
const q=new URLSearchParams(location.search),key=q.get('species'),selected=q.get('id');
const href=(sp,id)=>'./naturalist.html?species='+encodeURIComponent(sp)+(id==null?'':'&id='+encodeURIComponent(id));
function link(sp,id,text){let a=node('a',text);a.href=href(sp,id);return a}
// Illustrations are representative reference art, never specimen photographs or census evidence.
function plate(sp,lazy=false){
 const i=node('img',undefined,'plate');
 i.alt='Watercolor reference study of '+sp.title;i.decoding='async';i.width=sp.key==='oak'?1041:512;i.height=sp.key==='oak'?1380:512;if(lazy)i.loading='lazy';
 const original='./species-plates/'+sp.key+'.svg';
 i.addEventListener('error',()=>{i.alt='Ink-and-wash reference study of '+sp.title;i.src=original},{once:true});
 i.src='./species-plates/'+sp.key+'-study.webp';return i
}
function plateFigure(sp){
 const fig=node('figure',undefined,'plate-figure');
 fig.append(plate(sp),node('figcaption',sp.key==='oak'?'Representative study · leaf, acorn, bark and crown · not to scale':'Representative natural-history study · not to scale'));
 return fig
}
function tick(t){if(t==null)return 'Unknown';const m=360+t*15;return 'Day '+(Math.floor(m/1440)+1)+' · '+String(Math.floor(m%1440/60)).padStart(2,'0')+':'+String(m%60).padStart(2,'0')}
function catalog(d){
 const input=node('input',undefined,'search');input.type='search';input.placeholder='Find a modeled group…';input.setAttribute('aria-label','Search modeled groups');
 const habitat=node('select',undefined,'filter'),guild=node('select',undefined,'filter');
 habitat.setAttribute('aria-label','Filter by suitable habitat');guild.setAttribute('aria-label','Filter by ecological group');
 function options(select,all,values){for(const [value,label] of [['',all],...values.map(v=>[v,pretty(v)])]){const opt=node('option',label);opt.value=value;select.append(opt)}}
 options(habitat,'All suitable habitats',[...new Set(d.catalog.flatMap(s=>s.habitats))].sort());
 options(guild,'All ecological groups',[...new Set(d.catalog.map(s=>s.guild))].sort());
 const controls=node('div',undefined,'catalog-controls'),count=node('p',undefined,'meta'),grid=node('div',undefined,'grid');count.setAttribute('role','status');controls.append(input,habitat,guild);root.append(controls,count,grid);
 function fill(){const search=input.value.toLowerCase().trim(),items=d.catalog.filter(s=>[s.title,s.taxon,s.guild].join(' ').toLowerCase().includes(search)&&(!habitat.value||s.habitats.includes(habitat.value))&&(!guild.value||s.guild===guild.value));
 count.textContent=items.length+' of '+d.catalog.length+' modeled groups';
 grid.replaceChildren(...items.map(s=>{let a=link(s.key,null);a.className='card';a.append(plate(s,true),node('h3',s.title),node('p',s.taxon,'taxon'),node('span',s.count+' currently living','tag'));return a}));
 if(!items.length)grid.append(node('p','No groups match these filters.','meta'))}
 input.addEventListener('input',fill);habitat.addEventListener('change',fill);guild.addEventListener('change',fill);fill()
}
function habitatStudy(s,p){
 const wrap=node('section',undefined,'habitat-study');wrap.append(node('h3','Where they live'));
 const counts=new Map();for(const o of p.current)counts.set(o.habitat,(counts.get(o.habitat)||0)+1);
 const habitats=[...new Set([...s.habitats,...counts.keys()])],max=Math.max(1,...counts.values());
 for(const h of habitats){const n=counts.get(h)||0,row=node('div',undefined,'habitat-row'),label=node('span',pretty(h)),track=node('div',undefined,'habitat-track'),bar=node('div',undefined,'habitat-bar');
 bar.style.width=(n/max*100)+'%';track.setAttribute('aria-hidden','true');track.append(bar);row.append(label,track,node('strong',String(n)));wrap.append(row)}
 wrap.append(node('p','Living individuals by recorded habitat at this tick; empty rows are suitable habitats with none recorded. Not a map of exact individual positions.','meta'));
 return wrap
}
function chart(series){const wrap=node('div');if(!series.length)return node('p','No stored observations yet.');const ns='http://www.w3.org/2000/svg',svg=document.createElementNS(ns,'svg');svg.setAttribute('viewBox','0 0 340 135');svg.setAttribute('class','chart');svg.setAttribute('role','img');svg.setAttribute('aria-label','Recorded population through time');const max=Math.max(1,...series.map(s=>s.count)),first=series[0].tick,last=series.at(-1).tick;const x=t=>28+(last===first?0:(t-first)/(last-first)*290),y=c=>108-c/max*86;function shape(t,a,txt){let n=document.createElementNS(ns,t);for(let [k,v] of Object.entries(a))n.setAttribute(k,v);if(txt!==undefined)n.textContent=txt;svg.append(n)}for(let c of [...new Set([0,Math.round(max/2),max])]){shape('line',{x1:28,x2:318,y1:y(c),y2:y(c),stroke:'#c9c4ab'});shape('text',{x:3,y:y(c)+4,fill:'#67694f','font-size':10},c)}shape('polyline',{points:series.map(s=>`${x(s.tick)},${y(s.count)}`).join(' '),fill:'none',stroke:'#5e7850','stroke-width':2});for(let s of series)shape('circle',{cx:x(s.tick),cy:y(s.count),r:2,fill:'#5e7850'});shape('text',{x:28,y:128,fill:'#67694f','font-size':10},'Day '+series[0].day);if(last!==first)shape('text',{x:318,y:128,'text-anchor':'end',fill:'#67694f','font-size':10},'Day '+series.at(-1).day);wrap.append(svg,node('p',`${series.length} stored observations · ${series.at(-1).count} living at latest sample`,'meta'));return wrap}
function record(s,r,known){const box=node('details',undefined,'record');box.id='record-'+r.id;box.open=String(r.id)===selected;const o=r.latest??{};box.append(node('summary',`#${r.id} · ${pretty(o.stage??'stage not recorded')} · ${r.status}`));box.append(node('p',`${o.habitat?pretty(o.habitat)+' / '+pretty(o.patch)+' · ':''}${o.age!=null?o.age+' world days old · ':''}Last observed: ${tick(r.last)}`));if(o.born_tick!=null)box.append(node('p','Birth or germination: '+tick(o.born_tick)));const lineage=node('p');lineage.append('Recorded parent: ');if(r.parent_id==null)lineage.append('not recorded');else if(known.has(r.parent_id))lineage.append(link(s.key,r.parent_id,'#'+r.parent_id));else lineage.append('#'+r.parent_id+' (outside the available record)');box.append(lineage);const kids=node('p');kids.append('Recorded offspring: ');if(!r.children.length)kids.append('none in this window');r.children.forEach((id,i)=>{if(i)kids.append(', ');kids.append(link(s.key,id,'#'+id))});box.append(kids);if(r.observations.length){let u=node('ul');for(let a of r.observations)u.append(node('li',`${tick(a.tick)} · ${pretty(a.stage)} · ${pretty(a.habitat)} / ${pretty(a.patch)}`));box.append(node('p','Observed changes','meta'),u)}if(r.events.length){let u=node('ul');for(let e of r.events)u.append(node('li',eventText(e)));box.append(node('p','Recorded events','meta'),u)}return box}
function eventText(e){return `${tick(e.tick)} · ${pretty(e.kind)}${e.id!=null?' #'+e.id:''}${e.stage?' → '+pretty(e.stage):''}${e.reason?' · '+pretty(e.reason):''}${e.habitat?' · '+pretty(e.habitat):''}`}
function pageTurns(catalog, index){
    const bar=node('nav',undefined,'page-turns');
    bar.setAttribute('aria-label','Turn notebook page');
    function turn(other, direction){
        if(!other){const blank=node('span',direction==='previous'?'First entry':'Last entry','page-end');return blank}
        const a=link(other.key,null);a.className='page-turn '+direction;
        a.setAttribute('rel',direction==='previous'?'prev':'next');
        a.append(node('span',direction==='previous'?'← Previous page':'Next page →','turn-label'),node('strong',other.title));return a;
    }
    const middle=node('div',undefined,'page-index');
    const indexLink=node('a','Notebook index');indexLink.href='./naturalist.html';
    middle.append(node('span',`Entry ${index+1} of ${catalog.length}`,'meta'),indexLink);
    bar.append(turn(catalog[index-1],'previous'),middle,turn(catalog[index+1],'next'));return bar;
}
function profile(d){let s=d.catalog.find(x=>x.key===key),p=d.profile;if(!s||!p)throw Error('Unknown species');document.title=s.title+' · Naturalist’s notebook';const spread=node('div',undefined,'spread'),left=node('article',undefined,'paper'),right=node('article',undefined,'paper');left.append(node('h2',s.title),node('p',s.taxon,'taxon taxonomy'),plateFigure(s),node('h3','Recognition & natural history'),node('p',s.natural));const modelNote=node('div',undefined,'note');modelNote.append(node('strong','In the simulation'),node('p',s.model));left.append(modelNote,node('h3','Modeled life stages'));for(let st of s.stages)left.append(node('span',pretty(st),'stage'));left.append(node('p','Habitats: '+s.habitats.map(pretty).join(' · '),'meta'));const counts=new Map();for(const o of p.current)counts.set(o.stage,(counts.get(o.stage)??0)+1);left.append(node('h3','Current stages'));if(!counts.size)left.append(node('p','No living individuals recorded.'));for(const [st,n] of counts)left.append(node('span',pretty(st)+' · '+n,'stage stage-current'));if(p.links.length){left.append(node('h3','Recorded fungal connections'));const u=node('ul');for(const l of p.links){const li=node('li');li.append(link(s.key,l.a,'#'+l.a),' ↔ ',link(s.key,l.b,'#'+l.b));u.append(li)}left.append(u)}right.append(node('p','FIELD RECORD / '+tick(d.tick),'eyebrow'),node('h2','In our landscape'));const stats=node('div',undefined,'stats');for(let [v,t] of [[s.count,'Living now'],[new Set(p.current.map(o=>o.habitat)).size,'Occupied habitats'],[p.records.length,'Known individuals']]){let a=node('div');a.append(node('strong',v),node('span',t,'meta'));stats.append(a)}right.append(stats,habitatStudy(s,p),node('h3','Population through time'),chart(p.series),node('p',`Recorded window: ${tick(p.first_tick)} to ${tick(p.last_tick)}. Daily snapshots and recorded events, not a continuous movement log.`,'meta'));const ev=node('div',undefined,'line');ev.append(node('h3','Chronicle'));if(!p.events.length)ev.append(node('p','No events recorded in this window.'));else{let list=node('ul',undefined,'events');for(let e of p.events.slice(0,15)){let li=node('li',eventText(e));if(e.id!=null){li.append(' · ',link(s.key,e.id,'record'))}list.append(li)}ev.append(list);if(p.events.length>15){let more=node('details');more.append(node('summary',`${p.events.length-15} earlier events`));let u=node('ul',undefined,'events');for(let e of p.events.slice(15))u.append(node('li',eventText(e)));more.append(u);ev.append(more)}}right.append(ev);const rec=node('div',undefined,'line');rec.append(node('h3','Individual life histories'));const known=new Set(p.records.map(r=>r.id));if(!p.records.length)rec.append(node('p','No individual records in this window.'));for(let r of p.records)rec.append(record(s,r,known));right.append(rec);spread.append(left,right);const index=d.catalog.indexOf(s);root.append(pageTurns(d.catalog,index),spread,pageTurns(d.catalog,index));if(selected){let el=document.getElementById('record-'+selected);if(el)el.scrollIntoView({block:'center'})}}
(async()=>{try{let r=await fetch('/api/naturalist'+(key?'?species='+encodeURIComponent(key):''));if(!r.ok)throw Error('Notebook unavailable ('+r.status+')');let d=await r.json();statusLine.textContent=tick(d.tick)+' · '+pretty(d.season)+' · '+d.catalog.length+' modeled groups';if(key)profile(d);else catalog(d);const b=node('button','Refresh field records');b.addEventListener('click',()=>location.reload());document.querySelector('footer').prepend(b,document.createElement('br'))}catch(e){statusLine.textContent=e.message}})();
