(()=>{
'use strict';
const $=id=>document.getElementById(id),c=$('terrain'),g=c.getContext('2d'),N=960,M=30,S=(N-2*M)/480,TAU=Math.PI*2;
let map,marks=[],point=[240,390],survey,serial=0,ac,master,channels=[],want=false,base=null,selectedSite=null;
const X=x=>M+x*S,Y=y=>N-M-y*S,unproject=(x,y)=>[(x-M)/S,(N-M-y)/S];
const colors={woodland:['#9cae75','#688951','#47734d'],meadow:['#e1d59b','#b2c887','#8eaa6f'],garden:['#e5cb94','#cba76b','#b18c58'],wetland:['#b6c8a5','#87b6a5','#6ca0a0'],pond:['#b8d6cc','#77b2b7','#57929f']};
const names={'woodland:canopy':'Oak canopy','woodland:glade':'Sky clearing','woodland:deadwood':'Deadwood pocket','woodland:edge':'Woodland edge','meadow:dry_rise':'Hill overlook','meadow:flower_bank':'Flower bank','meadow:hollow':'Meadow hollow','meadow:edge':'Meadow edge','garden:bed_a':'Garden bed A','garden:bed_b':'Garden bed B','garden:compost':'Compost','garden:edge':'Garden edge','wetland:sedge_bank':'Sedge bank','wetland:mudflat':'Mudflat','wetland:edge':'Wetland boardwalk','wetland:shallow_pool':'Shallow pool','pond:shore':'Pond bank','pond:shallows':'Pond shallows','pond:open_water':'Open water','pond:deep_water':'Deep water','home:cottage':'Cottage','home:workshop':'Workshop','home:greenhouse':'Greenhouse','home:shed':'Shed'};
const marginalia=new Map(),plateReady=Promise.all(['fern','dragonfly'].map(name=>new Promise(resolve=>{
 const img=new Image();img.onload=()=>{marginalia.set(name,img);resolve()};img.onerror=()=>resolve();img.src='./species-plates/'+name+'-study.webp';
})));
const landscapeSites=new Set(['meadow:dry_rise','woodland:edge','pond:shore','wetland:edge','home:greenhouse','home:cottage','home:workshop','woodland:glade']);
const labels={woodland:'Woodland',meadow:'Meadow',garden:'Garden',wetland:'Wetland',pond:'Pond'};
function rng(seed){return()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296}}
function ellipse(q,x,y,rx,ry,color,angle=0){q.beginPath();q.ellipse(x,y,rx,ry,angle,0,TAU);q.fillStyle=color;q.fill();}
function line(q,x,y,xx,yy,col,width=1){q.strokeStyle=col;q.lineWidth=width;q.lineCap='round';q.beginPath();q.moveTo(x,y);q.lineTo(xx,yy);q.stroke();}
function rect(q,x,y,w,h,color){q.fillStyle=color;q.fillRect(x,y,w,h)}
function pathDistance(x,y,a,b){let dx=b[0]-a[0],dy=b[1]-a[1],d=dx*dx+dy*dy,t=d?Math.max(0,Math.min(1,((x-a[0])*dx+(y-a[1])*dy)/d)):0;return Math.hypot(x-a[0]-t*dx,y-a[1]-t*dy);}
function sprite(q,kind,x,y,k,seed){
 const img=LandscapeArt.cel('spring',kind,seed),w=k*img.width/img.height;
 q.save();q.globalAlpha=.88;ellipse(q,x,y,k*.22,Math.max(1,k*.045),'rgba(46,73,43,.17)');q.translate(x,y);if(seed%2)q.scale(-1,1);q.drawImage(img,-w/2,-k,w,k);q.restore();
}
function building(q,site){
 const k={cottage:43,workshop:36,greenhouse:27,shed:19}[site.structure]||25;
 const x=X(site.x),y=Y(site.y),scale=k/400,im=LandscapeArt.buildingCel(site.structure);
 ellipse(q,x,y+1,k*.68,k*.15,'rgba(81,72,42,.24)');
 q.drawImage(im,x-k*.5-72*scale,y-600*scale,im.width*scale,im.height*scale);
}
function inkLabel(q,str,x,y,size=19,align='left'){
 q.save();q.font=`italic ${size}px Georgia,serif`;q.textAlign=align;q.textBaseline='alphabetic';q.lineJoin='round';q.lineWidth=4.5;q.strokeStyle='rgba(249,240,212,.92)';q.strokeText(str,x,y);q.fillStyle='#37513d';q.fillText(str,x,y);q.restore();
}
// Reuse the notebook's natural-history studies as marginal illustrations,
// not as extra geographic marks. Feather paper edges into the atlas paper.
function marginStudy(q,name,label,x,y,w,h){
 const im=marginalia.get(name);if(!im)return;
 const sm=document.createElement('canvas');sm.width=w;sm.height=h;const a=sm.getContext('2d'),scale=Math.min(w/im.naturalWidth,h/im.naturalHeight),iw=im.naturalWidth*scale,ih=im.naturalHeight*scale;
 a.drawImage(im,(w-iw)/2,(h-ih)/2,iw,ih);a.globalCompositeOperation='destination-in';const mask=a.createRadialGradient(w*.5,h*.5,Math.min(w,h)*.34,w*.5,h*.5,Math.max(w,h)*.63);mask.addColorStop(0,'#fff');mask.addColorStop(1,'rgba(255,255,255,0)');rect(a,0,0,w,h,mask);
 q.save();q.globalCompositeOperation='multiply';q.globalAlpha=.80;q.drawImage(sm,x,y);q.restore();q.font='italic 17px Georgia,serif';q.textAlign='center';q.fillStyle='#667352';q.fillText(label,x+w/2,y+h+16);q.textAlign='left';
}
function compass(q,x,y){
 q.save();q.translate(x,y);q.strokeStyle='#7e8c69';q.lineWidth=1;q.beginPath();q.arc(0,0,49,0,TAU);q.stroke();
 q.beginPath();q.arc(0,0,43,0,TAU);q.stroke();
 for(let i=0;i<8;i++){q.save();q.rotate(i*TAU/8);q.beginPath();q.moveTo(0,-(i%2?28:46));q.lineTo(-7,0);q.lineTo(0,6);q.lineTo(7,0);q.closePath();q.fillStyle=i%2?'#c5b88a':i===0?'#41634f':'#a79b72';q.fill();q.strokeStyle='#6b8065';q.stroke();q.restore();}
 q.font='17px Georgia,serif';q.textAlign='center';q.fillStyle='#3d5a42';q.fillText('N',0,-60);q.fillText('S',0,70);q.fillText('W',-65,6);q.fillText('E',65,6);q.restore();
}
function bake(){
 if(!map)return;
 base=document.createElement('canvas');base.width=base.height=N;const q=base.getContext('2d'),r=rng(4931);
 const paper=q.createRadialGradient(N*.43,N*.39,30,N*.49,N*.48,N*.73);paper.addColorStop(0,'#fcf4de');paper.addColorStop(.70,'#f1e5c8');paper.addColorStop(1,'#ded0ad');rect(q,0,0,N,N,paper);
 for(let i=0;i<12500;i++){const x=r()*N,y=r()*N;ellipse(q,x,y,.25+r()*.65,.25+r()*.40,i%3?'rgba(107,92,56,.05)':'rgba(255,255,235,.27)');}
 q.strokeStyle='#a59d7a';q.lineWidth=1;q.strokeRect(13,13,N-26,N-26);q.strokeStyle='#c4b48b';q.strokeRect(18,18,N-36,N-36);
 const sites=Object.fromEntries(map.sites.map(s=>[s.id,s])),trails=map.trails.map(t=>[t,sites[t.start],sites[t.end]]).filter(v=>v[1]&&v[2]);
 const routes=trails.map(([,a,b])=>[[X(a.x),Y(a.y)],[X(b.x),Y(b.y)]]);
 const structures=map.sites.filter(s=>s.structure);
 const clear=(x,y,k)=>routes.every(([a,b])=>pathDistance(x,y,a,b)>k*.29+7&&pathDistance(x,y-k*.54,a,b)>k*.16+5)&&structures.every(s=>Math.hypot(X(s.x)-x,Y(s.y)-y)>k*.58+16);
 // Exact, equal-area modeled habitat boundaries; watercolor washes inside the
 // rectangles are graphical symbols rather than additional land or individuals.
 for(const [h,[wx,wy]] of Object.entries(map.habitats)){
  const x=X(wx),y=Y(wy+map.cell_m),w=map.cell_m*S,pal=colors[h],rr=rng(883+h.length*401);
  q.save();q.beginPath();q.rect(x,y,w,w);q.clip();
  const grad=q.createLinearGradient(x,y,x+w,y+w);grad.addColorStop(0,pal[0]);grad.addColorStop(.55,pal[1]);grad.addColorStop(1,pal[2]);rect(q,x,y,w,w,grad);
  for(let i=0;i<45;i++){const xx=x+rr()*w,yy=y+rr()*w,k=14+rr()*78;q.save();q.translate(xx,yy);q.scale(k,k*(.25+rr()*.38));
   const gr=q.createRadialGradient(0,0,0,0,0,1);gr.addColorStop(0,i%3===0?'rgba(251,231,157,.18)':i%3===1?'rgba(19,83,72,.14)':'rgba(241,242,189,.20)');gr.addColorStop(1,'rgba(255,247,208,0)');rect(q,-1,-1,2,2,gr);q.restore();}
  for(let i=0;i<530;i++){const xx=x+rr()*w,yy=y+rr()*w;ellipse(q,xx,yy,.6+rr()*2,.3+rr()*.65,i%2?'rgba(44,71,49,.10)':'rgba(255,240,179,.23)',rr()*.6);}
  // Kinds of ground rendered as a naturalist's miniature symbols. The art is
  // deliberately not a census or a claim about the exact location of a plant.
  if(h==='pond'||h==='wetland'){
   for(let i=0;i<118;i++){const xx=x+rr()*w,yy=y+rr()*w,len=6+rr()*34;
    q.beginPath();q.moveTo(xx,yy);q.quadraticCurveTo(xx+len*.48,yy-2,xx+len,yy);q.strokeStyle=i%3===0?'rgba(244,251,223,.47)':'rgba(45,101,112,.16)';q.lineWidth=i%5===0?1.7:.8;q.stroke();}
  }
  const glyphs=[];
  if(h==='woodland'){
   for(let i=0;i<150&&glyphs.length<33;i++){const xx=x+15+rr()*(w-30),yy=y+51+rr()*(w-57),k=34+rr()*31;if(clear(xx,yy,k)&&glyphs.every(v=>Math.hypot(v[1]-xx,v[2]-yy)>14))glyphs.push(['oak',xx,yy,k,i+100]);}
   for(let i=0;i<18;i++){const xx=x+12+rr()*(w-24),yy=y+52+rr()*(w-58),k=14+rr()*16;if(clear(xx,yy,k))glyphs.push(['fern',xx,yy,k,300+i]);}
  }else if(h==='meadow'){
   for(let i=0;i<95&&glyphs.length<42;i++){const xx=x+12+rr()*(w-24),yy=y+49+rr()*(w-55),k=13+rr()*22;if(clear(xx,yy,k)&&glyphs.every(v=>Math.hypot(v[1]-xx,v[2]-yy)>8))glyphs.push([['grass','goldenrod','clover'][i%3],xx,yy,k,450+i]);}
  }else if(h==='garden'){
   for(let i=0;i<18;i++){const xx=x+18+rr()*(w-36),yy=y+52+rr()*(w-58),k=13+rr()*18;if(clear(xx,yy,k))glyphs.push([i%2?'clover':'grass',xx,yy,k,600+i]);}
   // Symbolic cultivated plots centered on the actual named bed sites.
   for(const id of ['garden:bed_a','garden:bed_b']){
    const s=sites[id];if(!s)continue;const xx=X(s.x),yy=Y(s.y)+25;
    q.save();q.translate(xx,yy);q.fillStyle='#a98556';q.strokeStyle='#786d45';q.lineWidth=1.2;q.beginPath();q.roundRect(-27,-8,54,34,3);q.fill();q.stroke();
    for(let i=0;i<4;i++){const v=-22+i*13;line(q,v,-2,v,20,'#d7b67d',1.5);for(let j=0;j<4;j++)ellipse(q,v+3,2+j*6,4,2,j%2?'#80964c':'#a4b352',-.45);}q.restore();
   }
  }else if(h==='wetland'){
   for(let i=0;i<43;i++){const xx=x+10+rr()*(w-20),yy=y+49+rr()*(w-55),k=13+rr()*24;if(clear(xx,yy,k))glyphs.push(['sedge',xx,yy,k,800+i]);}
  }else if(h==='pond'){
   for(let i=0;i<19;i++){const side=i%2?1:0,xx=x+(side?w-8:8)+(rr()-.5)*13,yy=y+53+rr()*(w-70),k=11+rr()*18;if(clear(xx,yy,k))glyphs.push(['sedge',xx,yy,k,1000+i]);}
  }
  glyphs.sort((a,b)=>a[2]-b[2]);for(const glyph of glyphs)sprite(q,...glyph);q.restore();
  q.strokeStyle='rgba(89,99,65,.55)';q.lineWidth=1.25;q.strokeRect(x+.5,y+.5,w-1,w-1);
 }
 // True 5 m terrain contours. API records are [level,x1,y1,x2,y2], not paired arrays.
 q.strokeStyle='rgba(69,90,59,.32)';q.lineWidth=1;q.beginPath();
 for(const row of map.contours||[]){const [z,x1,y1,x2,y2]=row;if([z,x1,y1,x2,y2].every(Number.isFinite)){q.moveTo(X(x1),Y(y1));q.lineTo(X(x2),Y(y2));}}
 q.stroke();
 // Mark the actual trail graph with a worn, cream-colored trail and timber boardwalk.
 for(const [t,a,b] of trails)line(q,X(a.x),Y(a.y),X(b.x),Y(b.y),'rgba(89,92,63,.65)',t.surface==='raised path'?9:8);
 for(const [t,a,b] of trails){
  const ax=X(a.x),ay=Y(a.y),bx=X(b.x),by=Y(b.y),dx=bx-ax,dy=by-ay,l=Math.hypot(dx,dy);
  line(q,ax,ay,bx,by,t.surface==='raised path'?'#b79b6e':'#f1dfab',t.surface==='raised path'?6.5:5.5);
  if(t.surface==='raised path'&&l){for(let f=4;f<l;f+=7){const u=f/l,x=ax+dx*u,y=ay+dy*u;line(q,x-dy/l*3,y+dx/l*3,x+dy/l*3,y-dx/l*3,'#846e4f',.8);}}
 }
 // Named walkable points and actual structures are the only placed map landmarks.
 for(const s of map.sites.filter(s=>s.walkable&&!s.structure)){ellipse(q,X(s.x),Y(s.y),3,3,'#fff1cd');q.beginPath();q.arc(X(s.x),Y(s.y),3,0,TAU);q.strokeStyle='#617b50';q.lineWidth=1.2;q.stroke();}
 for(const s of structures)building(q,s);
 for(const [h,[x,y]] of Object.entries(map.habitats))inkLabel(q,labels[h],X(x)+14,Y(y+map.cell_m)+30,23);
 const labelPlacements={'woodland:glade':[9,-10],'meadow:dry_rise':[8,-10],'woodland:edge':[-9,-12,'right'],'pond:shore':[10,20],'wetland:edge':[-8,-12,'right'],'home:cottage':[-5,20,'right'],'home:workshop':[10,20],'home:greenhouse':[-4,-35,'right']};
 for(const [id,[dx,dy,align]] of Object.entries(labelPlacements)){const s=sites[id];if(s)inkLabel(q,names[id],X(s.x)+dx,Y(s.y)+dy,15,align||'left');}
 // The unmodeled paper is left paper, rather than invented geography.
 marginStudy(q,'fern','Woodland fern',78,390,164,208);marginStudy(q,'dragonfly','Dragonfly',688,401,203,163);compass(q,804,680);
 const lx=65,ly=688;q.font='18px Georgia,serif';q.fillStyle='#4b6045';
 line(q,lx,ly,lx+36,ly,'#8b8660',8);line(q,lx,ly,lx+36,ly,'#f1dfab',5);q.fillText('Trail',lx+48,ly+6);
 line(q,lx,ly+34,lx+36,ly+34,'#a68b62',7);for(let j=4;j<34;j+=7)line(q,lx+j,ly+30,lx+j,ly+38,'#776547');q.fillText('Raised path',lx+48,ly+40);
 line(q,lx,ly+68,lx+36,ly+68,'#718567',1.5);q.fillText('5 m contour',lx+48,ly+74);
 const sx=65,sy=N-62;line(q,sx,sy,sx+50*S,sy,'#486047',2.2);line(q,sx,sy-5,sx,sy+5,'#486047',1.6);line(q,sx+50*S,sy-5,sx+50*S,sy+5,'#486047',1.6);q.font='17px Georgia,serif';q.fillStyle='#486047';q.fillText('50 m',sx,sy-12);
}
function render(){
 if(!map)return;if(!base)bake();g.drawImage(base,0,0);
 for(const m of marks){if(!Number.isFinite(m.x)||!Number.isFinite(m.y))continue;ellipse(g,X(m.x),Y(m.y),5,5,'#ad6b47');inkLabel(g,m.title,X(m.x)+9,Y(m.y)-9,16);}
 const x=X(point[0]),y=Y(point[1]);ellipse(g,x,y,12,12,'rgba(255,245,197,.70)');ellipse(g,x,y,7,7,'#fffcdf');g.beginPath();g.arc(x,y,7,0,TAU);g.strokeStyle='#375f4b';g.lineWidth=2.7;g.stroke();g.beginPath();g.arc(x,y,12,0,TAU);g.strokeStyle='#42644e';g.lineWidth=1;g.stroke();
}
function valid(x,y){return map&&Object.values(map.habitats).some(([a,b])=>x>=a&&x<a+map.cell_m&&y>=b&&y<b+map.cell_m)}
function selectPoint(x,y){selectedSite=map?.sites.find(s=>Math.abs(s.x-x)<.1&&Math.abs(s.y-y)<.1)||null;$('place-picker').value=selectedSite?.id||'';const link=$('view-link');link.hidden=!selectedSite||!landscapeSites.has(selectedSite.id);if(!link.hidden){link.href='./world.html?site='+encodeURIComponent(selectedSite.id);link.textContent='Open '+names[selectedSite.id];}}
async function move(x,y){
 if(!valid(x,y))return;point=[x,y];selectPoint(x,y);render();let n=++serial;
 try{let r=await fetch(`/api/explore?x=${x}&y=${y}`,{cache:'no-store'});if(!r.ok)throw Error();let d=await r.json();if(n!==serial)return;survey=d;$('place').textContent=selectedSite?names[selectedSite.id]:d.habitat.replace('_',' ');$('weather').textContent=`${d.elevation_m} m · ${d.temperature_c} °C · ${d.light} · ${d.rain?'rain':'dry'}`;$('detail').textContent=`${d.ground} ground · ${d.heard.length} nearby singing birds · ${Object.entries(d.conspicuous_local_species).map(([k,v])=>v+' '+k.replaceAll('_',' ')).join(', ')||'No conspicuous local forms resolved'}`;audioUpdate()}catch{if(n===serial){survey=null;$('weather').textContent='Observation unavailable';audioUpdate()}}
}
c.addEventListener('pointerdown',e=>{if(!map)return;const b=c.getBoundingClientRect(),px=(e.clientX-b.left)*N/b.width,py=(e.clientY-b.top)*N/b.height;const [x,y]=unproject(px,py);const near=map.sites.filter(s=>s.walkable).map(s=>[s,Math.hypot(X(s.x)-px,Y(s.y)-py)]).sort((a,b)=>a[1]-b[1])[0];if(near&&near[1]<=12)move(near[0].x,near[0].y);else move(Math.round(x),Math.round(y));});
c.addEventListener('keydown',e=>{let d={ArrowLeft:[-5,0],ArrowRight:[5,0],ArrowUp:[0,5],ArrowDown:[0,-5]}[e.key];if(d){e.preventDefault();move(point[0]+d[0],point[1]+d[1])}});
function makePicker(){
 const picker=$('place-picker');
 for(const h of Object.keys(map.habitats)){const group=document.createElement('optgroup');group.label=labels[h];for(const s of map.sites.filter(s=>s.habitat===h&&s.walkable)){const option=document.createElement('option');option.value=s.id;option.textContent=names[s.id]||s.id;group.append(option);}picker.append(group);}
 picker.addEventListener('change',()=>{const s=map.sites.find(s=>s.id===picker.value&&s.walkable);if(s)move(s.x,s.y);});
}
function audioUpdate(){if(!ac)return;let d=survey?.sound;for(let i=0;i<channels.length;i++){let v=want&&!document.hidden&&d?[Math.min(.1,d.rain*.025),Math.min(.045,d.insects*.003),Math.min(.06,d.frogs*.012),Math.min(.05,d.water_flow*.08),Math.min(.045,(survey.heard?.length||0)*.01)][i]:0;channels[i].gain.setTargetAtTime(v,ac.currentTime,.15)}}$('sound').onclick=async()=>{try{if(!ac){ac=new AudioContext();master=ac.createGain();master.gain.value=.5;master.connect(ac.destination);for(let i=0;i<5;i++){let buffer=ac.createBuffer(1,ac.sampleRate*8,ac.sampleRate),a=buffer.getChannelData(0),lo=0;for(let j=0;j<a.length;j++){let t=j/ac.sampleRate,n=Math.random()*2-1;lo=.96*lo+.04*n;a[j]=i===0?n*.3+lo:i===1?Math.sin(t*2*Math.PI*2700)*Math.pow(Math.max(0,Math.sin(t*19)),8)*.3:i===2?Math.sin(t*2*Math.PI*410)*Math.pow(Math.max(0,Math.sin(t*3.1)),8)*.5:i===3?lo*2:Math.sin(2*Math.PI*(1100*t+30*Math.sin(t*10)))*Math.pow(Math.max(0,Math.sin(t*2.7)),24)*.3}let src=ac.createBufferSource(),gain=ac.createGain();src.buffer=buffer;src.loop=true;gain.gain.value=0;src.connect(gain).connect(master);src.start();channels.push(gain)}}await ac.resume();want=!want;$('sound').textContent=want?'Sound on':'Sound off';$('sound').setAttribute('aria-pressed',String(want));audioUpdate()}catch{$('sound').disabled=true}};document.addEventListener('visibilitychange',audioUpdate);window.addEventListener('pagehide',()=>{want=false;audioUpdate()});$('quiet').onclick=()=>{let v=document.body.classList.toggle('quiet');$('quiet').textContent=v?'Restore interface':'Quiet map';$('quiet').setAttribute('aria-pressed',String(v))};
(async()=>{try{let r=await fetch('/api/map');if(!r.ok)throw Error();map=await r.json();makePicker();let m=await fetch('/api/map/markers');if(m.ok){marks=await m.json();$('markers').replaceChildren(...marks.map(x=>{let li=document.createElement('li');li.textContent=x.title;return li}));$('shared-marks').hidden=!marks.length}bake();render();move(...point);Promise.all([LandscapeArt.ready,plateReady]).then(()=>{bake();render()});setInterval(()=>{if(!document.hidden)move(...point)},10000)}catch(e){console.error('Map unavailable',e);$('weather').textContent='Map unavailable'}})();})();
