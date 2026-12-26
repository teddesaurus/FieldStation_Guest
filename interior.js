(()=>{'use strict';
const $=id=>document.getElementById(id),c=$('scene'),g=c.getContext('2d');
const W=1648,H=928,names={studio:'Living space',hearth:'By the hearth',kitchen:'Kitchen',bed:'Sleeping nook',table:'At the table',desk:'Writing desk',attic:'Attic'};
const crops={studio:[0,0,W,H],hearth:[555,75,755,665],kitchen:[0,65,570,625],bed:[1240,200,408,540],table:[555,420,780,508],desk:[0,385,535,543]};
const assets={};let data=null,ready=false,stamp=0,inFlight=false,lastVerified=0,visibilityEpoch=0;
const POLL_MS=5000, REQUEST_MS=3500, STALE_MS=8500;
const reduced=matchMedia('(prefers-reduced-motion: reduce)').matches;
const load=(key,url)=>new Promise((resolve,reject)=>{let im=new Image();im.onload=()=>{assets[key]=im;resolve()};im.onerror=reject;im.src='./interior-art/'+url});
const clamp=(v,a,b)=>Math.min(b,Math.max(a,v));
const on=id=>Boolean(data?.available&&data.items.some(o=>o.id===id&&o.room==='studio'&&o.on));
const box=(x,y,w,h,fill)=>{g.fillStyle=fill;g.fillRect(x,y,w,h)};
function glow(x,y,r,color){let a=g.createRadialGradient(x,y,0,x,y,r);a.addColorStop(0,color);a.addColorStop(1,'rgba(255,167,65,0)');g.fillStyle=a;g.fillRect(x-r,y-r,2*r,2*r)}
// These are the eight painted glass panes, not a duplicated landscape image.

function cel(key,x,bottom,height,t,breathing=true){let im=assets[key],w=height*im.width/im.height;let b=Embodiment.breath(t,breathing,reduced);g.drawImage(im,x-w/2,bottom-height+b,w,height-b)}
// Fade baked lamp highlights when the corresponding real fixture is off.
function shadeFixture(x,y,r,strength){let a=g.createRadialGradient(x,y,0,x,y,r);a.addColorStop(0,`rgba(47,38,43,${strength})`);a.addColorStop(1,'rgba(47,38,43,0)');g.fillStyle=a;g.fillRect(x-r,y-r,r*2,r*2)}
function shadow(x,y,rx){g.save();g.translate(x,y);g.scale(1,.23);let gr=g.createRadialGradient(0,0,rx*.15,0,0,rx*1.25);gr.addColorStop(0,'#3c281d59');gr.addColorStop(1,'#3c281d00');g.fillStyle=gr;g.fillRect(-rx*1.25,-rx*1.25,rx*2.5,rx*2.5);g.restore()}
function view(){let v=$('room').value;return v==='auto'?(data?.actor?.room==='attic'?'attic':'studio'):v}
const spriteKeys=['hearth','chair','bed','shelf','table','lamp','desk','dining','woodchair','stove','sink','cupboard','counter','chest','fridge','freezer','bench'];
const paintedKeys=new Set(spriteKeys.filter(k=>k!=='lamp'));
const tintCache=new Map();
const sizes={hearth:[1.92,3.05],chair:[.95,1.16],bed:[1.35,1.65],shelf:[.58,1.63],table:[.52,.56],lamp:[.28,.48],desk:[1.25,.85],dining:[1.65,.88],woodchair:[.55,.95],stove:[.72,.85],sink:[.89,.83],cupboard:[.78,.76],counter:[.82,.76],chest:[.72,.48],bench:[.80,.48],rug:[2.25,.08],mat:[.8,.05],fridge:[.60,1.18],freezer:[.60,.78],basket:[.45,.38],pendant:[.35,.35]};
function roomPoint(pos,room){return TerrainArt.roomPoint(pos,data.rooms[room],room,W)}
// Shared panorama: each opening takes its own non-overlapping half. Mullions remain in the architectural plate.
const glass=[[[210,207,140,108],[364,207,127,108],[210,327,140,116],[364,327,127,116]],[[1148,207,133,108],[1295,207,132,108],[1148,327,133,116],[1295,327,132,116]]];
let vistaKey='',vista=null;
function panorama(room){
 const scene=data.window_landscape;if(scene){const key=JSON.stringify([data.day,data.minute,scene.map.version,data.season,data.rain,scene.canopy,scene.oak_count,scene.fern_count,scene.sun,LandscapeArt.revision()]);if(key!==vistaKey){vista=LandscapeArt.windowVista(scene,data.season,data.rain,data.minute,data.day);vistaKey=key}}
 const im=scene?vista:assets.panorama;if(!im)return;
 const groups=room==='attic'?[[[698,225,116,123],[831,225,116,123],[698,366,116,121],[831,366,116,121]]]:glass;
 for(let i=0;i<groups.length;i++){const group=groups[i],left=group[0][0],top=group[0][1],right=group[1][0]+group[1][2],bottom=group[2][1]+group[2][3];
  const sw=im.width/2,sh=im.height,sx=room==='attic'?im.width*.25:i*sw;
  for(const [x,y,w,h] of group){g.save();g.beginPath();g.rect(x,y,w,h);g.clip();if(room==='attic'){
    g.beginPath();g.moveTo(698,348);g.lineTo(698,343);g.quadraticCurveTo(698,225,823,221);g.quadraticCurveTo(947,225,947,343);g.lineTo(947,490);g.lineTo(698,490);g.closePath();g.clip();}
   g.drawImage(im,sx,0,sw,sh,left,top,right-left,bottom-top);g.restore();}
 }
}
function poly(points,fill){g.beginPath();points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.fillStyle=fill;g.fill()}
function rounded(x,y,w,h,r,col){g.beginPath();g.roundRect(x,y,w,h,r);g.fillStyle=col;g.fill()}
function obj3d(o,pt){let a=(o.rotation||0)*Math.PI/180,cs=Math.cos(a),sn=Math.sin(a),parts=o.parts||[],S=pt.scale;function proj(x,y,z){let X=cs*x-sn*y,Y=sn*x+cs*y;return [pt.x+S*(X+.33*Y),pt.y+S*(.25*Y-z)]}for(let p of [...parts].sort((a,b)=>(sn*a.at[0]+cs*a.at[1]+a.at[2]*.12)-(sn*b.at[0]+cs*b.at[1]+b.at[2]*.12))){let [x,y,z]=p.at,[w,d,h]=p.size;let A=proj(x,y,z),B=proj(x+w,y,z),C=proj(x+w,y+d,z),D=proj(x,y+d,z),E=proj(x,y,z+h),F=proj(x+w,y,z+h),G=proj(x+w,y+d,z+h),I=proj(x,y+d,z+h);poly([A,B,F,E],p.color);poly([B,C,G,F],p.color);poly([E,F,G,I],p.color);let shade=g.createLinearGradient(0,Math.min(E[1],F[1],G[1]),0,Math.max(A[1],B[1],C[1])+1);shade.addColorStop(0,'#fff2cc28');shade.addColorStop(1,'#40251b36');poly([A,B,F,E],shade);poly([B,C,G,F],'#33271b48');poly([E,F,G,I],'#fff0c138');g.strokeStyle='#32251b28';g.lineWidth=.75;for(let points of [[A,B,F,E],[B,C,G,F],[E,F,G,I]]){g.beginPath();points.forEach(([x,y],i)=>i?g.lineTo(x,y):g.moveTo(x,y));g.closePath();g.stroke()}}}
function timber(o,pt){let {x,y,scale:S}=pt,ang=(o.rotation||0)*Math.PI/180,wood=o.color||'#a47b50',dark='#705038',edge='#d5b086';let model=o.model,parts=[];function add(x,y,z,w,d,h,color=wood){parts.push({at:[x,y,z],size:[w,d,h],color})}function legs(w,d,h){for(let xx of [-w/2+.05,w/2-.11])for(let yy of [-d/2+.05,d/2-.11])add(xx,yy,0,.065,.065,h,dark)}
if(model==='dining'||model==='desk'||model==='bench'){let w=model==='dining'?1.55:model==='desk'?1.12:1,d=model==='bench'?.36:model==='desk'?.55:.78,h=model==='bench'?.46:.77;legs(w,d,h);add(-w/2,-d/2,h-.13,w,d,.12,dark);add(-w/2-.03,-d/2-.03,h,w+.06,d+.06,.06,wood);if(model==='desk'){add(-w/2,-d/2,h-.12,w,.10,.10,edge);add(-.20,-.15,h+.06,.35,.23,.025,'#ede0bd');add(.18,-.12,h+.06,.12,.08,.04,'#63816c')}}
else if(model==='woodchair'){let w=.44,d=.45;legs(w,d,.45);add(-w/2,-d/2,.45,w,d,.07,'#c7ad7d');for(let xx of [-.22,.16])add(xx,-.23,.44,.06,.06,.53,dark);for(let xx of [-.13,0,.12])add(xx,-.23,.53,.035,.045,.37,wood);add(-.23,-.24,.92,.46,.07,.12,wood)}
else if(['cupboard','counter','sink','stove','fridge','freezer','chest'].includes(model)){let w=model==='sink'?.72:model==='stove'?.62:model==='chest'?.76:.59,d=.48,h=model==='fridge'?1.46:model==='chest'?.55:.85;let col=o.color||(['cupboard','counter','sink'].includes(model)?'#7b8b6a':model==='stove'?'#575d60':model==='chest'?'#a17a52':'#c4bda9');add(-w/2,-d/2,.04,w,d,h-.04,col);add(-w/2-.025,-d/2-.025,h,w+.05,d+.05,.055,model==='sink'?'#ece2c7':model==='stove'?'#444748':wood);add(-w*.34,d/2+.006,h*.70,w*.68,.02,.04,edge);if(model==='sink')add(-w*.33,-d*.26,h+.056,w*.66,d*.55,.02,'#a4a095');if(model==='stove'){add(-w*.35,d/2+.008,h*.18,w*.70,.02,h*.43,'#383f42');for(let xx of [-.18,.10])for(let yy of [-.14,.10])add(xx,yy,h+.06,.13,.12,.015,'#242b2c')}}
else if(model==='shelf'){let w=.61,d=.28,h=1.70;for(let xx of [-w/2,w/2-.045])add(xx,-d/2,0,.045,d,h,dark);add(-w/2,-d/2,0,w,.035,h,wood);for(let z of [.05,.43,.83,1.23,1.67]){add(-w/2,-d/2,z,w,d,.04,wood);if(z<1.6)for(let i=0;i<5;i++)add(-.24+i*.09,-.10,z+.04,.065,.14,.23+(i%3)*.036,['#86967a','#bca071','#956a53','#a3aba0','#6b827b'][i])}}
else return false;shadow(x,y,S*.36);obj3d({...o,parts},pt);return true}
function furnishing(o,room){let pt=roomPoint(o.position,room),{x,y,scale:S}=pt;let [wm,hm]=sizes[o.model]||[1,1],w=wm*S,h=hm*S,col=o.color||'#a17a52';if(o.model==='crafted'){shadow(x,y,S*.35);obj3d(o,pt);return}if(!assets['f_'+o.model]&&timber(o,pt))return;if(o.model==='rug'||o.model==='mat'){g.save();g.translate(x,y);g.scale(1,.43);g.rotate((o.rotation||0)*Math.PI/180);let L=w*(o.model==='rug'?.76:.51),r=w*.5;
 rounded(-r,-L/2,w,L,9,o.color||'#aa8f65');g.save();g.beginPath();g.roundRect(-r,-L/2,w,L,9);g.clip();
 let weave=Math.max(2,w/115);g.lineWidth=.8;for(let j=0;j<L/weave;j++){g.strokeStyle=j%2?'#f1ddad45':'#5a422b28';g.beginPath();g.moveTo(-r,-L/2+j*weave);g.lineTo(r,-L/2+j*weave);g.stroke()}for(let j=0;j<w/weave;j++){g.strokeStyle=j%2?'#ead2a526':'#5a422b23';g.beginPath();g.moveTo(-r+j*weave,-L/2);g.lineTo(-r+j*weave,L/2);g.stroke()}
 let inset=w*.045;g.strokeStyle='#537258';g.lineWidth=w*.028;g.strokeRect(-r+inset,-L/2+inset,w-2*inset,L-2*inset);g.strokeStyle='#dfc697';g.lineWidth=w*.013;g.strokeRect(-r+inset*1.6,-L/2+inset*1.6,w-inset*3.2,L-inset*3.2);
 if(o.model==='rug'){for(let i=-2;i<=2;i++){let xx=i*w*.13,rr=w*.047;poly([[xx,-rr],[xx+rr,0],[xx,rr],[xx-rr,0]],'#725e48aa');poly([[xx,-rr*.62],[xx+rr*.62,0],[xx,rr*.62],[xx-rr*.62,0]],'#dcc38e')}}g.restore();g.strokeStyle='#d7bc8b';g.lineWidth=1;for(let i=0;i<Math.floor(L/4);i++){let q=-L/2+3+i*4;g.beginPath();g.moveTo(-r,q);g.lineTo(-r-5,q+1);g.moveTo(r,q);g.lineTo(r+5,q+1);g.stroke()}g.restore();return}if(o.model==='basket'){shadow(x,y,w*.44);g.save();g.translate(x,y);g.fillStyle='#785139';g.beginPath();g.ellipse(0,-h*.73,w*.48,h*.22,0,0,Math.PI*2);g.fill();for(let i=0;i<5;i++){g.save();g.translate((i-2)*w*.13,-h*.78);g.rotate((i-2)*.17);rounded(-w*.08,-h*.25,w*.16,h*.50,4,'#a87949');g.restore()}let a=g.createLinearGradient(-w/2,0,w/2,0);a.addColorStop(0,'#926536');a.addColorStop(.5,'#c49b5f');a.addColorStop(1,'#75502f');rounded(-w*.46,-h*.68,w*.92,h*.68,8,a);for(let i=0;i<5;i++){g.strokeStyle='#e0b97b55';g.beginPath();g.moveTo(-w*.43,-h*.60+i*h*.12);g.lineTo(w*.43,-h*.60+i*h*.12);g.stroke()}g.restore();return}if(o.model==='pendant'){y=160+(pt.d*70);g.save();g.translate(x,y);g.strokeStyle='#765438';g.lineWidth=2.5;g.beginPath();g.moveTo(0,64-y);g.lineTo(0,-30);g.stroke();let q=g.createLinearGradient(-18,0,18,0);q.addColorStop(0,'#6b4933');q.addColorStop(.5,'#c19a60');q.addColorStop(1,'#725039');rounded(-19,-20,38,39,8,q);let glass=g.createLinearGradient(-13,0,13,0);glass.addColorStop(0,o.on?'#d99b44':'#7c6b53');glass.addColorStop(.5,o.on?'#ffe6a0':'#c2b293');glass.addColorStop(1,o.on?'#d99b44':'#75644c');rounded(-13,-15,26,29,4,glass);box(-1.5,-16,3,31,'#735037');rounded(-22,-23,44,6,2,'#7d5736');rounded(-22,16,44,6,2,'#7d5736');g.restore();return}if(o.model==='lamp'){y-=.53*S}if(!['lamp','hearth'].includes(o.model))shadow(x,y,w*.43);let im=assets['f_'+o.model];g.save();g.translate(x,y);let angle=(o.rotation||0)*Math.PI/180,flip=o.model==='hearth'?1:Math.sin(angle)<-.1||Math.cos(angle)<-.8?-1:1;g.scale(flip,1);if(im){let ratio=im.width/im.height,dh=h,dw=h*ratio;
// Furniture artwork encodes a single view; keep the complete silhouette and approximate rotation with a mirrored view.
if(!['bed','hearth','shelf','lamp','woodchair','fridge','freezer'].includes(o.model)){dw=w;dh=w/ratio;}
if(o.model==='hearth'){dw=w;dh=w/ratio;}
let image=im;if(o.color){let key=o.model+':'+o.color;image=tintCache.get(key);if(!image){image=document.createElement('canvas');image.width=im.width;image.height=im.height;let q=image.getContext('2d');q.drawImage(im,0,0);q.globalCompositeOperation='source-atop';q.globalAlpha=.22;q.fillStyle=o.color;q.fillRect(0,0,image.width,image.height);if(tintCache.size>=64)tintCache.clear();tintCache.set(key,image);}}
g.drawImage(image,-dw/2,-dh,dw,dh);}else{let grad=g.createLinearGradient(0,-h,0,0);grad.addColorStop(0,o.color||'#c7ab80');grad.addColorStop(1,o.color||'#86654b');rounded(-w/2,-h,w,h,8,grad);g.fillStyle='#4c3a2940';g.fillRect(-w/2+5,-h*.20,w-10,3);if(o.model==='chest'||o.model==='fridge'||o.model==='freezer'){rounded(-8,-h*.64,16,5,2,'#dbbd7c')}if(o.model==='bench'){box(-w/2,-h*.25,w,h*.25,'#5a422d')}}g.restore();}

function wallArt(room){for(let a of data.wall_art||[]){if(a.room!==room)continue;let [u,v]=a.position,x=140+u*(W-280),y=140+v*290,w=120;rounded(x-65,y-65,130,130,3,'#805f3e');g.save();g.translate(x-60,y-60);g.scale(w/1000,w/1000);g.beginPath();g.rect(0,0,1000,1000);g.clip();let art=a.drawing;box(0,0,1000,1000,art.background);for(let s of art.shapes){g.fillStyle=s.color;g.strokeStyle=s.color;g.beginPath();if(s.type==='rect')g.fillRect(...s.at,...s.size);else if(s.type==='ellipse'){g.ellipse(...s.center,...s.radii,0,0,Math.PI*2);g.fill()}else {s.points.forEach(([px,py],i)=>i?g.lineTo(px,py):g.moveTo(px,py));if(s.type==='polygon'){g.closePath();g.fill()}else{g.lineWidth=s.width;g.stroke()}}}g.restore()}}
let lastFormCue=null,formCueStart=0;
function actorDrawing(a,room,items,t){
 const plan=Embodiment.plan(a,room,items);if(!plan)return null;
 const [rx,ry,rw,rh]=data.rooms[room];let pos=plan.anchor?[...plan.anchor.position]:[rx+rw*.5,ry+rh*.73];
 if(plan.layer==='front')pos[1]=clamp(pos[1]+.55,ry,ry+rh);
 const p=roomPoint(pos,room),S=p.scale,key=plan.cel;
 // Illustration anchors are derived from the current furniture, never the old painting.
 // Upper-body writing and sitting cels are composited at the surface/seat height.
 let bottom=p.y,height=S*1.20,depth=p.y+3;
 if(plan.layer==='bed'){bottom-=S*.51;height=S*1.02;}
 if(plan.layer==='seat'){bottom-=plan.anchor?S*.36:0;height=S*(key==='seatPose'?.76:.91);}
 if(plan.layer==='desk'){bottom-=S*.61;height=S*.88;}
 return {y:depth,draw:()=>{
  if(plan.layer==='floor'||plan.layer==='front')shadow(p.x,p.y,height*.22);
  // For plain sitting, use only the neutral upper body of the legacy seated cel;
  // its lower edge contains a pen and is deliberately excluded.
  if(key==='seatPose'){const im=assets[key],sh=Math.round(im.height*.78),w=height*im.width/sh;g.drawImage(im,0,0,im.width,sh,p.x-w/2,bottom-height,w,height);}
  else if(key==='bear'){
   const form=a.form||{width:1,height:1},cue=form.cue;
   if(cue&&cue.id!==lastFormCue){lastFormCue=cue.id;formCueStart=t;}
   const m=Embodiment.motion(cue?.frames,t-formCueStart,reduced);
   g.save();g.translate(p.x,bottom-height*m.lift);g.rotate(m.angle*Math.PI/180);g.scale(form.width,form.height*m.stretch);g.translate(-p.x,-bottom);
   cel(key,p.x,bottom,height,t,plan.breath&&!cue);
  }else cel(key,p.x,bottom,height,t,plan.breath);
  // Existing garments are rough overlays; do not place them on the sleeping quilt or props.
  if(key==='bear')for(const garment of data.wardrobe||[]){let col=garment.color;
   if(garment.style==='hat')rounded(p.x-height*.22,bottom-height*.96,height*.44,height*.13,8,col);
   else if(garment.style==='scarf')rounded(p.x-height*.20,bottom-height*.57,height*.4,height*.075,8,col);
   else rounded(p.x-height*.15,bottom-height*.47,height*.30,height*.23,10,col);
  }
  if(key==='bear')g.restore();
 }};
}
// One painted architectural shell, with state-driven light and movable foreground cels.
function hearthFlames(t){
 g.save();g.beginPath();g.moveTo(738,557);g.lineTo(738,458);g.quadraticCurveTo(749,406,820,406);g.quadraticCurveTo(883,408,900,457);g.lineTo(900,557);g.closePath();g.clip();
 // The fixed fireplace is part of the architecture; only its contents and illumination change.
 g.lineCap='round';for(let i=0;i<3;i++){g.strokeStyle=['#4b3023','#78503a','#61402a'][i];g.lineWidth=12;g.beginPath();g.moveTo(771+i*18,548-i*3);g.lineTo(859-i*12,531-i*3);g.stroke()}
 for(let i=0;i<7;i++){let x=782+i*12,h=30+i%3*12+Math.sin(t*3.1+i*1.4)*9;let a=g.createLinearGradient(0,545,0,545-h);a.addColorStop(0,'#ffda86');a.addColorStop(.52,'#f49a49');a.addColorStop(1,'#bb522d00');g.fillStyle=a;g.beginPath();g.moveTo(x-12,545);g.bezierCurveTo(x-20,523,x+15,511,x+Math.sin(t*2+i)*8,545-h);g.bezierCurveTo(x+5,520,x+19,531,x+12,545);g.closePath();g.fill()}
 g.restore();
}
function sunlight(room,light){
 if(data.rain||data.sun_altitude<=0||Math.cos((data.sun_azimuth||0)*Math.PI/180)<=0)return;
 let floor=room==='attic'?650:608,alt=clamp(data.sun_altitude/65,.08,1),shift=-Math.sin((data.sun_azimuth||0)*Math.PI/180)*145;
 let openings=room==='attic'?[[698,948]]:[[210,491],[1148,1427]];
 g.save();g.beginPath();g.rect(0,floor,W,H-floor);g.clip();g.globalCompositeOperation='screen';
 for(let [a,b] of openings){let spread=(1-alt)*210+85,base=floor+26,far=Math.min(H+70,base+spread);let grad=g.createLinearGradient(0,base,0,far);grad.addColorStop(0,`rgba(255,217,138,${.31*light})`);grad.addColorStop(1,'rgba(255,207,129,0)');for(let j=0;j<2;j++){let l=a+(b-a)*j/2+5,r=a+(b-a)*(j+1)/2-5;poly([[l,base],[r,base],[r+shift+40,far],[l+shift-40,far]],grad)}}g.restore();
}
function lights(room,items,light,t){
 g.save();g.globalCompositeOperation='screen';
 if(room==='studio'&&on('hearth-fireplace')){glow(820,520,250,`rgba(245,134,48,${.22+.13*(1-light)+.025*Math.sin(t*2)})`);glow(820,574,118,'rgba(255,167,74,.20)')}
 for(let o of items){if(!o.on)continue;let p=roomPoint(o.position,room);if(o.model==='lamp')glow(p.x,p.y-.87*p.scale,p.scale*1.45,`rgba(255,193,104,${.13+.27*(1-light)})`);if(o.model==='pendant')glow(p.x,160+p.d*70,p.scale*1.8,`rgba(255,207,132,${.10+.22*(1-light)})`)}g.restore();
}
function render(t=0){
 if(!ready||!data?.available)return;let room=view()==='attic'?'attic':'studio';if(c.width!==W||c.height!==H){c.width=W;c.height=H}g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,W,H);g.save();g.filter='saturate(1.17) contrast(1.025)';g.drawImage(assets[room==='attic'?'attic':'shell'],0,0,W,H);g.restore();
 let illumination=TerrainArt.atmosphere(data.sun_altitude,data.sun_azimuth,0,data.rain,W,H),light=illumination.indoor;
 if(data.finishes[room]){g.globalAlpha=.10;if(room==='studio'){for(let [x,y,w,h] of [[45,135,115,445],[539,135,100,445],[1002,135,99,445],[1485,135,118,445]])box(x,y,w,h,data.finishes[room]);}else{box(0,390,650,220,data.finishes[room]);box(1000,390,648,220,data.finishes[room]);}g.globalAlpha=1}
 box(0,0,W,H,`rgba(25,28,65,${.67*(1-light)})`); panorama(room);let windows=room==='attic'?[[698,225,116,123],[831,225,116,123],[698,366,116,121],[831,366,116,121]]:glass.flat();
 for(let [x,y,w,h] of windows){g.save();g.beginPath();g.rect(x,y,w,h);g.clip();if(!data.window_landscape&&data.season==='autumn')box(x,y+h*.38,w,h*.62,'rgba(177,118,45,.15)');if(!data.window_landscape&&data.season==='winter')box(x,y+h*.63,w,h*.37,'rgba(220,233,237,.25)');if(!data.window_landscape)box(x,y,w,h,`rgba(20,39,67,${.45*(1-light)})`);if(data.rain){g.strokeStyle='#dce9ea88';for(let i=0;i<18;i++){let a=x+(i*43)%w,b=y+(i*37+t*28)%h;g.beginPath();g.moveTo(a,b);g.lineTo(a-3,b+13);g.stroke()}}g.restore()}
 sunlight(room,light);wallArt(room);if(room==='studio'&&on('hearth-fireplace'))hearthFlames(t);
 let items=data.items.filter(o=>o.room===room),entries=[];for(let o of items){if(o.model==='hearth'&&room==='studio')continue; // fixed masonry is already in the background
 if(['rug','mat'].includes(o.model)){g.save();g.filter=`brightness(${.37+.63*light}) saturate(${.74+.42*light})`;furnishing(o,room);g.restore();}else entries.push({y:roomPoint(o.position,room).y+(o.model==='lamp'?1:0),draw:()=>furnishing(o,room)})}
 let actor=actorDrawing(data.actor,room,items,t);if(actor)entries.push(actor);entries.sort((a,b)=>a.y-b.y).forEach(e=>{g.save();g.filter=`brightness(${.37+.63*light}) saturate(${.74+.42*light})`;e.draw();g.restore()});lights(room,items,light,t);
}
function show(){let ok=ready&&data?.available&&performance.now()-lastVerified<STALE_MS&&!document.hidden;syncSound(ok);c.hidden=!ok;$('private').hidden=!!ok;$('furniture').hidden=!ok;if(!ok){g.setTransform(1,0,0,1,0,0);g.clearRect(0,0,c.width,c.height);$('items').replaceChildren();$('windows').replaceChildren();$('status').textContent='';$('private').textContent=data&&!data.available?'Private time. The cottage view is closed.':'The cottage view is currently unavailable.';return}let chosen=view();let m=data.minute;$('status').textContent=`Day ${data.day} · ${String(Math.floor(m/60)).padStart(2,'0')}:${String(m%60).padStart(2,'0')} · ${data.season} · ${data.rain?'Rain outside':'No rain'} · ${data.temperature_c.toFixed(1)} °C indoors${data.actor?' · '+data.actor.activity:''}`;let room=chosen==='attic'?'attic':'studio';$('items').replaceChildren(...data.items.filter(o=>o.room===room).map(o=>{let li=document.createElement('li');li.textContent=o.name+(o.on?' · on':'');return li}));$('windows').replaceChildren(...(data.windows?.[room]||[]).map(v=>{let li=document.createElement('li');li.textContent=`${v.direction}: ${v.light}, ${v.rain?'rain':'dry'} · ${v.visible_sites.join(', ')||'no distant sites resolved'} · ${v.objects.length} placed objects`;return li}));c.setAttribute('aria-label',`Painted cottage: ${names[chosen]}`);render(reduced?0:performance.now()/1000)}
// Opt-in, local synthetic sound. No recordings, network, or changes to world state.
let audio=null,master=null,rainGain=null,fireGain=null,soundWanted=false,soundEpoch=0;
function noiseLoop(seconds,kind){let b=audio.createBuffer(1,Math.floor(audio.sampleRate*seconds),audio.sampleRate),v=b.getChannelData(0),slow=0,crackle=0;for(let i=0;i<v.length;i++){let n=Math.random()*2-1;slow=.94*slow+.06*n;if(kind==='fire'){if(Math.random()<.00055)crackle=.35+Math.random()*.5;crackle*=.985;v[i]=slow*.35+n*crackle*.38}else v[i]=n*.19+slow*.6}let src=audio.createBufferSource();src.buffer=b;src.loop=true;return src}
function makeSound(){audio=new (window.AudioContext||window.webkitAudioContext)();master=audio.createGain();master.gain.value=0;master.connect(audio.destination);function channel(kind,freq){let src=noiseLoop(12,kind),filter=audio.createBiquadFilter(),gain=audio.createGain();filter.type='lowpass';filter.frequency.value=freq;gain.gain.value=0;src.connect(filter).connect(gain).connect(master);src.start();return gain}rainGain=channel('rain',1150);fireGain=channel('fire',760)}
function syncSound(ok=Boolean(data?.available)&&performance.now()-lastVerified<STALE_MS&&!document.hidden){let valid=Boolean(ok&&soundWanted&&audio);if(audio){let now=audio.currentTime;for(let [gain,v] of [[master,valid ? .18 : 0],[rainGain,valid&&data.rain ? .65 : 0],[fireGain,valid&&view()!=='attic'&&on('hearth-fireplace') ? .8 : 0]]){gain.gain.cancelScheduledValues(now);if(!valid)gain.gain.setValueAtTime(0,now);else gain.gain.setTargetAtTime(v,now,.12)}}$('sound').disabled=!ok;$('sound').textContent=soundWanted?'Sound on':'Sound off';$('sound').setAttribute('aria-pressed',String(soundWanted))}
$('sound').onclick=async()=>{let epoch=++soundEpoch;soundWanted=!soundWanted;try{if(soundWanted){if(!audio)makeSound();await audio.resume();if(epoch!==soundEpoch)return}else if(audio){syncSound();await audio.suspend()}syncSound()}catch{soundWanted=false;syncSound();$('sound').textContent='Sound unavailable'}};
async function refresh(){if(inFlight||document.hidden)return;inFlight=true;let epoch=visibilityEpoch,controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),REQUEST_MS);try{let r=await fetch('/api/interior',{cache:'no-store',signal:controller.signal});if(!r.ok)throw Error();let next=await r.json();if(document.hidden||epoch!==visibilityEpoch)return;data=next;lastVerified=performance.now();show()}catch{data=null;show()}finally{clearTimeout(timeout);inFlight=false;if(epoch!==visibilityEpoch&&!document.hidden)refresh()}}
$('room').onchange=show;
$('quiet').onclick=()=>{let q=document.body.classList.toggle('quiet');$('quiet').setAttribute('aria-pressed',String(q));$('quiet').textContent=q?'Show interface':'Quiet view';};
document.addEventListener('visibilitychange',()=>{visibilityEpoch++;data=null;show();if(!document.hidden)refresh()});
window.addEventListener('pagehide',()=>{visibilityEpoch++;data=null;show()});window.addEventListener('pageshow',e=>{if(e.persisted)refresh()});
function tick(t){if(!reduced&&t-stamp>95&&!document.hidden&&data?.available&&t-lastVerified<STALE_MS){stamp=t;render(t/1000)}requestAnimationFrame(tick)}
setInterval(()=>{if(data?.available&&performance.now()-lastVerified>=STALE_MS){data=null;show()}},250);
Promise.all(Object.entries({shell:'illustrated-architecture.webp',panorama:'window.webp',attic:'attic-painted.webp',readPose:'painted-read.webp',sleepPose:'painted-sleep.webp',cookPose:'painted-cook.webp',eatPose:'painted-eat.webp',writePose:'painted-write.webp',seatPose:'seated.webp',...Object.fromEntries(spriteKeys.map(k=>['f_'+k,(paintedKeys.has(k)?'illustrated-':'home-')+k+'.webp'])),bear:'bear.png',seated:'seated.webp'}).map(([k,v])=>load(k,v))).then(()=>{ready=true;refresh();setInterval(refresh,POLL_MS);if(!reduced)requestAnimationFrame(tick)}).catch(()=>{$('private').textContent='Cottage artwork could not be loaded. Check the installed patch.'});
})();
