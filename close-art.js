/* Pure painter. Scene coordinates are representative, not organism measurements. */
(function(g){
'use strict';
const ROOT='./close-art/', names=['floor','bank','meadow','trunk','leaf','seedling','fungus','worm','deadwood','mouse','pondweed','frog','snail','dragonfly','nymph','sedge'];
const paths=Object.fromEntries(names.map(n=>[n,ROOT+n+'.webp']));
for(const n of ['fern','grass','clover','goldenrod'])paths[n]='./landscape-art/'+n+'-story.webp';
for(const n of ['spring','summer','autumn','winter'])paths['oak-'+n]='./landscape-art/oak-story-'+(['spring','summer'].includes(n)?'tall':n)+'.webp';
const hash=(x)=>{let h=2166136261;for(const c of String(x))h=Math.imul(h^c.charCodeAt(0),16777619);h^=h>>>16;h=Math.imul(h,0x7feb352d);h^=h>>>15;h=Math.imul(h,0x846ca68b);h^=h>>>16;return (h>>>0)/4294967296};
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
const point=(o,water)=>{let r=hash(o.id+'x'),q=hash(o.id+'y');
 if(o.zone==='water')return [90+r*1100,210+q*310];
 if(o.zone==='air')return [180+r*930,100+q*230];
 return [75+r*1130,water?620+q*150:300+q*455];};
const key=o=>({oak:o.stage==='adult'?'tree':'seedling',oyster_fungus:'fungus',earthworm:'worm',field_mouse:'mouse',bluestem:'grass',dragonfly:o.stage==='aquatic_nymph'?'nymph':'dragonfly'})[o.species]||o.species;
function sprite(c,im,x,y,w,angle=0,alpha=1,shadow=true,flatten=1){
 if(!im||!im.width||!im.height)return;
 const h=w*im.height/im.width;
 c.save();c.translate(x,y);c.scale(1,flatten);c.rotate(angle);c.globalAlpha=alpha;c.filter="saturate(1.20) contrast(1.04)";
 if(shadow){c.shadowColor='rgba(32,25,14,.34)';c.shadowBlur=7;c.shadowOffsetY=4;}
 c.drawImage(im,-w/2,-h,w,h);
 c.restore();
}
function draw(c,s,A,t=0){
 const W=1280,H=800,water=s.surface==='water',o=s.conditions,night=s.period==='night',twilight=['dawn','dusk'].includes(s.period);
 c.clearRect(0,0,W,H);c.fillStyle=water?'#397d91':'#7e654d';c.fillRect(0,0,W,H);
 const garden=s.site.startsWith('garden:'),open=garden||s.site.startsWith('meadow:');
 const bg=A[water?'bank':open?'meadow':'floor'];
 if(bg&&bg.width){
  c.save();
  const zoom=1+hash(s.site)*.17;
  if(hash('aspect'+s.site)>.5){c.translate(W,0);c.scale(-1,1)}
  c.filter=garden?'hue-rotate(18deg) brightness(.87)':o.rain_mm>0?'saturate(.75) brightness(.75)':'saturate(.94)';
  c.drawImage(bg,-(zoom-1)*W*hash('crop'+s.site),-(zoom-1)*H*.56,W*zoom,H*zoom);c.restore();
 }
 // Reflect actual moisture; the painted backdrop is always a generic surface.
 c.fillStyle=water?'rgba(87,83,41,'+(1-clamp(o.clarity))*.34+')':'rgba(44,51,34,'+clamp((o.relative_moisture-.3)*.24,0,.24)+')';c.fillRect(0,0,W,H);
 // A painter's reflected sky and scattered light pools, not observations of new organisms.
 if(!night&&!twilight&&o.rain_mm<=0){
  const brightness=clamp(o.relative_light)*.27;c.save();c.globalCompositeOperation='screen';
  for(let i=0;i<7;i++){const x=hash(s.site+'glowx'+i)*W,y=hash('glowy'+i)*(water?540:700),r=110+hash('glowr'+i)*230;
   const light=c.createRadialGradient(x,y,1,x,y,r);light.addColorStop(0,water?`rgba(82,207,195,${brightness*.73})`:`rgba(255,218,130,${brightness})`);light.addColorStop(1,'rgba(255,218,130,0)');c.fillStyle=light;c.fillRect(x-r,y-r,r*2,r*2);}
  c.restore();
 }
 // Fixed visual substrate, limited by habitat-level litter (not a leaf census).
 if(!water&&s.litter_mass>0){
  const n=Math.min(open?7:18,Math.max(1,Math.round(5+s.litter_mass*6)));
  for(let i=0;i<n;i++){
   const x=35+hash(s.site+'leaf'+i)*1210,y=290+hash(i+'leafy'+s.site)*510;
   sprite(c,A.leaf,x,y,29+hash(i+'size')*65+(y-280)*.10,(hash(i+'angle')-.5)*2.8,.84,true,.62);
  }
 }
 if(!water){
  for(let i=0;i<Math.min(s.deadwood.length,4);i++){const d=s.deadwood[i];sprite(c,A.deadwood,180+hash(d.id+'dw')*910,420+hash(d.id+'dy')*320,190+clamp(d.mass,0,2)*65,-.18+hash(d.id)*.4,.95)}
 }
 const records=s.forms.filter(v=>v.zone!=='tree').map(v=>({o:v,p:point(v,water)})).sort((a,b)=>a.p[1]-b.p[1]);
 // Submerged forms are confined to the painted water and depth-tinted.
 if(water){
  c.save();c.beginPath();c.moveTo(0,0);c.lineTo(W,0);c.lineTo(W,590);c.quadraticCurveTo(640,690,0,490);c.closePath();c.clip();
  for(const {o:v,p:[x,y]} of records.filter(r=>r.o.zone==='water')){
   const k=key(v),w=k==='pondweed'?175+y*.16:k==='nymph'?92:112;sprite(c,A[k],x,y,w,(hash(v.id+'a')-.5)*.35,.45+clamp(o.clarity)*.37,false);
  }
  c.fillStyle='rgba(70,115,111,'+(.17+(1-clamp(o.clarity))*.24)+')';c.fillRect(0,0,W,H);c.restore();
 }
 // Some mature oak canopy is visible at the margin, rather than a miniature tree on the ground.
 if(!water&&s.forms.some(v=>v.zone==='tree')){
  const im=A.trunk;
  if(im&&im.width){const h=540,w=h*im.width/im.height;c.drawImage(im,-160,-94,w,h);}
 }
 const counts={};
 for(const {o:v,p:[x,y]} of records.filter(r=>r.o.zone!=='water')){
  const k=key(v);if(!A[k])continue;counts[k]=(counts[k]||0)+1;
  // A representative sample of forms keeps a crowded population from becoming a collage.
  if(counts[k]>5)continue;
  const widths={seedling:125,fern:205,grass:160,clover:120,goldenrod:150,sedge:200,fungus:155,worm:115,mouse:150,frog:150,dragonfly:135};
  let w=(widths[k]||120)*(1.04+0.30*hash(v.id+'scale'))*(.82+y/1900);
  let bob=v.zone==='air'&&t?Math.sin(t*.0015+hash(v.id)*7)*9:0;
  let yy=y+bob;
  if(k==='fungus'&&!water){yy=315+hash(v.id+'mushroom')*100; /* representative forms beside the painted woody substrate */}
  sprite(c,A[k],k==='fungus'&&!water?990+hash(v.id+'fungusx')*140:x,yy,w,(hash(v.id+'a')-.5)*(v.zone==='air'?.6:.17),.97,v.zone!=='air');
 }
 if(water){
  const rain=o.rain_mm>0;c.save();c.lineWidth=1.3;
  for(let i=0;i<(rain?35:8);i++){
   const x=hash('ripx'+i)*W,y=45+hash('ripy'+i)*490,ph=(hash('ripp'+i)+(t? t/(rain?1800:6000):0))%1;
   c.globalAlpha=(1-ph)*(rain?.32:.23);c.strokeStyle='#e7ffdd';
   c.beginPath();c.ellipse(x,y,5+ph*(rain?39:65),2+ph*11,0,0,Math.PI*2);c.stroke();
  }c.restore();
 }
 // Sky light is applied over all layers. Dawn twilight and moonlight remain legible, not false detections.
 if(!night&&!twilight){c.fillStyle='rgba(33,53,37,'+clamp((.55-o.relative_light)*.18,0,.10)+')';c.fillRect(0,0,W,H);}
 if(twilight){c.fillStyle=s.period==='dawn'?'rgba(252,176,111,.23)':'rgba(183,108,155,.23)';c.fillRect(0,0,W,H);c.fillStyle='rgba(43,43,99,.23)';c.fillRect(0,0,W,H);}
 if(night){const moon=o.moon_altitude>0?o.moon_illuminated:0;c.fillStyle='rgba(18,25,68,'+(.84-clamp(moon)*.21)+')';c.fillRect(0,0,W,H);}
 if(s.period==='dawn'&&o.relative_moisture>.6){const haze=c.createLinearGradient(0,0,0,430);haze.addColorStop(0,'rgba(220,220,199,.20)');haze.addColorStop(1,'rgba(220,220,199,0)');c.fillStyle=haze;c.fillRect(0,0,W,H);}
 if(o.rain_mm>0){c.fillStyle='rgba(68,86,91,.12)';c.fillRect(0,0,W,H);c.save();c.strokeStyle='rgba(216,229,225,.22)';c.lineWidth=1;
  for(let i=0;i<85;i++){const x=hash('rainx'+i)*W,y=(hash('rainy'+i)*H+(t?t*.23:0))%H;c.beginPath();c.moveTo(x,y);c.lineTo(x-5,y+27);c.stroke()}c.restore();
 }
 // Edge lighting, not a measured fog layer.
 const vignette=c.createRadialGradient(640,385,230,640,385,780);vignette.addColorStop(0,'rgba(15,20,15,0)');vignette.addColorStop(1,night?'rgba(7,12,21,.48)':'rgba(37,36,65,.24)');c.fillStyle=vignette;c.fillRect(0,0,W,H);
}
g.CloseArt={paths,draw};if(typeof module!=='undefined')module.exports=g.CloseArt;
})(typeof globalThis==='undefined'?this:globalThis);
