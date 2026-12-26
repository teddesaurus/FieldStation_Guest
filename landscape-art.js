'use strict';
/* Reusable transparent landscape cels. Painted source artwork has no world
   state: seasonal selection, population-dependent placement, illumination,
   distance haze and mirroring remain functions of the shared renderer.
   Procedural cels are retained as offline fallbacks and for dormant ground flora. */
const LandscapeArt=(()=>{
 const cache=new Map(),groundAnchors=new WeakMap(),TAU=Math.PI*2;
 const palettes={spring:[[28,83,67],[49,128,63],[99,170,66],[207,218,103]],summer:[[19,70,63],[38,111,59],[95,157,56],[189,202,77]],autumn:[[100,59,62],[169,80,43],[216,128,49],[255,205,101]],winter:[[64,72,104],[104,116,145],[153,170,178],[218,221,207]]};
 function rng(seed){return()=>{seed=(Math.imul(seed,1664525)+1013904223)>>>0;return seed/4294967296;}}
 function color(c,n=0,a=1){return `rgba(${c.map(v=>Math.max(0,Math.min(255,Math.round(v+n)))).join(',')},${a})`;}
 function surface(w,h){const c=document.createElement('canvas');c.width=w;c.height=h;return c;}
 function stroke(g,pts,c,w){g.beginPath();g.moveTo(...pts[0]);g.bezierCurveTo(...pts[1],...pts[2],...pts[3]);g.strokeStyle=c;g.lineWidth=w;g.lineCap='round';g.stroke();}
 function dab(g,x,y,rx,ry,angle,c){g.save();g.translate(x,y);g.rotate(angle);g.beginPath();g.ellipse(0,0,Math.max(.2,rx),Math.max(.2,ry),0,0,TAU);g.fillStyle=c;g.fill();g.restore();}
 function leaf(g,x,y,r,angle,c){g.save();g.translate(x,y);g.rotate(angle);g.beginPath();g.moveTo(-r,0);g.quadraticCurveTo(-r*.1,-r*.82,r,0);g.quadraticCurveTo(r*.12,r*.7,-r,0);g.fillStyle=c;g.fill();g.restore();}
 function oak(s,variant){const c=surface(480,560),g=c.getContext('2d'),r=rng(4189+variant*673),p=palettes[s]||palettes.spring;const base=540,center=240,lean=(variant-1.5)*13;groundAnchors.set(c,base);
  const branches=[];for(let i=0;i<9;i++){let side=i%2?1:-1,dx=side*(40+r()*110),yy=120+r()*180;branches.push({x:center+lean+dx,y:yy,w:5+r()*10,rx:55+r()*24,ry:43+r()*23});}
  // An irregular rooted trunk and its whole branching silhouette.
  for(let i=0;i<6;i++){let dx=(i-2.5)*11;stroke(g,[[center+dx,base-1],[center+dx*.5,base-25],[center,base-45],[center,base-95]],'#66553e',4+r()*7);}
  const bark=g.createLinearGradient(210,0,270,0);bark.addColorStop(0,'#534934');bark.addColorStop(.38,'#8a704c');bark.addColorStop(.64,'#aa8b5a');bark.addColorStop(1,'#61503b');
  g.beginPath();g.moveTo(213,base);g.bezierCurveTo(229,420,211,330,237+lean,190);g.lineTo(253+lean,183);g.bezierCurveTo(242,335,264,425,265,base);g.closePath();g.fillStyle=bark;g.fill();
  for(const b of branches){let y0=base-126-r()*88;stroke(g,[[center,y0],[center+lean*.6,y0-80],[b.x*.8+center*.2,b.y+32],[b.x,b.y]],'#66543b',b.w);stroke(g,[[center-2,y0],[center+lean*.6-2,y0-80],[b.x*.8+center*.2-2,b.y+32],[b.x-2,b.y]],'#9a8053',b.w*.23);for(let j=0;j<4;j++){let dx=(r()-.5)*90,dy=-24-r()*50;stroke(g,[[b.x,b.y+12],[b.x+dx*.3,b.y],[b.x+dx*.7,b.y+dy*.7],[b.x+dx,b.y+dy]],'#6c5b42',1.5+r()*2);}}
  for(let i=0;i<65;i++){let y=340+r()*195,x=228+r()*24;stroke(g,[[x,y],[x-3,y+8],[x+3,y+16],[x,y+22]],color([75,58,39],r()*26,.26),.8+r()*2);}
  if(s==='winter')return c;
  const clusters=[{x:center+lean,y:106,rx:83,ry:69},...branches];clusters.sort((a,b)=>a.y-b.y);
  // Broad translucent pigment masses, then thousands of small directional leaf marks.
  for(const [i,b] of clusters.entries()){
   for(let j=0;j<32;j++){const a=r()*TAU,d=Math.sqrt(r()),x=b.x+Math.cos(a)*b.rx*d,y=b.y+Math.sin(a)*b.ry*d;dab(g,x,y,17+r()*28,12+r()*20,r()*TAU,color(p[0],r()*18,.82));}
   for(let j=0;j<210;j++){const a=r()*TAU,d=Math.sqrt(r()),x=b.x+Math.cos(a)*b.rx*d,y=b.y+Math.sin(a)*b.ry*d;const light=(1-(y-b.y+b.ry)/(2*b.ry))*.65+(1-(x-b.x+b.rx)/(2*b.rx))*.35;const idx=Math.min(3,Math.floor(light*3+r()*1.5));const sz=3+r()*10;leaf(g,x,y,sz,-.8+r()*2.9,color(p[idx],(r()-.5)*30,.88));}
  }
  return c;
 }
 function plant(s,kind,variant){const c=surface(160,160),g=c.getContext('2d'),r=rng(982+variant*93+kind.length*517),p=palettes[s]||palettes.spring;const x=80,y=149;groundAnchors.set(c,y);
  if(kind==='fern'){for(let i=0;i<8;i++){const dx=(i-3.5)*15,ht=70+r()*62;stroke(g,[[x,y],[x+dx*.16,y-ht*.4],[x+dx*.62,y-ht*.8],[x+dx,y-ht]],color(p[1]),2);for(let j=1;j<=12;j++){let t=j/13,xx=x+dx*t*t,yy=y-ht*t,sz=12*Math.sin(t*Math.PI)*(.7+r()*.4);for(const side of [-1,1])leaf(g,xx+side*sz*.6,yy-3,sz,side*.7+dx*.006,color(p[j%3===0?2:1],r()*20));}}}
  else if(kind==='pondweed'){for(let i=0;i<6;i++){const dx=(i-2.5)*17,ht=62+r()*72;stroke(g,[[x,y],[x+dx*.3,y-ht*.35],[x+dx*.75,y-ht*.8],[x+dx,y-ht]],color(p[1],-8,.85),1.6);
   for(let j=2;j<8;j++){let t=j/8,side=j%2?1:-1,xx=x+dx*t,yy=y-ht*t;leaf(g,xx+side*8,yy,11+r()*7,side*.43-.25,color(p[j%3],r()*12,.74));}}}
  else if(kind==='forb'){for(let i=0;i<8;i++){const dx=(i-3.5)*10,ht=33+r()*52;stroke(g,[[x,y],[x+dx*.2,y-ht*.4],[x+dx*.6,y-ht*.8],[x+dx,y-ht]],color(p[1]),1.7);for(let j=1;j<6;j++){let t=j/6;for(const side of [-1,1])leaf(g,x+dx*t+side*5,y-ht*t,5+r()*5,side*.6,color(p[(i+j)%3],r()*13));}}}
  else if(kind==='shrub'){for(let i=0;i<260;i++){const a=r()*TAU,d=Math.sqrt(r()),xx=x+Math.cos(a)*65*d,yy=y-47+Math.sin(a)*42*d;leaf(g,xx,yy,4+r()*9,r()*TAU,color(p[yy<100?2:1],(r()-.5)*35,.92));}}
  else {for(let i=0;i<24;i++){const dx=(r()-.5)*105,ht=23+r()*90;g.beginPath();g.moveTo(x+(r()-.5)*22,y);g.quadraticCurveTo(x+dx*.35,y-ht*.55,x+dx,y-ht);g.quadraticCurveTo(x+dx*.28,y-ht*.45,x+2,y);g.fillStyle=color(p[i%3],(r()-.5)*22,.9);g.fill();if(kind==='sedge'&&i%4===0)dab(g,x+dx,y-ht,2.6,8,dx*.008,'#a28c55');}
   if(kind==='clover'||kind==='goldenrod'){for(let i=0;i<4;i++){const xx=x+(r()-.5)*60,yy=27+r()*50;stroke(g,[[x,y],[x,y-40],[xx,yy+20],[xx,yy]],color(p[1]),2);if(kind==='clover'){for(let j=0;j<17;j++){let a=r()*TAU,rr=r()*9;dab(g,xx+Math.cos(a)*rr,yy+Math.sin(a)*rr,3,4,a,j%3?'#e6d5d0':'#b7859d');}}else for(let j=0;j<20;j++){let q=r();dab(g,xx+(r()-.5)*18*(1-q),yy-q*20,2.5,3,0,j%3?'#e8c65e':'#b7953c');}}}
  }return c;
 }
 const litCache=new Map();let lastLight='',artRevision=0;
 const paintings=new Map(),groundKinds=['fern','grass','sedge','clover','goldenrod','forb'];
 const artFiles=[['workshop','workshop-reverie.webp'],['cottage','cottage-reverie.webp'],['arch','oak-arch.webp'],['archBare','oak-arch-winter.webp'],['floor','woodland-floor.webp'],['water','water-reverie.webp'],...['spring','summer','autumn','winter'].flatMap(s=>[['oak:'+s,'oak-'+s+'.webp'],['oak-tall:'+s,'oak-tall-'+s+'.webp']]),...groundKinds.map(k=>[k,k+'-painted.webp']),...['spring','tall','autumn','winter'].map(s=>['story:'+s,'oak-story-'+s+'.webp']),...['fern','grass','goldenrod','clover'].map(k=>['story:'+k,k+'-story.webp']),['cloud','cumulus-wonder.webp'],['cloudbank','cloudbank-reverie.webp'],['terrain','meadow-reverie.webp'],['pigment','ground-pigment-wonder.webp']];
 // The fixed source URLs contain no world identifiers or visitor-specific data.
 const ready=Promise.all(artFiles.map(([key,file])=>new Promise(resolve=>{
  if(typeof Image==='undefined'){resolve();return;}
  const img=new Image();img.onload=()=>{paintings.set(key,img);cache.clear();litCache.clear();artRevision++;resolve()};img.onerror=()=>resolve();img.src='./landscape-art/'+file;
 })));
 function paintedCel(season,kind,variant){
  const tree=kind==='oak';
  // Ground studies depict the growing season. Dormant/autumn vegetation
  // retains the procedural seasonal treatment rather than inventing blooms.
  if(!tree&&season!=='spring'&&season!=='summer')return null;
  const tall=tree&&variant>=2&&paintings.has('oak-tall:'+season);
  const story=paintings.get('story:'+(tree?((season==='spring'||season==='summer')?(tall?'tall':'spring'):season):kind));
  const img=story||paintings.get(tree?(tall?'oak-tall:':'oak:')+season:kind)|| (tree?paintings.get('oak:'+season):null);if(!img)return null;
  const c=surface(tree?560:180,tree?520:180),g=c.getContext('2d');
  const scale=Math.min((c.width-4)/img.naturalWidth,(c.height-5)/img.naturalHeight);
  const width=img.naturalWidth*scale*(.91+variant*.027)*(story&&tall&&['autumn','winter'].includes(season)?.78:1),height=img.naturalHeight*scale;
  // Vary the crown width slightly and retain the invariant ground anchor.
  g.imageSmoothingQuality='high';
  const anchor=story?(tree?({spring:tall?.497:.508,summer:tall?.497:.508,autumn:.498,winter:.486}[season]??.5):.5):tall?({spring:.464,summer:.481,autumn:.453,winter:.485}[season]??.47):.5;
  if(story&&tree&&season==='summer')g.filter='brightness(.89) saturate(1.12) hue-rotate(7deg)';
  g.drawImage(img,c.width/2-width*anchor,c.height-height-2,width,height);groundAnchors.set(c,c.height-2-height*.012);return c;
 }
 function cel(season,kind,seed){const v=((seed%4)+4)%4,key=`${season}:${kind}:${v}`;
  if(!cache.has(key))cache.set(key,paintedCel(season,kind,v)||(kind==='oak'?oak(season,v):plant(season,kind,v)));return cache.get(key);
 }
 function groundContact(g,kind,x,y,k,atmos,depth){
  if(kind==='pondweed'||k<10)return;
  const tree=kind==='oak',strength=(.23+.14*atmos.day)*(1-.45*depth);
  const rx=k*(tree?.30:.25),ry=Math.max(.7,k*(tree?.046:.065));
  // A compact, attached contact shadow is independent of the sun's azimuth.
  // Broad cast shadows are a separate light effect; neither is a new organism.
  g.save();g.translate(x,y);g.scale(rx,ry);
  const gr=g.createRadialGradient(0,0,0,0,0,1);
  gr.addColorStop(0,`rgba(45,54,36,${strength*(tree?1.15:.66)})`);
  gr.addColorStop(.40,`rgba(49,59,39,${strength*(tree?.75:.32)})`);
  gr.addColorStop(1,'rgba(49,59,39,0)');
  g.fillStyle=gr;g.fillRect(-1,-1,2,2);g.restore();
 }
 function draw(g,season,kind,x,y,k,seed,atmos,depth=0){const c=cel(season,kind,seed),w=k*c.width/c.height;
  groundContact(g,kind,x,y,k,atmos,depth);
  const lightKey=[season,atmos.light,atmos.day,atmos.rain,atmos.haze.join(',')].join(':');if(lastLight!==lightKey){litCache.clear();lastLight=lightKey;}
  const d=Math.round(Math.max(0,Math.min(1,depth))*4)/4,key=[kind,seed%4,d].join(':');if(!litCache.has(key)){const t=surface(c.width,c.height),q=t.getContext('2d');q.filter=`brightness(${.40+.66*atmos.light}) saturate(${.86+.29*atmos.day})`;q.drawImage(c,0,0);q.filter='none';q.globalCompositeOperation='source-atop';let wash=q.createLinearGradient(0,0,t.width*.75,t.height);wash.addColorStop(0,`rgba(255,233,166,${.14*atmos.day*(1-atmos.rain)})`);wash.addColorStop(.55,'rgba(170,219,142,0)');wash.addColorStop(1,`rgba(34,68,99,${.30*(.5+.5*atmos.day)})`);q.fillStyle=wash;q.fillRect(0,0,t.width,t.height);if(d){q.fillStyle=color(atmos.haze,0,d*.48);q.fillRect(0,0,t.width,t.height);}litCache.set(key,t);}
  g.save();g.translate(x,y);if(seed%2)g.scale(-1,1);g.drawImage(litCache.get(key),-w/2,-k*(groundAnchors.get(c)??c.height)/c.height,w,k);g.restore();}

 // Architecture uses one common ground anchor. The cel has no mutable vegetation,
 // inventory, or people baked into it; illumination is applied at composition time.
 const architectureCache=new Map();
 function buildingCel(kind){
  if(architectureCache.has(kind))return architectureCache.get(kind);
  const c=surface(680,640),g=c.getContext('2d'),r=rng(6144+kind.length*93),glass=kind==='greenhouse',cottage=kind==='cottage';
  // Front width 400 px, ground y=600; side recedes 88 px and rises 52 px.
  const L=72,R=472,B=600,E=380,P=kind==='cottage'?158:kind==='greenhouse'?222:250,D=88,U=52,C=(L+R)/2;
  function poly(points){const p=new Path2D();points.forEach(([x,y],i)=>i?p.lineTo(x,y):p.moveTo(x,y));p.closePath();return p;}
  function paint(p,fill){g.fillStyle=fill;g.fill(p);}
  function grad(x,y,x2,y2,stops){const v=g.createLinearGradient(x,y,x2,y2);stops.forEach(([t,c])=>v.addColorStop(t,c));return v;}
  function line(a,b,col,w=1){g.beginPath();g.moveTo(...a);g.lineTo(...b);g.strokeStyle=col;g.lineWidth=w;g.lineCap='round';g.stroke();}
  function rect(x,y,w,h,col){g.fillStyle=col;g.fillRect(x,y,w,h);}
  function texture(path,x,y,w,h,count,colors,scale=1){g.save();g.clip(path);for(let i=0;i<count;i++){const xx=x+r()*w,yy=y+r()*h;dab(g,xx,yy,(1+r()*9)*scale,(.5+r()*3)*scale,(r()-.5)*.6,colors[i%colors.length]);}g.restore();}
  function timber(a,b,w){line(a,b,'#5c4530',w+2);line(a,b,'#957044',w);line([a[0]-w*.18,a[1]-w*.18],[b[0]-w*.18,b[1]-w*.18],'#c09863',Math.max(1,w*.14));}
  const front=poly([[L,B],[L,E],[C,P],[R,E],[R,B]]),side=poly([[R,E],[R+D,E-U],[R+D,B-U],[R,B]]);
  if(glass){
   // A timber/glass greenhouse with individually delineated panes and muted interior silhouettes.
   paint(side,grad(R,E,R+D,B,[[0,'#b9cebc'],[.5,'#7caaa2'],[1,'#5f8c7e']]));
   paint(front,grad(L,P,R,B,[[0,'#e4e5cd'],[.44,'#bad2c4'],[1,'#729b8b']]));
   g.save();g.clip(front);
   for(let i=0;i<6;i++){let xx=L+24+i*72;rect(xx,B-78,48,28,'rgba(101,88,65,.38)');rect(xx+4,B-50,5,48,'rgba(87,79,59,.4)');}
   paint(poly([[L+25,B],[L+198,E],[L+246,E],[L+70,B]]),'rgba(245,248,219,.24)');
   paint(poly([[L+240,B],[L+386,E],[L+402,E],[L+260,B]]),'rgba(247,250,232,.16)');g.restore();
   const roof=poly([[C,P],[C+D,P-U],[R+D,E-U],[R,E]]);
   paint(roof,grad(C,P,R+D,E,[[0,'#dbebdc'],[.5,'#9bbeb0'],[1,'#779b96']]));
   for(let i=0;i<=5;i++){const t=i/5;timber([C+(R-C)*t,P+(E-P)*t],[C+D+(R-C)*t,P-U+(E-P)*t],4);}
   for(let i=0;i<=6;i++){let x=L+(R-L)*i/6;timber([x,E],[x,B],5);}
   for(let i=0;i<=3;i++){let t=i/3;timber([R+D*t,E-U*t],[R+D*t,B-U*t],5);}
   timber([L,E],[R,E],8);timber([L,E],[C,P],8);timber([C,P],[R,E],8);timber([C,P],[C+D,P-U],8);timber([R,E],[R+D,E-U],7);timber([R+D,E-U],[C+D,P-U],7);timber([L,B-108],[R,B-108],5);timber([R,B-108],[R+D,B-U-108],5);
   rect(C-29,B-175,58,175,'rgba(58,97,85,.22)');timber([C-29,B],[C-29,B-175],6);timber([C+29,B],[C+29,B-175],6);timber([C-29,B-175],[C+29,B-175],6);rect(C+16,B-82,4,12,'#6c5a39');
  }else{
   // Plaster and timber walls; each plane has an independent pigment wash.
   paint(side,grad(R,E,R+D,B,[[0,cottage?'#b8aa87':'#92714a'],[1,cottage?'#8f8068':'#69533e']]));
   paint(front,grad(L,P,R,B,[[0,cottage?'#fff0c5':'#d4a170'],[.58,cottage?'#efcb97':'#b38158'],[1,cottage?'#c9a887':'#8e634d']]));
   texture(front,L,P,R-L,B-P,3300,['rgba(255,242,209,.10)','rgba(95,76,52,.055)','rgba(177,132,88,.055)']);
   texture(side,R,E-U,D,B-E+U,750,['rgba(255,242,209,.08)','rgba(80,66,48,.08)']);
   if(!cottage){g.save();g.clip(front);for(let x=L+15;x<R;x+=19){line([x,P],[x,B],'rgba(76,54,35,.24)',1.4);line([x+2,P],[x+2,B],'rgba(255,218,157,.17)',1);for(let i=0;i<9;i++){let y=P+r()*(B-P);line([x+4,y],[x+5,y+8+r()*18],'rgba(78,52,31,.15)',.7);}}g.restore();}
   // Stone plinth and recessed mortar, not a flat stripe.
   for(let row=0;row<3;row++){let y=B-30+row*10;for(let x=L-(row%2)*9;x<R;x+=24){let w=20+r()*5,xx=Math.max(x,L),end=Math.min(x+w,R);if(end<=xx)continue;rect(xx,y,end-xx,9,color([144,138,114],(r()-.5)*28));line([xx+1,y+1],[end-1,y+1],'rgba(244,232,195,.25)',.8);}}
   paint(poly([[R,B-30],[R+D,B-U-30],[R+D,B-U],[R,B]]),'#8a806b');
   // Front gable beams and side posts, tied to the roof rather than floating trim.
   timber([L,E],[R,E],13);timber([L+6,E],[L+6,B-28],11);timber([R-6,E],[R-6,B-28],11);timber([R+D-4,E-U],[R+D-4,B-U-28],9);
   if(cottage){timber([C,P+17],[C,E],12);timber([L+16,E-6],[C-14,P+28],10);timber([R-16,E-6],[C+14,P+28],10);timber([L+8,E+5],[L+53,E+52],8);timber([R-8,E+5],[R-53,E+52],8);}
   // The chimney sits on the rear roof plane and terminates above the ridge line.
   if(cottage){const x=R-35,y=P-29;rect(x,y,42,125,'#8a715e');paint(poly([[x+42,y],[x+55,y-8],[x+55,y+109],[x+42,y+125]]),'#68594b');for(let yy=y+10;yy<y+125;yy+=15){line([x,yy],[x+42,yy],'#665b4d',1.3);line([x+(yy%2?15:28),yy],[x+(yy%2?15:28),yy+14],'#706353',1);}rect(x-5,y-7,52,9,'#aa9480');}
   // A pitched side roof, with visible overlapping rows and a distinct fascia.
   const rp=poly([[C-3,P-9],[C+D+4,P-U-10],[R+D+18,E-U+3],[R+20,E+8]]);
   paint(rp,grad(C,P,R+D,E,[[0,cottage?'#d7a958':'#9d98b4'],[.55,cottage?'#ac793c':'#737d9b'],[1,cottage?'#78523f':'#414a74']]));
   g.save();g.clip(rp);
   if(cottage){for(let i=0;i<3000;i++){let x=C-10+r()*(R+D-C+30),y=P-U-15+r()*(E-P+U+30),l=4+r()*14;line([x,y],[x+l*.85,y+l],color([162,139,77],(r()-.5)*45,.32),.65+r()*1.5);}}
   else{for(let j=0;j<19;j++){const t=j/19,ax=C+(R-C+20)*t,ay=P+(E-P+8)*t;line([ax,ay],[ax+D,ay-U],'rgba(48,47,38,.33)',2);for(let k=0;k<6;k++){let u=(k+(j%2)*.5)/6;line([ax+D*u,ay-U*u],[ax+D*u+11,ay-U*u+10],'rgba(220,205,169,.2)',.9);}}}g.restore();
   timber([L-18,E+8],[C,P-9],13);timber([C,P-9],[R+20,E+8],13);line([C,P-11],[C+D+4,P-U-10],cottage?'#d2b678':'#b5a68e',6);line([R+20,E+8],[R+D+18,E-U+3],'#544a35',9);
   // Window frames, inset glazing, individual highlights and sill.
   function window(x,y,w,h){rect(x-5,y-5,w+10,h+10,'#67513a');rect(x,y,w,h,grad(x,y,x+w,y+h,[[0,'#d1f4df'],[.45,'#74cbbb'],[1,'#39737d']]));paint(poly([[x+4,y+3],[x+w*.6,y+3],[x+4,y+h*.7]]),'rgba(245,246,218,.24)');rect(x+w*.5-2,y,4,h,'#cbb38a');rect(x,y+h*.5-2,w,4,'#cbb38a');line([x-8,y+h+5],[x+w+8,y+h+5],'#a98455',7);}
   if(cottage){window(C-21,P+93,42,56);window(L+47,E+52,66,81);window(R-112,E+52,66,81);}else{window(L+44,E+55,64,75);window(R-106,E+55,64,75);}
   const dw=cottage?67:86,dx=C-dw/2,dy=B-128;const door=new Path2D();door.moveTo(dx,B);door.lineTo(dx,dy+18);door.quadraticCurveTo(C,dy-15,dx+dw,dy+18);door.lineTo(dx+dw,B);door.closePath();paint(door,grad(dx,dy,dx+dw,B,[[0,cottage?'#42867c':'#b98553'],[1,cottage?'#285d65':'#715339']]));g.save();g.clip(door);for(let x=dx+7;x<dx+dw;x+=10){line([x,dy],[x,B],'rgba(46,59,42,.23)',1.2);line([x+2,dy],[x+2,B],'rgba(224,224,174,.12)',1);}g.restore();g.strokeStyle='#65523a';g.lineWidth=5;g.stroke(door);dab(g,dx+dw-12,B-64,3.5,3.5,0,'#d6bd76');
   // A broad weathered threshold meets the path, rather than a hovering slab.
   paint(poly([[dx-10,B-1],[dx+dw+10,B-1],[dx+dw+19,B+12],[dx-19,B+12]]),grad(dx,B,dx,B+12,[[0,'#a79d83'],[1,'#c5b492']]));
   paint(poly([[dx-19,B+12],[dx+dw+19,B+12],[dx+dw+19,B+15],[dx-19,B+15]]),'#8c8064');
   line([dx-17,B+14],[dx+dw+17,B+14],'rgba(96,85,60,.35)',1.4);
  }
  architectureCache.set(kind,c);return c;
 }
 function architecture(g,kind,x,y,k,atmos,depth=0,lit=false){
  const shop=kind==='workshop',house=(shop||kind==='cottage')&&paintings.get(kind);
  if(house){
   // Align the threshold with the same door anchor at every distance.
   const w=k*(shop?1.13:1.29),h=w*house.height/house.width;
   g.save();g.translate(x+.5*k-(shop?.50:.477)*w,y-(shop?.988:.966)*h);g.scale(w,h);
   g.filter=`brightness(${.33+.70*atmos.light}) saturate(${.66+.31*atmos.day})`;
   g.drawImage(house,0,0,1,1);g.filter='none';
   if(lit&&atmos.day<.65){
    g.globalCompositeOperation='screen';g.globalAlpha=1-atmos.day/.65;
    for(const [cx,cy,r] of shop?[[.19,.71,.10],[.808,.71,.10]]:[[.247,.70,.106],[.707,.70,.106],[.482,.343,.047]]){
     const glow=g.createRadialGradient(cx,cy,0,cx,cy,r);
     glow.addColorStop(0,'#ffda88');glow.addColorStop(.58,'#ed933d');glow.addColorStop(1,'rgba(251,161,42,0)');
     g.fillStyle=glow;g.fillRect(cx-r,cy-r,r*2,r*2);
    }
   }
   g.restore();return true;
  }
  const c=buildingCel(kind);const scale=k/400;g.save();g.translate(x-72*scale,y-600*scale);g.scale(scale,scale);
  g.filter=`brightness(${.39+.65*atmos.light}) saturate(${.8+.43*atmos.day})`;g.drawImage(c,0,0);g.filter='none';
  // Only the local full-state projection can supply fixture information. No public
  // request for interior state is made, and the painted glass never implies occupancy.
  if(lit&&atmos.day<.65&&(kind==='cottage'||kind==='workshop')){const windows=kind==='cottage'?[[119,432,66,81],[360,432,66,81]]:[[116,435,64,75],[366,435,64,75]];for(const [wx,wy,ww,wh] of windows){g.save();g.beginPath();g.rect(wx,wy,ww,wh);g.clip();g.globalAlpha=(1-atmos.day)*.8;const glow=g.createRadialGradient(wx+ww*.5,wy+wh*.55,1,wx+ww*.5,wy+wh*.55,ww);glow.addColorStop(0,'#ffda87');glow.addColorStop(1,'#c78a45');g.fillStyle=glow;g.fillRect(wx,wy,ww,wh);g.globalAlpha=.8;g.fillStyle='#796046';g.fillRect(wx+ww*.5-2,wy,4,wh);g.fillRect(wx,wy+wh*.5-2,ww,4);g.restore();}}
  // Haze is applied only to the silhouette, not a rectangular patch of the landscape.
  if(depth){g.globalAlpha=depth*.25;g.filter=`brightness(${.45+.62*atmos.light}) saturate(.35)`;g.drawImage(c,0,0);g.filter='none';}g.restore();
 }
 // Original transparent cumulus painting; projected weather still controls brightness and opacity.
 function cloud(g,x,y,w,h,a,seed,opacity=1){const im=paintings.get('cloud');if(!im)return false;
  if(a.day<=.06)return true;g.save();g.translate(x,y);if(seed%2)g.scale(-1,1);
  g.globalAlpha=opacity*(a.rain?.46:.89)*(.24+.76*a.day);g.filter=`brightness(${a.rain?.72:.82+.20*a.light}) saturate(${a.rain?.46:.75+.25*a.day})`;
  g.drawImage(im,-w/2,-h/2,w,h);g.restore();return true;
 }
 // One large original painterly cloud bank rather than four identical puffs.
 // The partially transparent margins are part of the painting. Lighting,
 // opacity and placement are illustrative, driven only by the actual sky.
 function cloudbank(g,x,y,w,h,a,flip=false,opacity=1){
  const im=paintings.get('cloudbank');if(!im)return false;
  if(a.day<=.035)return true;
  g.save();g.translate(x,y);if(flip)g.scale(-1,1);
  g.globalAlpha=opacity*(a.rain?.65:.93)*(.18+.82*a.day);
  g.filter=`brightness(${a.rain?.63+.18*a.day:.62+.42*a.day}) saturate(${a.rain?.42:.75+.28*a.twilight})`;
  g.drawImage(im,-w/2,-h/2,w,h);g.restore();return true;
 }
 // Neutral gouache underpainting. Callers clip it to mapped/illustrative relief;
 // no flora, fauna or fixed objects appear in this texture. The season and
 // day/night tones below it remain the base color.
 function pigment(g,x,y,w,h,a,strength=.65){const im=paintings.get('pigment');if(!im)return;
  g.save();g.globalCompositeOperation='soft-light';g.globalAlpha=strength*(.35+.65*a.day);g.filter='saturate(.25) contrast(1.16)';g.drawImage(im,x,y,w,h);g.restore();
 }
 // Original abstract ground pigment: never a baked map or plant census.
 // Spring/summer receive chromatic paint; autumn gets a warmer hue, winter
 // gets luminosity-only underpainting so the seasonal base remains dominant.
 // The caller clips every mark to its existing terrain or soil silhouette.
 function terrainPaint(g,x,y,w,h,a,season,strength=1){
  const im=paintings.get('terrain');if(!im)return false;
  g.save();
  const dormant=season==='winter',autumn=season==='autumn';
  g.globalAlpha=strength*(dormant?.72:.79);
  if(dormant){
   g.globalCompositeOperation='soft-light';
   g.filter='grayscale(1) contrast(1.22)';
  }else{
   g.filter=`brightness(${.36+.68*a.light}) saturate(${a.rain?.57:autumn?.73:.82+.12*a.day})${autumn?' hue-rotate(-33deg)':''}`;
  }
  g.drawImage(im,x,y,w,h);g.restore();return true;
 }
 // A continuous north-facing illustrative view for the cottage glass.
 // Only the simulated clock advances these layers. No per-frame drift or new weather state.
 function cloudPlan(minute,day,rain){
  const time=(day-1)*1440+minute;
  const wave=.5+.5*Math.cos((minute-810)*Math.PI/360+.44*Math.sin(time*Math.PI/3600));
  return {bank:rain?.95:.04+.94*wave*wave,drift:Math.sin(time*Math.PI/720)*115,
          lift:24*Math.sin(time*Math.PI/360)};
 }
 function skyPaint(g,a,minute=720,day=1,box=[800,120,1700,480],flip=false){
  const [x,y,w,h]=box,plan=cloudPlan(minute,day,a.rain);
  const bank=paintings.has('cloudbank'),puffs=paintings.has('cloud');
  if(!bank&&!puffs)return false;
  const weight=puffs?plan.bank:1;
  if(bank)cloudbank(g,x+plan.drift,y+plan.lift,w,h,a,flip,weight);
  if(puffs){
   const opacity=bank?1-.92*weight:1;
   for(const [i,[cx,cy,cw,ch]] of [[145,112,365,140],[531,195,456,170],[1020,84,570,222],[1480,155,410,153]].entries()){
    cloud(g,cx+plan.drift*(.65+.13*i),cy+plan.lift*Math.cos(i),cw,ch,a,i,opacity);
   }
  }
  return true;
 }
 function arch(g,x,y,k,right,season,a){
  const im=paintings.get(season==='winter'?'archBare':'arch');
  if(!im)return false;
  g.save();g.translate(x,y);g.scale(right?-1:1,1);
  const hue=season==='autumn'?-45:season==='summer'?9:0;
  g.filter=`brightness(${.29+.71*a.light}) saturate(${a.rain?.72:1.04}) hue-rotate(${hue}deg)`;
  const w=k*1.5;
  g.drawImage(im,-.226*w,-.97*k,w,k);g.restore();return true;
 }
 function surfaceWash(g,kind,y,a,season,amount){
  const im=paintings.get(kind);if(!im||!amount)return;
  g.save();g.globalAlpha=amount;
  g.filter=`brightness(${.27+.77*a.light}) saturate(${season==='winter'?.28:a.rain?.58:.94})`;
  g.drawImage(im,0,y,1600,900-y);g.restore();
 }
 function windowVista(scene,season,raining,minute=720,day=1){
  const W=1000,H=420,c=surface(W,H),g=c.getContext('2d'),sun=scene.sun;
  const a=TerrainArt.atmosphere(sun.altitude,sun.azimuth,0,raining,W,H);
  const palette=palettes[season]||palettes.spring;
  const shade=(rgb,depth=0)=>color(rgb.map((v,i)=>v*(.30+.70*a.light)*(1-depth)+a.haze[i]*depth));
  let bg=g.createLinearGradient(0,0,0,H*.68);bg.addColorStop(0,a.top);bg.addColorStop(1,a.horizon);g.fillStyle=bg;g.fillRect(0,0,W,H);
  if(a.alt>0&&a.sx>=0&&a.sx<=W&&!a.rain){let glow=g.createRadialGradient(a.sx,a.sy,0,a.sx,a.sy,65);glow.addColorStop(0,'#fff0b7aa');glow.addColorStop(1,'#fff0b700');g.fillStyle=glow;g.fillRect(a.sx-65,a.sy-65,130,130);}
  const bands=TerrainArt.ridges(scene.map,'home:cottage',0,W,4);
  bands.forEach((points,j)=>{g.beginPath();g.moveTo(0,H);for(const [x,y] of points)g.lineTo(x,y*.58);g.lineTo(W,H);g.closePath();let gr=g.createLinearGradient(0,(334+j*59)*.58,0,H);gr.addColorStop(0,shade(palette[2],.67-j*.16));gr.addColorStop(1,shade(palette[1],.43-j*.12));g.fillStyle=gr;g.fill();g.save();g.clip();pigment(g,0,(334+j*59)*.58,W,H-(334+j*59)*.58+40,a,.38+j*.06);if(j===bands.length-1)terrainPaint(g,0,(334+j*59)*.58-24,W,H-(334+j*59)*.58+24,a,season,.42);g.restore()});
  // Fine ground pigment and soft cloud forms establish distance without invented plants.
  const brush=rng(9024);g.save();g.scale(W/1600,.58);const painted=skyPaint(g,a,minute,day,[680,125,1600,480],false);g.restore();if(!painted)for(let i=0;i<5;i++){const x=brush()*W,y=25+brush()*105,r=38+brush()*75;
   if(cloud(g,x,y,r*3.4,r*1.25,a,i))continue;
   if(a.day>.1){const cloud=g.createRadialGradient(x,y,0,x,y,r);cloud.addColorStop(0,`rgba(243,239,215,${.22*a.day})`);cloud.addColorStop(1,'rgba(243,239,215,0)');g.save();g.translate(x,y);g.scale(1,.32);g.translate(-x,-y);g.fillStyle=cloud;g.fillRect(x-r,y-r,2*r,2*r);g.restore();}}
  for(let i=0;i<2200;i++){let y=275+brush()*145,x=brush()*W,q=(y-275)/145;dab(g,x,y,1+brush()*6*q,.3+brush()*1.3*q,0,i%2?'rgba(235,224,170,.12)':'rgba(29,61,40,.12)');}
  const slots=TerrainArt.woodlandSlots(scene.map,'home:cottage',0,W),cover=Math.max(0,Math.min(1,scene.canopy))*Math.min(1,scene.oak_count/3);
  const visible=slots.slice(0,Math.round(Math.min(slots.length,50)*cover)).sort((a,b)=>b.distance-a.distance);
  for(const t of visible){const depth=Math.max(0,Math.min(1,t.distance/175));draw(g,season,'oak',t.x,282+70*(1-depth),Math.min(195,4900/t.distance),t.seed,a,.12+.35*depth);}
  const r=rng(5561);for(let i=0;i<Math.min(100,scene.fern_count*6);i++){let x=r()*W,y=338+r()*85;if(x>245&&x<755&&r()>.38)continue;draw(g,season,'fern',x,y,24+(y-338)*.85,i,a,.1);}
  return c;
 }
 return Object.freeze({cloudPlan,skyPaint,arch,surfaceWash,draw,cel,architecture,buildingCel,cloud,cloudbank,pigment,terrainPaint,windowVista,ready,revision:()=>artRevision});
})();
