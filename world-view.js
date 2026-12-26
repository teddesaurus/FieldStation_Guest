'use strict';
// Artistic viewpoints, not a literal terrain projection. Read-only API client.
const $=id=>document.getElementById(id), canvas=$('scene'), ctx=canvas.getContext('2d');
function closeURL(site){
 const patch=({'home:cottage':'woodland:edge','home:workshop':'meadow:edge','home:greenhouse':'garden:bed_a'})[site]||site;
 return './close.html?site='+encodeURIComponent(patch)+'&from='+encodeURIComponent(site);
}
const views=[['meadow:dry_rise','Hill overlook'],['woodland:edge','Woodland edge'],['pond:shore','Pond bank'],['wetland:edge','Wetland boardwalk'],['home:greenhouse','Greenhouse approach'],['home:cottage','Cottage exterior'],['home:workshop','Workshop path'],['woodland:glade','Sky clearing']];
for(const [id,label] of views){const o=document.createElement('option');o.value=id;o.textContent=label;$('view').append(o)}
let residentView=null,residentVerified=-Infinity,residentEpoch=0,residentBusy=false,state=null,map=null,survey=null,site=views[0][0],stale=false,busy=false,requestId=0,still=matchMedia('(prefers-reduced-motion: reduce)').matches;
// A deep link chooses a camera viewpoint; no simulated actor moves.
if(typeof location!=='undefined'){
 const requested=new URLSearchParams(location.search).get('site');
 const found=views.find(v=>v[0]===requested);
 if(found){site=found[0];$('view').value=site;$('place').textContent=found[1];
  const link=$('close-link');if(link)link.href=closeURL(site);}
}
const clamp=(v,a=0,b=1)=>Math.max(a,Math.min(b,v));
function random(seed){let n=seed>>>0;return()=>{n=(Math.imul(n,1664525)+1013904223)>>>0;return n/4294967296}}
function mix(a,b,t){return `rgb(${a.map((v,i)=>Math.round(clamp(v+(b[i]-v)*clamp(t),0,255))).join(',')})`}
// The painted landscape uses a fixed design space, scaled to the viewport.
// Static scenery is cached; only water, weather, birds and a few blades animate.
const W=1600,H=900,TAU=Math.PI*2;
const layer=document.createElement('canvas');layer.width=W;layer.height=H;
let paintKey='',atmos=null,season='spring',g=ctx,signatureState=null,visualSignature='',shoreForeground=null;
function landscapeSignature(s){if(signatureState!==s){signatureState=s;visualSignature=JSON.stringify([s?.tick??-1,s?.environment?.canopy,s?.environment?.aquatic?.pond?.clarity,s?.environment?.aquatic?.wetland?.clarity,s?.rain_mm,s?.environment?.sky?.sun,s?.environment?.sky?.moon,exteriorLights(s,'cottage'),exteriorLights(s,'workshop'),['woodland','meadow','garden','wetland','pond'].map(h=>[floraCounts(h),floraCounts(h,true)])]);}return visualSignature;}
function gradient(x,y,x2,y2,stops){const a=g.createLinearGradient(x,y,x2,y2);for(const [p,c] of stops)a.addColorStop(p,c);return a}
function radial(x,y,r,stops){const a=g.createRadialGradient(x,y,0,x,y,r);for(const [p,c] of stops)a.addColorStop(p,c);return a}
function fill(path,c){g.fillStyle=c;g.fill(path)}
function stroke(path,c,width=1){g.strokeStyle=c;g.lineWidth=width;g.lineCap='round';g.lineJoin='round';g.stroke(path)}
function oval(x,y,rx,ry,c){const p=new Path2D();p.ellipse(x,y,Math.max(.01,rx),Math.max(.01,ry),0,0,TAU);fill(p,c)}
function box(x,y,w,h,c){g.fillStyle=c;g.fillRect(x,y,w,h)}
// A radial pigment wash in elliptical coordinates, with genuinely feathered
// edges at all angles (rather than clipping a circular gradient to an oval).
function washOval(x,y,rx,ry,stops){if(rx<=0||ry<=0)return;g.save();g.translate(x,y);g.scale(rx,ry);box(-1,-1,2,2,radial(0,0,1,stops));g.restore()}
let paperGrain=null;
function grain(){
 if(!paperGrain){paperGrain=document.createElement('canvas');paperGrain.width=256;paperGrain.height=256;const q=paperGrain.getContext('2d'),r=random(9107),im=q.createImageData(256,256);for(let i=0;i<im.data.length;i+=4){const v=Math.round(92+r()*116);im.data[i]=v;im.data[i+1]=v;im.data[i+2]=v;im.data[i+3]=255;}q.putImageData(im,0,0)}
 g.save();g.globalAlpha=.17;g.globalCompositeOperation='soft-light';g.fillStyle=g.createPattern(paperGrain,'repeat');g.fillRect(0,0,W,H);g.restore();
}
function shape(points){const p=new Path2D();points.forEach(([x,y],i)=>i?p.lineTo(x,y):p.moveTo(x,y));p.closePath();return p}
function curve(x,y,x1,y1,x2,y2,x3,y3){const p=new Path2D();p.moveTo(x,y);p.bezierCurveTo(x1,y1,x2,y2,x3,y3);return p}
const palettes={spring:{grass:[112,179,93],leaf:[42,137,84],dry:[230,196,117]},summer:{grass:[132,176,67],leaf:[34,122,73],dry:[238,195,97]},autumn:{grass:[197,150,76],leaf:[211,119,53],dry:[222,159,96]},winter:{grass:[156,175,185],leaf:[99,126,141],dry:[206,190,161]}};
function tone(c,depth=0){const a=atmos;const dusk=a.twilight*(1-a.rain);const v=c.map((n,i)=>n*(.27+.77*a.light)+[28,29,65][i]*(1-a.light)+[34,8,9][i]*dusk);return mix(v,a.haze,clamp(depth))}
function shadow(x,y,rx,ry){g.save();g.translate(x-atmos.dir*rx*.33,y+2);g.scale(rx,ry);oval(0,0,1,1,radial(0,0,1,[[0,`rgba(37,47,83,${.27+.12*atmos.light})`],[.55,'rgba(37,47,83,.18)'],[1,'rgba(37,47,83,0)']]));g.restore()}
function treeArt(x,y,k,seed,depth){
 // Ground pigments under the existing crown anchor it to the terrain;
 // these washes create no additional plants or ecological records.
 const opacity=(.20+.10*atmos.day)*(1-depth*.48);
 washOval(x-atmos.dir*k*.13,y-1,k*.47,k*.09,[[0,`rgba(57,59,37,${opacity})`],[.53,`rgba(60,68,36,${opacity*.55})`],[1,'rgba(60,68,36,0)']]);
 shadow(x,y,k*.24,k*.047);
 if(site.startsWith('woodland')&&k>=880&&LandscapeArt.arch(g,x,y,k,x>800,season,atmos))return;
 LandscapeArt.draw(g,season,'oak',x,y,k,seed,atmos,depth);
}
// Decorative cottage window boxes: visual only; never added to the living census.
function cottageFlowers(x,y,k,depth){
 const r=random(753),colors=[[247,129,151],[255,216,93],[255,248,219],[172,137,214]];
 for(const u of [.1175,.72]){
  const left=x+k*(u-.027),top=y-k*.205,w=k*.20,h=k*.063;
  // Subtle shadow below the sill and a tapered wooden planter.
  box(left+k*.008,top+k*.009,w,k*.066,tone([111,101,77],depth));
  fill(shape([[left,top],[left+w,top],[left+w-k*.014,top+h],[left+k*.014,top+h]]),gradient(left,top,left,top+h,[[0,tone([147,104,65],depth)],[1,tone([102,73,49],depth)]]));
  box(left-k*.006,top-k*.006,w+k*.012,k*.013,tone([171,132,84],depth));
  for(let i=0;i<12;i++){
   const xx=left+w*(.06+.88*r()),base=top-k*.004,stem=k*(.030+r()*.054),dx=(r()-.5)*k*.025,yy=base-stem;
   stroke(curve(xx,base,xx,base-stem*.45,xx+dx,yy+stem*.3,xx+dx,yy),tone([66,111,55],depth),Math.max(.6,k*.0035));
   oval(xx-k*.008,base-stem*.37,k*.013,k*.005,tone([83,132,66],depth));
   oval(xx+k*.008,base-stem*.56,k*.012,k*.005,tone([101,144,72],depth));
   const radius=k*(.009+r()*.004),c=tone(colors[i%colors.length],depth);
   for(let j=0;j<5;j++){const a=j*TAU/5;oval(xx+dx+Math.cos(a)*radius*.65,yy+Math.sin(a)*radius*.65,radius*.52,radius*.52,c)}
   oval(xx+dx,yy,radius*.38,radius*.38,tone([190,147,64],depth));
  }
 }
}
// Fixture state is available only on the operator's full-state projection. Never fetch
// private endpoints from this shared renderer, and never infer light from resident activity.
function exteriorLights(s,kind){return !!s?.home?.objects?.some(o=>o.structure===kind&&['studio','workroom'].includes(o.room)&&o.state?.on===true&&(o.affordance==='light'||o.id==='hearth-fireplace'));}
// The ground footprint uses the architecture cel's front width (400), side
// depth (88) and recession (52), rather than an unrelated oval below the facade.
function building(x,y,k,kind,depth=0){
 const a=atmos,contact=(.34+.14*a.day)*(1-depth*.6);
 const footprint=shape([[x,y],[x+k,y],[x+k*1.22,y-k*.13],[x+k*.22,y-k*.13]]);
 // Soft cast shadow and soil-toned pigment around the footing. Contact is
 // fixed to the wall; the diffuse cast shadow shifts with the sun.
 const shift=-a.dir*k*(.15+.12*(1-a.day))*(1-a.rain*.65);
 washOval(x+k*.59+shift,y-k*.045,k*.82,k*.20,[[0,`rgba(42,60,45,${contact*.74})`],[.52,`rgba(45,70,42,${contact*.36})`],[1,'rgba(53,73,44,0)']]);
 g.save();g.filter=`blur(${Math.max(1,k*.018)}px)`;fill(footprint,`rgba(34,48,31,${contact})`);
 stroke(footprint,`rgba(57,58,36,${contact*.68})`,k*.072);g.restore();
 // A close footing seam follows both front and side, including the far corner.
 const seam=new Path2D();seam.moveTo(x-k*.006,y+k*.004);seam.lineTo(x+k,y+k*.004);seam.lineTo(x+k*1.22,y-k*.13);
 g.save();g.filter=`blur(${Math.max(.7,k*.004)}px)`;stroke(seam,`rgba(43,48,30,${contact*.82})`,Math.max(1.5,k*.023));g.restore();
 const painted=LandscapeArt.architecture(g,kind,x,y,k,a,depth,exteriorLights(state,kind));if(!painted&&kind==='cottage')cottageFlowers(x,y,k,depth);
 // Small, irregular marks soften the hard foundation/ground boundary. Pure
 // texture, not new specimens, and the door and path remain unobstructed.
 const rr=random(219+Math.round(x)),door=x+k*.5;
 for(let i=0;i<32;i++){
  const xx=x+k*(.018+rr()*.964),yy=y+k*(.005+rr()*.040);
  if(Math.abs(xx-door)<k*.18)continue;
  oval(xx,yy,Math.max(.6,k*(.004+rr()*.014)),Math.max(.4,k*(.002+rr()*.004)),i%3===0?`rgba(158,133,87,${.18*a.light})`:`rgba(63,76,42,${.20*a.light})`);
 }
}
// Ground-plane paths end at a real visual anchor rather than the skyline.
function trail(board=false,anchor=[750,625],end=800,far=7,near=170,drawPath=true){
 const [x,y]=anchor,depth=H-y, bend=site==='woodland:glade'?-95:85,p=new Path2D();
 if(board){p.moveTo(x-far,y);p.bezierCurveTo(x+bend-far,y+depth*.30,end-near*.50,y+depth*.64,end-near,H);
  p.lineTo(end+near,H);p.bezierCurveTo(end+near*.50,y+depth*.64,x+bend+far,y+depth*.30,x+far,y);p.closePath();}
 else{
  const edge=sign=>Array.from({length:65},(_,i)=>{const t=i/64,u=1-t;
   const turn=site==='meadow:dry_rise'?Math.sin(t*Math.PI*2)*63:site==='woodland:edge'?Math.sin(t*Math.PI*2)*78*(1-t):0;
   const xx=u*u*u*x+3*u*u*t*(x+bend)+3*u*t*t*end+t*t*t*end+turn;
   const yy=u*u*u*y+3*u*u*t*(y+depth*.30)+3*u*t*t*(y+depth*.64)+t*t*t*H;
   const width=far+(near-far)*(.55*t+.45*t*t),rough=(Math.sin(i*.59)+.45*Math.sin(i*2.24))*Math.min(1.8,width*.045);
   return [xx+sign*(width+rough),yy]});
  const pts=[...edge(-1),...edge(1).reverse()];pts.forEach(([px,py],i)=>i?p.lineTo(px,py):p.moveTo(px,py));p.closePath();
 }
 if(!drawPath)return p;
 if(board){g.save();g.translate(0,7);fill(p,'rgba(41,59,48,.28)');g.restore()}else stroke(p,'rgba(120,119,75,.24)',5);
 fill(p,gradient(0,y,0,H,[[0,tone([172,164,120],.22)],[1,tone(board?[169,139,95]:[214,168,120])]]));
 g.save();g.clip(p);const r=random(199);if(board){for(let i=0;i<26;i++){let q=i/25,yy=y+depth*q*q;stroke(curve(0,yy,500,yy-2,1100,yy+2,W,yy),tone([102,88,67]),.8+q*2.8)}}else{for(let i=0;i<1450;i++){let yy=y+r()*depth,xx=r()*W;const q=(yy-y)/depth;oval(xx,yy,.5+r()*2.5*q,.3+r()*1.5*q,i%2?'rgba(106,88,56,.20)':'rgba(255,238,183,.22)')}
 for(let i=0;i<34;i++){const yy=y+r()*depth,xx=x+(end-x)*(yy-y)/depth+(r()-.5)*near*1.8,rx=12+r()*42;washOval(xx,yy,rx,rx*.20,[[0,i%2?'rgba(116,86,59,.13)':'rgba(252,224,174,.22)'],[1,'rgba(166,135,93,0)']])}}g.restore();return p;
}
// Nearby buildings use a consistent left/right arrangement within each illustrated view.
const structuresByView={
 'home:cottage':[[430,665,345,'cottage',0],[1130,622,150,'workshop',.20]],
 'home:workshop':[[215,610,170,'cottage',.22],[810,665,290,'workshop',0]],
 'home:greenhouse':[[415,650,300,'greenhouse',0],[1120,644,155,'shed',.12]],
 'meadow:dry_rise':[]
};
function doorAnchor(b){return [b[0]+b[2]*.50,b[1]-b[2]*.006]}
function treeClear(x,y,k,b){
 const [bx,by,bk]=b;
 // A canopy can overlap a roof visually when the tree's ROOT is behind the
 // building. Reject the foundation footprint and trees that would be in
 // front of the facade, rather than lopping off whole crowns behind it.
 if(y<by-bk*.13-5)return true;
 if(y<by+5)return x<bx-9||x>bx+bk*1.22+9;
 return x+k*.45<bx-8||x-k*.45>bx+bk*1.22+8;
}
function footpath(a,b,wa,wb,bend,seed,drawPath=true){
 const r=random(seed),points=[],left=[],right=[];
 // Cubic with vertical tangents at doors; the path travels out into the yard before turning.
 const c=[a,[a[0],a[1]+bend],[b[0],b[1]+bend],b];
 for(let i=0;i<=48;i++){const t=i/48,u=1-t;const x=u*u*u*c[0][0]+3*u*u*t*c[1][0]+3*u*t*t*c[2][0]+t*t*t*c[3][0],y=u*u*u*c[0][1]+3*u*u*t*c[1][1]+3*u*t*t*c[2][1]+t*t*t*c[3][1];points.push([x,y]);}
 for(let i=0;i<points.length;i++){const t=i/48,[x,y]=points[i],a=points[Math.max(0,i-1)],b=points[Math.min(48,i+1)],dx=b[0]-a[0],dy=b[1]-a[1],d=Math.hypot(dx,dy)||1,w=(wa*(1-t)+wb*t)*(1-.28*Math.sin(t*Math.PI))*(1+Math.sin(t*19)*.055);left.push([x-dy/d*w,y+dx/d*w]);right.push([x+dy/d*w,y-dx/d*w]);}
 const path=shape([...left,...right.reverse()]);if(!drawPath)return {path,points};stroke(path,tone([134,135,87]),2.5);fill(path,gradient(0,Math.min(a[1],b[1]),0,H,[[0,tone([174,163,111],.10)],[1,tone([218,178,127])]]));
 g.save();g.clip(path);for(let i=0;i<950;i++){const x=r()*W,y=580+r()*320;oval(x,y,.6+r()*2,.4+r(),i%2?'rgba(95,76,48,.16)':'rgba(255,242,202,.24)')}g.restore();return {path,points};
}
// Joined paths share pigment and edge treatment; paint all outlines first,
// then every interior, erasing the false boundary at each junction.
function connectedPaths(paths){
 const top=site==="meadow:dry_rise"?480:565;
 const paint=gradient(0,top,0,H,[[0,tone([166,155,119],.14)],[.38,tone([205,178,137])],[.72,tone([190,151,115])],[1,tone([216,178,135])]]);
 for(const p of paths)stroke(p,'rgba(116,104,66,.28)',3.5);
 for(const p of paths){fill(p,paint);g.save();g.clip(p);LandscapeArt.pigment(g,0,top,W,H-top,atmos,.83);g.restore();}
 const r=random(1849);
 for(let i=0;i<2100;i++){const x=r()*W,y=top+r()*(H-top),q=(y-top)/(H-top);if(paths.some(p=>g.isPointInPath(p,x,y)))oval(x,y,.5+r()*2.2*q,.3+r()*1.2*q,i%2?'rgba(100,83,51,.14)':'rgba(255,241,186,.19)');}
}
function shrub(x,y,k,seed,depth=0){shadow(x,y,k*.45,k*.08);LandscapeArt.draw(g,season,'shrub',x,y,k,seed,atmos,depth)}
function tuft(x,y,k,kind,seed,depth=0){LandscapeArt.draw(g,season,kind,x,y,k,seed,atmos,depth)}
function fernArt(x,y,k,seed){LandscapeArt.draw(g,season,'fern',x,y,k,seed,atmos)}
let floraSnapshot=null,floraCache=new Map();
function floraCounts(hab,flowering=false){if(floraSnapshot!==state){floraSnapshot=state;floraCache.clear()}const cacheKey=hab+':'+flowering;if(floraCache.has(cacheKey))return floraCache.get(cacheKey);const b=state?.biosphere||{},key=flowering?'flower_species_counts':'plant_species_counts';if(b[key]){const counts=b[key][hab]||{};floraCache.set(cacheKey,counts);return counts;}const counts={};for(const o of b.organisms||[]){if(o.guild==='plant'&&o.habitat===hab&&(!flowering||o.flowering))counts[o.species]=(counts[o.species]||0)+1;}floraCache.set(cacheKey,counts);return counts;}

function waterShape(wet){const p=new Path2D();if(wet){p.moveTo(0,642);p.bezierCurveTo(330,604,535,590,760,600);p.bezierCurveTo(1120,573,1400,606,1600,646);p.lineTo(1600,900);p.lineTo(0,900)}else{p.moveTo(0,690);p.bezierCurveTo(118,642,390,587,672,592);p.bezierCurveTo(1100,562,1435,614,1600,674);p.lineTo(1600,900);p.lineTo(0,900)}p.closePath();return p}
function pondBank(){const p=new Path2D();p.moveTo(0,813);p.bezierCurveTo(265,773,440,885,770,865);p.bezierCurveTo(1110,844,1390,795,1600,762);p.lineTo(1600,H);p.lineTo(0,H);p.closePath();return p}
function wetIslands(){return [[100,687,185,56],[385,789,210,75],[1310,670,200,48],[1515,852,240,75]]}
function boardwalkPath(){const [x,y]=[750,594],depth=H-y,p=new Path2D();p.moveTo(x-8,y);p.bezierCurveTo(x+85-8,y+depth*.30,800-65,y+depth*.64,670,H);p.lineTo(930,H);p.bezierCurveTo(865,y+depth*.64,x+85+8,y+depth*.30,x+8,y);p.closePath();return p}
function waterExclusions(wet){if(!wet)return [pondBank()];const paths=wetIslands().map(([x,y,rx,ry])=>{const p=new Path2D();p.ellipse(x,y,rx,ry,0,0,TAU);return p});paths.push(boardwalkPath());return paths}
function shoreLine(wet){const p=new Path2D();if(wet){p.moveTo(0,642);p.bezierCurveTo(330,604,535,590,760,600);p.bezierCurveTo(1120,573,1400,606,1600,646)}else{p.moveTo(0,690);p.bezierCurveTo(118,642,390,587,672,592);p.bezierCurveTo(1100,562,1435,614,1600,674)}return p}
function nearShore(){const p=new Path2D();p.moveTo(0,813);p.bezierCurveTo(265,773,440,885,770,865);p.bezierCurveTo(1110,844,1390,795,1600,762);return p}
// Atmospheric underpainting: washes and broken brushwork are paint, not
// weather readings or added organisms. Each pass is cached with the terrain.
function reverieSky(a){
 const day=a.day, dusk=a.twilight*(1-a.rain);
 const top=mix([16,23,58],a.rain?[69,100,125]:[55,119,171],day);
 const middle=mix([39,43,87],a.rain?[132,163,174]:[133,190,209],day);
 const low=mix([65,65,110],a.rain?[187,199,198]:[239,216,187],clamp(.64*day+.46*dusk));
 box(0,0,W,H,gradient(0,0,0,510,[[0,top],[.40,middle],[.75,low],[1,a.horizon]]));
 const x=clamp(a.sx,-180,W+180);
 if(a.alt>-12&&!a.rain){
  washOval(x,Math.max(130,a.sy),780,300,[[0,`rgba(255,204,169,${.28*dusk+.10*day})`],[.45,`rgba(228,180,209,${.16*dusk+.04*day})`],[1,'rgba(203,175,214,0)']]);
 }
 // Cool sky pigment opposite the sun, tapering before the horizon.
 washOval(a.sx<W/2?W:0,45,860,410,[[0,`rgba(97,102,170,${.21*day+.09*dusk})`],[1,'rgba(108,117,179,0)']]);
}
function fieldGlazes(a,p,ground){
 const r=random(13921+views.findIndex(v=>v[0]===site)*91);
 const winter=season==='winter',autumn=season==='autumn';
 g.save();g.clip(ground);
 // Broad complementary watercolor masses, then broken dry-brush strokes.
 // Keep every mark on the already defined ground plane.
 for(let i=0;i<49;i++){
  const x=r()*W,y=554+r()*356,k=65+r()*270,q=(y-550)/350;
  const color=i%3===0?(winter?'201,214,224':autumn?'243,191,118':'230,222,141'):
              i%3===1?(winter?'82,119,160':autumn?'111,89,118':'43,113,117'):
              winter?'153,170,199':autumn?'184,133,99':'103,176,111';
  const alpha=(.12+.11*q)*(.35+.65*a.light);
  washOval(x,y,k,k*(.15+.12*r()),[[0,`rgba(${color},${alpha})`],[.58,`rgba(${color},${alpha*.35})`],[1,`rgba(${color},0)`]]);
 }
 for(let i=0;i<840;i++){
  const y=555+Math.pow(r(),.77)*345,x=r()*W,q=(y-550)/350,l=2+r()*(6+29*q);
  const color=i%3===0? 'rgba(255,239,181,.10)':i%3===1?'rgba(38,81,94,.10)':'rgba(118,153,104,.10)';
  const line=curve(x,y,x+l*.30,y-1-q*1.5,x+l*.8,y+q*1.5,x+l,y);
  stroke(line,color,.55+q*(.7+r()*2.2));
 }
 g.restore();
}
function horizonWash(a){
 // The pale gauze lies behind nearer ground, vegetation and buildings.
 const alpha=(.10+.07*a.day+.08*a.rain+.06*a.twilight);
 box(0,245,W,310,gradient(0,245,0,555,[[0,'rgba(220,218,220,0)'],[.40,`rgba(220,215,229,${alpha*.42})`],[.72,`rgba(238,217,201,${alpha})`],[1,'rgba(225,217,202,0)']]));
}
function waterBrush(a,wet,clarity){
 const r=random(wet?8107:8112);
 // Broken horizontal pigment, mirror the daylight colors and leave the
 // water mask and near-bank occlusion to the caller.
 for(let i=0;i<175;i++){
  const y=590+r()*310,x=r()*W,q=(y-590)/310,l=14+r()*(25+84*q);
  const alpha=(.025+.085*r())*(.42+.58*a.light);
  const c=i%3===0?`rgba(255,225,184,${alpha*(1-a.rain*.5)})`:i%3===1?`rgba(132,170,194,${alpha})`:`rgba(37,88,124,${alpha})`;
  stroke(curve(x,y,x+l*.22,y-1-q*2,x+l*.78,y+1.5,x+l,y),c,1+q*(1.5+r()*3));
 }
 if(a.alt>-7&&!a.rain&&a.sx>=0&&a.sx<=W){
  washOval(a.sx,725,240+140*a.twilight,160,[[0,`rgba(253,217,174,${.18*clarity*(a.day+.5*a.twilight)})`],[1,'rgba(231,201,174,0)']]);
 }
}
function paint(){shoreForeground=null;g=layer.getContext('2d');const a=atmos,p=palettes[season],rand=random(637+views.findIndex(v=>v[0]===site)*103),wet=site==='wetland:edge',water=wet||site==='pond:shore',forest=site.startsWith('woodland');reverieSky(a);if(a.alt>0){oval(a.sx,a.sy,210,210,radial(a.sx,a.sy,210,[[0,`rgba(255,227,160,${.25*(1-a.rain)})`],[1,'rgba(255,227,160,0)']]));oval(a.sx,a.sy,27,27,`rgba(255,234,177,${1-a.rain*.75})`)}const celestial=state?.environment?.sky;if(celestial){for(const star of (a.alt< -6&&!a.rain?celestial.stars||[]:[])){const [x,y]=a.project(star);if(y>=0&&y<470)oval(x,y,1.8,1.8,'rgba(241,242,230,.85)')}const m=celestial.moon;if(m?.altitude>0&&!a.rain){const [x,y]=a.project(m),r=19;g.save();const c=new Path2D();c.arc(x,y,r,0,TAU);g.clip(c);const phase=m.phase;const cut=Math.cos(phase*TAU);const crescent=new Path2D();crescent.arc(x,y,r,0,TAU);crescent.moveTo(x+(phase<.5?-1:1)*r*(1-cut)+r,y);crescent.arc(x+(phase<.5?-1:1)*r*(1-cut),y,r,0,TAU);g.fillStyle='#e4e5d4';g.fill(crescent,'evenodd');g.restore()}}
const cloudShift=({'meadow:dry_rise':[760,120,1590,460],'woodland:edge':[890,120,1710,510],'pond:shore':[780,75,1740,440],'wetland:edge':[825,128,1820,500],'home:cottage':[680,125,1600,480],'home:workshop':[950,90,1690,460],'home:greenhouse':[760,100,1550,450],'woodland:glade':[785,90,1710,480]})[site]||[800,120,1700,480];
const cloudPainted=LandscapeArt.skyPaint(g,a,state?.minute,state?.day,cloudShift,TerrainArt.viewBearing(site)===180);
for(let i=0;i<(a.rain?7:4);i++){let x=(i+.15+rand()*.48)*W/(a.rain?7:4),y=52+rand()*178,rx=(i===0?68:104)+rand()*(i===0?83:133);const height=rx*(.84+rand()*.5);if(cloudPainted)continue;if(LandscapeArt.cloud(g,x,y,rx*2.55,height,a,i))continue;for(let j=0;j<18;j++){const xx=x+(rand()-.5)*rx*1.7,yy=y+(rand()-.5)*36,rr=18+rand()*rx*.4,alpha=(a.rain?.20:.28)*(.36+.64*a.day);washOval(xx,yy,rr,rr*(.27+rand()*.28),[[0,`rgba(${a.rain?'180,194,201':'255,244,224'},${alpha})`],[.45,`rgba(${a.rain?'180,194,201':'255,244,224'},${alpha*.57})`],[1,'rgba(222,231,229,0)']]);}}

box(0,210,W,345,gradient(0,210,0,555,[[0,'rgba(255,223,181,0)'],[1,`rgba(255,218,166,${a.twilight*.15*(1-a.rain)})`]]));
// Geographic relief is sampled from the metric grid where it exists; missing
// distant terrain stays illustrative. This is not a literal camera projection.
const bands=TerrainArt.ridges(map,site,TerrainArt.viewBearing(site),W,water?3:4,TerrainArt.viewFov(site));
for(const [j,points] of bands.entries()){
 const ridge=new Path2D();ridge.moveTo(0,H);ridge.lineTo(...points[0]);
 for(let i=1;i<points.length-1;i++){const [x,y]=points[i],next=points[i+1];ridge.quadraticCurveTo(x,y,(x+next[0])/2,(y+next[1])/2);}
 ridge.lineTo(...points[points.length-1]);ridge.lineTo(W,H);ridge.closePath();
 const yy=334+j*59;fill(ridge,gradient(0,yy-35,0,H,[[0,tone(j<2?[119+j*11,136+j*13,188-j*15]:p.grass,(4-j)*.15+.07)],[.38,tone(j<2?[105+j*15,156+j*10,175-j*13]:p.grass.map(n=>n*.95),(4-j)*.10)],[1,tone(p.grass.map(n=>n*.73),(4-j)*.10)]]));
 g.save();g.clip(ridge);LandscapeArt.pigment(g,0,yy-45,W,H-yy+45,a,.29+j*.095);if(j>=2)LandscapeArt.terrainPaint(g,0,yy-55,W,H-yy+55,a,season,j===bands.length-1?.47:.20);g.restore();
}
horizonWash(a);
// Fine horizontal pigment marks follow the hill bands without depicting extra organisms.
{const rr=random(991);for(let i=0;i<2800;i++){const y=390+rr()*185,x=rr()*W;const l=3+rr()*17;oval(x,y,l,.7+rr()*1.8,i%2?'rgba(238,224,173,.055)':'rgba(53,77,55,.05)');}}
// A continuous near ground plane masks distant hills; paths stay below this edge.
const oakCount=floraCounts('woodland').oak||0, canopy=(state?.environment?.canopy??0)*Math.min(1,oakCount/3), edge=site==='woodland:edge', glade=site==='woodland:glade', meadow=site==='meadow:dry_rise', nearHome=site==='home:cottage'||site==='home:workshop';
const groundProfile=meadow?Array.from({length:81},(_,i)=>{
 const u=i/80;return [u*W,409+62*Math.sin(Math.PI*u)-18*Math.sin(3*Math.PI*u+.4)];
}):TerrainArt.groundProfile(W),shoreProfile=water?TerrainArt.shoreProfile(wet,W):null;
// Far silhouettes belong to a distant ridge, and the nearer painted ground
// occludes their roots. This fixes the apparent layer of trees suspended in air.
if(meadow||edge||nearHome||glade){
 const rr=random(178),farTrees=[],ridge=bands[bands.length-1];
 for(let j=0;j<2;j++)for(let i=0;i<Math.round(38*canopy);i++){
  const x=i/37*W+(rr()-.5)*(glade?120:46);
  if(glade&&j===1&&x>360&&x<1240)continue;if(glade&&x>360&&x<1240&&rr()<.24)continue;
  const y=Math.max(TerrainArt.profileY(ridge,x)+10,TerrainArt.profileY(groundProfile,x)-44+j*24+rr()*19);
  const k=glade&&x>360&&x<1240?50+rr()*65:85+rr()*85;
  farTrees.push([x,y,k,1000+i+j*41]);
 }
 g.save();g.globalAlpha=.58;farTrees.sort((a,b)=>a[1]-b[1]);for(const [x,y,k,seed] of farTrees)LandscapeArt.draw(g,season,'oak',x,y,k,seed,a,.73);g.restore();
}
const nearGround=shape([...groundProfile,[W,H],[0,H]]);fill(nearGround,gradient(0,550,0,H,[[0,tone(p.grass,.13)],[.42,tone(p.grass.map((n,i)=>n+[9,7,-11][i]))],[1,tone(p.grass.map((n,i)=>n*[.59,.72,.95][i]))]]));
g.save();g.clip(nearGround);LandscapeArt.pigment(g,0,meadow?375:535,W,H-(meadow?375:535),a,.93);LandscapeArt.terrainPaint(g,0,meadow?375:510,W,H-(meadow?375:510),a,season,.98);g.restore();
fieldGlazes(a,p,nearGround);
g.save();g.clip(nearGround);
if(forest||site==='home:cottage')LandscapeArt.surfaceWash(g,'floor',530,a,season,canopy*(edge?.80:glade?.40:.27));
if(meadow||site==='home:workshop'||site==='home:greenhouse'){
 const garden=site==='home:greenhouse';
 const light=a.light*(1-a.rain*.7);
 for(let i=0;i<7;i++){
  const x=garden?175+i*250:225+i*215,y=garden?740+i%3*50:675+58*Math.sin(i*.93);
  washOval(x,y,garden?145:290,garden?115:58,[[0,i%2?'rgba(45,89,111,.23)':`rgba(255,212,128,${.35*light})`],[1,'rgba(95,115,100,0)']]);
 }
}
g.restore();
// Transparent washes of pigment across the ground plane, with distance-scaled brush texture.
// Decorative only: no extra plants or changes to the census are created.
g.save();g.clip(nearGround);const wash=random(782);for(let i=0;i<38;i++){const x=wash()*W,y=560+wash()*340,r=85+wash()*155;const c=i%3===0?`rgba(250,222,119,${.20*a.light})`:i%3===1?`rgba(31,87,107,${.17*a.light})`:`rgba(157,214,96,${.14*a.light})`;washOval(x,y,r,r*.31,[[0,c],[1,'rgba(137,151,88,0)']])}g.restore();
// Broad, shallow swales are illustrative topography, not invented habitat changes.
// A few continuous curved bands are more natural than a uniform green floor.
g.save();g.clip(nearGround);for(let j=0;j<5;j++){const y=584+j*65,p=new Path2D();p.moveTo(0,y+10);p.bezierCurveTo(390,y-27,660,y+45,1000,y+5);p.bezierCurveTo(1230,y-20,1420,y+12,W,y-2);p.lineTo(W,y+29);p.bezierCurveTo(1420,y+35,1230,y+12,1000,y+35);p.bezierCurveTo(660,y+72,390,y,0,y+34);p.closePath();fill(p,gradient(0,y-20,0,y+70,[[0,'rgba(55,76,48,0)'],[.47,`rgba(53,75,46,${.10*a.light})`],[1,'rgba(65,80,52,0)']]));}g.restore();
let buildings=structuresByView[site]||[];
if(site==='meadow:dry_rise')buildings=TerrainArt.overlookBuildings(map,W).map(([x,y,...rest])=>[x,y-90,...rest]);
g.save();g.clip(nearGround);const pigment=random(294);for(let i=0;i<4600;i++){const x=pigment()*W,y=550+pigment()*350,q=(y-550)/350;oval(x,y,1+pigment()*8*q,.4+pigment()*1.8*q,i%2?'rgba(255,238,180,.08)':'rgba(46,70,37,.075)')}g.restore();
// Far trees lie on the far bank; no trunks are placed on open water.

if(forest&&canopy>0){
 // Subtle soil and litter-colored pigments below the existing oak canopy,
 // not individual simulated fallen leaves or new species. Depth-scaled marks
 // break up the flat lawn appearance without changing the mapped ground.
 const rr=random(418);g.save();g.clip(nearGround);
 for(let i=0;i<Math.round(70*canopy);i++){
  const x=rr()*W,y=575+rr()*325,q=(y-575)/325,central=glade&&x>410&&x<1190?.24:1;
  const rx=34+rr()*75+q*83,alpha=(.08+.07*rr())*a.light*central;
  washOval(x,y,rx,rx*(.16+.16*q),[[0,i%3===0?`rgba(154,122,75,${alpha})`:`rgba(71,63,41,${alpha})`],[1,'rgba(101,81,55,0)']]);
 }
 for(let i=0;i<Math.round(2800*canopy);i++){
  const x=rr()*W,y=585+rr()*315,q=(y-585)/315;
  if(glade&&x>410&&x<1190&&rr()<.7)continue;
  const c=i%3===0?`rgba(183,153,99,${.14*a.light})`:`rgba(82,64,45,${.12*a.light})`;
  oval(x,y,.6+rr()*3.0*q,.3+rr()*1.3*q,c);
 }g.restore();
}
const count=Math.round(canopy*(edge?100:glade?31:nearHome?53:forest?45:water?35:meadow?24:29));const trees=[],understorey=[];
const treeRandom=random(4179+views.findIndex(v=>v[0]===site)*167);
const mappedWoodland=meadow||water||site==='home:greenhouse';
if(mappedWoodland){const slots=TerrainArt.woodlandSlots(map,site,TerrainArt.viewBearing(site),W,TerrainArt.viewFov(site));for(const t of slots.slice(0,Math.round(Math.min(slots.length,30)*canopy))){
 const q=clamp((t.y-455)/130),root=TerrainArt.rootedTree(groundProfile,t.x,q,t.height,water?45:58,shoreProfile);
 if(buildings.every(b=>treeClear(root.x,root.y,root.height,b)))trees.push([root.x,root.y,root.height,t.seed,.58]);
}}
if(meadow){
 const grove=random(3847);
 for(let i=0;i<Math.round(92*canopy);i++){
  const flank=i%3===0,x=flank?(i%2?W-390*grove():390*grove()):W*grove();
  const q=grove(),y=TerrainArt.profileY(groundProfile,x)+q*(flank?193:39);
  const k=68+grove()*112+(flank?140*q:0);
  if(buildings.every(b=>treeClear(x,y,k,b)))trees.push([x,y,k,2031+i,flank?.25:.51]);
 }
}
for(let i=0;i<(mappedWoodland?0:count);i++){let x,y,k;
 if(edge){ // Dense, overlapping woodland with a narrow trail opening, rather than a broad clearing.
   const side=i%2===0;
   // The first existing tree slots become close foreground framing trees;
   // the same count still falls with woodland canopy and living oak count.
   if(i<3){x=side?75+treeRandom()*155:1360+treeRandom()*145;y=680+treeRandom()*52;k=505+treeRandom()*175;if(i===0){x=140;y=820;k=892;}if(i===1){x=1515;y=760;k=1030;}}
   else{x=i%4===0?treeRandom()*W:side?treeRandom()*680:940+treeRandom()*660;const q=treeRandom(),root=TerrainArt.rootedTree(groundProfile,x,q,90+treeRandom()*295,142);y=root.y;k=root.height;}
   if(y>550&&Math.abs(x-790)<155)continue;
 }else if(glade){const side=i%2===0;x=side?treeRandom()*350:1250+treeRandom()*350;const q=treeRandom(),root=TerrainArt.rootedTree(groundProfile,x,q,70+treeRandom()*275,103);y=root.y;k=root.height;if(i<2){x=side?85:1515;y=682;k=425+treeRandom()*110;if(i===1){x=1590;y=770;k=1130;}}}
 else if(nearHome){x=treeRandom()*W;const q=treeRandom(),root=TerrainArt.rootedTree(groundProfile,x,q,85+Math.pow(treeRandom(),.86)*335,82);y=root.y;k=root.height;}
 else{x=treeRandom()*W;const q=treeRandom(),root=TerrainArt.rootedTree(groundProfile,x,q,70+treeRandom()*175,77,shoreProfile);y=root.y;k=root.height;}
 if(buildings.every(b=>treeClear(x,y,k,b)))trees.push([x,y,k,i+931,water?.43:clamp((650-y)/450)]);
}
if(meadow||edge||nearHome||glade){
 // Understorey greenery represents the locally modeled ferns, not an
 // additional, permanently present population of decorative shrubs.
 const hab=map?.sites?.find(v=>v.id===site)?.habitat||'woodland',ferns=floraCounts(hab).fern||0;
 for(let i=0;i<Math.min(edge?55:35,ferns*20);i++){const x=rand()*W,y=TerrainArt.profileY(groundProfile,x)+10+rand()*85,k=20+rand()*65;if((edge&&Math.abs(x-790)<145)||(glade&&x>365&&x<1235)||buildings.some(b=>!treeClear(x,y,k,b)))continue;understorey.push([x,y,k,'fern',1700+i])}
}
if(water){
 trees.sort((a,b)=>a[1]-b[1]);for(const v of trees)treeArt(...v);
 const sedges=floraCounts('wetland').sedge||0;
 // Far-bank plants stand on the same shoreline curve as the water.
 const far=[];
 for(let i=0;i<Math.min(160,sedges*65);i++){
  const x=rand()*W,y=TerrainArt.profileY(shoreProfile,x)-4-rand()*19;
  if(Math.sin(x*.013)+Math.cos(x*.021)>.5)continue;far.push([x,y,22+rand()*54,'sedge',i+500]);
 }
 far.sort((a,b)=>a[1]-b[1]);for(const v of far)tuft(...v);
 const wp=waterShape(wet),clarity=clamp(state?.environment?.aquatic?.[wet?'wetland':'pond']?.clarity??.85);
 const reflection=document.createElement('canvas');reflection.width=W;reflection.height=H;reflection.getContext('2d').drawImage(layer,0,0);
 fill(wp,gradient(0,520,0,H,[[0,tone([168,218,202],.20)],[.35,tone(wet?[96,172,147]:[66,188,192],.1)],[1,tone(wet?[40,118,125]:[35,125,171])]]));
 g.save();g.clip(wp);g.save();g.filter='blur(1px)';
 for(const band of TerrainArt.reflectionBands(H,wet?600:592,4)){g.globalAlpha=.40*clarity*(1-a.rain*.55)*band.alpha;g.drawImage(reflection,0,band.sy,W,4,band.dx,band.y,W,4.5);}
 g.restore();LandscapeArt.surfaceWash(g,'water',575,a,season,(wet?.31:.52)*(.65+.35*clarity));waterBrush(a,wet,clarity);stroke(shoreLine(wet),'rgba(190,194,144,.16)',19);stroke(shoreLine(wet),'rgba(221,228,190,.16)',3);
 for(let i=0;i<420;i++){const y=535+rand()*365,x=rand()*W,l=8+rand()*80*(y-490)/400;oval(x,y,l,1+rand()*2,i%2?'rgba(223,235,209,.09)':'rgba(29,75,81,.12)')}g.restore();
 // Ripples and reflected water are painted before this transparent, rooted
 // foreground layer. Never clip a whole cel to the soil footprint: its leaves
 // project above the water, and must remain visible in front of the surface.
 const foreground=[];
 if(wet){
  const board=boardwalkPath();
  for(const [x,y,rx,ry] of wetIslands()){
   oval(x,y,rx,ry,tone([147,148,94]));const soil=new Path2D();soil.ellipse(x,y,rx,ry,0,0,TAU);g.save();g.clip(soil);LandscapeArt.terrainPaint(g,0,555,W,H-555,a,season,.72);g.restore();stroke(soil,'rgba(129,148,116,.25)',3);
   for(let i=0;i<Math.min(38,sedges*19);i++){const q=rand()*TAU,r=Math.sqrt(rand()),xx=x+Math.cos(q)*rx*r,yy=y+Math.sin(q)*ry*r;if(!g.isPointInPath(board,xx,yy))foreground.push({plant:[xx,yy,18+rand()*46,'sedge',i+Math.round(x)],y:yy});}
  }
  trail(true,[750,594],800,8,130);
  // Root in the nearest existing islands and keep the boardwalk open.
  for(let i=0;i<Math.min(48,sedges*24);i++){
   const [cx,cy,rx,ry]=wetIslands()[i%2?1:3],x=cx+Math.sin(i*2.4)*rx*.76,y=cy+ry*(.08+.51*rand());
   if(!g.isPointInPath(board,x,y))foreground.push({plant:[x,y,70+rand()*128,'sedge',i+940],y});
  }
 }else{
  const bank=pondBank(),frontProfile=TerrainArt.pondFrontProfile(W);
  g.save();g.clip(wp);stroke(nearShore(),'rgba(167,176,133,.24)',20);stroke(nearShore(),'rgba(226,220,168,.22)',3);g.restore();
  fill(bank,gradient(0,770,0,H,[[0,tone([157,155,105])],[.2,tone(p.grass)],[1,tone(p.grass.map(n=>n*.8))]]));g.save();g.clip(bank);LandscapeArt.terrainPaint(g,0,720,W,H-720,a,season,.85);g.restore();
  const weed=floraCounts('pond').pondweed||0;
  g.save();g.clip(wp);const waterOnly=new Path2D();waterOnly.rect(0,0,W,H);waterOnly.addPath(bank);g.clip(waterOnly,'evenodd');
  for(let i=0;i<Math.min(120,weed*45);i++){const x=rand()*W,y=630+rand()*165;if(Math.sin(x*.015)+Math.cos(y*.04)<.7)continue;g.save();g.globalAlpha=.36*clarity;tuft(x,y,16+rand()*31,'pondweed',i+8121);g.restore();}
  g.restore();
  function bankRoot(x){const edge=TerrainArt.profileY(frontProfile,x);return edge+5+rand()*Math.max(0,H-edge-9);}
  // Test only the root against the bank. The entire sedge is then drawn
  // above the water in depth order, so no cut-off stalks or paint edges.
  for(let i=0;i<150;i++){
   const x=rand()*W,y=bankRoot(x);
   if(!g.isPointInPath(bank,x,y))continue;
   if(i%8===0)foreground.push({stone:[x,y,5+rand()*9,2+rand()*4],y});
   else if(sedges)foreground.push({plant:[x,y,16+rand()*45,'sedge',i+111],y});
  }
  for(let i=0;i<Math.min(64,sedges*24);i++){
   const x=i%2?rand()*420:W-rand()*420,y=bankRoot(x);
   if(g.isPointInPath(bank,x,y))foreground.push({plant:[x,y,45+rand()*192,'sedge',i+2931],y});
  }
 }
 shoreForeground=document.createElement('canvas');shoreForeground.width=W;shoreForeground.height=H;
 const old=g;g=shoreForeground.getContext('2d');foreground.sort((a,b)=>a.y-b.y);
 for(const v of foreground){if(v.plant)tuft(...v.plant);else oval(...v.stone,tone([141,137,116]));}g=old;

 }else{const paths=[];g.save();g.clip(nearGround);
 if(meadow){
  // The near brow catches light above the shaded saddle.
  const brow=new Path2D();brow.moveTo(0,781);brow.bezierCurveTo(510,680,720,567,1250,680);
  brow.quadraticCurveTo(1440,716,W,760);brow.lineTo(W,H);brow.lineTo(0,H);brow.closePath();
  box(0,420,W,400,gradient(0,420,0,820,[[0,'rgba(38,82,96,0)'],[.61,'rgba(24,71,82,.42)'],[1,'rgba(19,56,63,.57)']]));
  fill(brow,gradient(0,634,0,H,[[0,tone([206,212,109])],[.5,tone([130,160,75])],[1,tone([48,93,73])]]));
  g.save();g.clip(brow);LandscapeArt.terrainPaint(g,0,617,W,H-617,a,season,.65);
  stroke(brow,`rgba(255,238,147,${.42*a.day})`,7);g.restore();
 }
if(buildings.length>1){
 const aa=doorAnchor(buildings[0]),bb=doorAnchor(buildings[1]),wide=site==='meadow:dry_rise'?12:20;
 const link=footpath(aa,bb,Math.max(6,buildings[0][2]*.105),Math.max(5,buildings[1][2]*.105),site==='meadow:dry_rise'?40:105,412,false);
 paths.push(link.path);const join=link.points[24];paths.push(trail(false,join,800,wide,site==='meadow:dry_rise'?54:82,false));
 connectedPaths(paths);
}else if(buildings.length){const b=buildings[0];paths.push(trail(false,doorAnchor(b),800,Math.max(3,b[2]*.105),85));}
else paths.push(trail(false,edge?[700,566]:[750,620],800,5,site==='woodland:edge'?85:120));
g.restore();
// Leaves filter daylight onto existing terrain and paths. These soft,
 // ground-plane shadows are pigment/light, not additional vegetation.
if(forest&&canopy>0&&a.alt>0&&!a.rain){
 const rr=random(4502+views.findIndex(v=>v[0]===site)*23),leafCover=season==='winter'?.20:season==='autumn'?.63:1;
 g.save();g.clip(nearGround);
 for(let i=0;i<Math.round(90*canopy*leafCover);i++){
  const y=610+rr()*289,q=(y-610)/289,x=rr()*W,side=glade&&x>400&&x<1200?.17:1;
  const r=18+q*74+rr()*28,h=.13+.27*q,alpha=(.11+.07*rr())*a.day*side;
  washOval(x,y,r,r*h,[[0,`rgba(31,47,87,${alpha*1.65})`],[1,'rgba(33,54,40,0)']]);
  const lx=x+a.dir*(7+12*q),ly=y-4;washOval(lx,ly,r*.60,r*h*.60,[[0,`rgba(255,228,126,${alpha*1.28})`],[1,'rgba(247,222,150,0)']]);
 }g.restore();
}
// Two bands of worked soil echo the two garden beds. Keep shared paths clear.
const beds=[];
if(site==='home:greenhouse'){
 for(const [x,y,w] of [[145,710,414],[1080,742,372]]){
  const bed=shape([[x+58,y],[x+w-62,y-8],[x+w,y+65],[x-52,y+80]]);
  beds.push(bed);g.save();g.clip(bed);
  box(x-60,y-10,w+68,100,tone([117,85,60]));
  LandscapeArt.surfaceWash(g,'floor',540,a,season,.77);
  for(let j=0;j<4;j++){
   const v=y+9+j*19;
   stroke(curve(x-55,v,x+90,v+3,x+220,v-6,x+w,v-11),'rgba(50,33,37,.35)',6);
   stroke(curve(x-55,v+3,x+90,v+6,x+220,v-3,x+w,v-8),'rgba(255,210,155,.24)',2);
  }
  g.restore();
 }
}
const hab=map?.sites?.find(v=>v.id===site)?.habitat||'meadow';const bloom=floraCounts(hab,true),plant=floraCounts(hab);
// Stable candidate patches are anchored by viewpoint, not by the number of trees.
// Habitat counts still describe abundance rather than exact organism coordinates.
const types=[['grass',plant.bluestem||0],['fern',plant.fern||0],['sedge',plant.sedge||0],['clover',plant.clover||0],['goldenrod',plant.goldenrod||0]].filter(([,n])=>n>0);
const plantTotal=types.reduce((a,[,n])=>a+n,0), pr=random(8193+views.findIndex(v=>v[0]===site)*193), candidates=[];
for(let i=0;i<Math.min(870,plantTotal*150);i++){
 let y=580+Math.pow(pr(),.72)*320,x=pr()*W,scale=7+Math.pow((y-530)/370,1.65)*(28+pr()*78),choice=pr()*plantTotal,flowerRoll=pr();
 if(paths.some(path=>g.isPointInPath(path,x,y))||buildings.some(([bx,by,k])=>x>bx-k*.10&&x<bx+k*1.34&&y>by-k&&y<by+16))continue;
 const bedPlant=beds.some(b=>g.isPointInPath(b,x,y));
 const patch=bedPlant?1:meadow?.54+.37*Math.sin(y*.063+x*.006+Math.sin(x*.01)):.58+.22*Math.sin(x*.009+y*.020)+.20*Math.cos(x*.019-y*.011);
 if(bedPlant)scale*=1.45;
 if(pr()>patch)continue;
 let kind=types[types.length-1]?.[0];for(const [name,n] of types){choice-=n;if(choice<0){kind=name;break;}}
 // A non-flowering forb uses its foliage-only cel, not an invented bloom.
 if(kind==='clover'||kind==='goldenrod'){if(flowerRoll>=Math.min(1,(bloom[kind]||0)/(plant[kind]||1)))kind='forb';}
 candidates.push([x,y,scale,kind,i+21]);
}
// Larger close vegetation gives the painted scene a foreground plane without adding organisms.
if(plantTotal){const fringe=random(9021+views.findIndex(v=>v[0]===site)*83);for(let i=0;i<Math.min(34,plantTotal*5);i++){const x=i%2===0?fringe()*290:W-fringe()*290,y=815+fringe()*100;if(paths.some(path=>g.isPointInPath(path,x,y)))continue;let kind=types[Math.floor(fringe()*types.length)][0];if((kind==='clover'||kind==='goldenrod')&&fringe()>=Math.min(1,(bloom[kind]||0)/(plant[kind]||1)))kind='forb';const size=86+fringe()*112;
 candidates.push([x,y,size*(forest?1.45:meadow?1.48:site==='home:greenhouse'?1.30:1.12),kind,7200+i]);}}
// Use the same ground anchor for architectural and plant occlusion. Distant
// tufts render behind walls, near tufts can overlap their base naturally.
function paintBuilding(b){building(...b);const [x,y,k]=b;const rr=random(500+Math.round(x));for(let i=0;i<12;i++){const xx=x+rr()*k,yy=y+k*.02+rr()*k*.025;if(Math.abs(xx-doorAnchor(b)[0])<k*.16||paths.some(path=>g.isPointInPath(path,xx,yy)))continue;if(i%3===0)oval(xx,yy,k*.025,k*.011,tone([131,127,105]));else if(plantTotal)tuft(xx,yy,k*(.024+rr()*.035),types[0][0]==='clover'||types[0][0]==='goldenrod'?'forb':types[0][0],i+500)} }
const offPath=v=>!paths.some(path=>g.isPointInPath(path,v[0],v[1]));
const sceneEntries=[
 ...candidates.map(v=>({y:TerrainArt.plantDepth(v,trees),plant:v})),
 ...understorey.filter(offPath).map(v=>({y:TerrainArt.plantDepth(v,trees,true),plant:[...v,.18]})),
 ...trees.filter(offPath).map(v=>({y:v[1],tree:v})),
 ...buildings.map(v=>({y:v[1],building:v}))
];
// Paint from far to near. Low distant plants near a trunk are background cels;
// nearby foliage may still overlap roots, and no roots occupy a trail.
let veil=false;
sceneEntries.sort((a,b)=>a.y-b.y);for(const entry of sceneEntries){
 if(forest&&canopy>0&&!veil&&entry.y>=665){
  veil=true;
  washOval(760,445,850,340,[[0,`rgba(236,220,172,${a.light*canopy*(a.rain?.12:.22)})`],[.55,`rgba(130,169,177,${canopy*.19})`],[1,'rgba(97,135,159,0)']]);
 }

 if(entry.building)paintBuilding(entry.building);else if(entry.tree)treeArt(...entry.tree);else tuft(...entry.plant);
}
}
// Light through the existing canopy: no fixed glowing creatures or made-up detections.
if((forest||nearHome||meadow||site==="home:greenhouse")&&canopy>0&&a.alt>5&&!a.rain){
 const rr=random(5691+views.findIndex(v=>v[0]===site));g.save();g.globalCompositeOperation='screen';
 const left=a.sx<W/2,from=left?125:W-125,dir=left?1:-1;
 for(let i=0;i<4;i++){const x=from+dir*(i*94+rr()*58),down=x+dir*(215+rr()*295),top=120+rr()*110,end=690+rr()*175,wide=30+rr()*48;
  const beam=shape([[x-wide*.18,top],[x+wide*.18,top],[down+wide,end],[down-wide,end]]);
  fill(beam,gradient(x,top,down,end,[[0,'rgba(255,236,170,0)'],[.32,`rgba(255,239,157,${.06*a.day*canopy})`],[.72,`rgba(255,235,135,${.11*a.day*canopy})`],[1,'rgba(255,227,130,0)']]));}
 g.restore();
}
// Soft sunlight in the foreground, aligned with the computed sun and absent under rain/night.
if(a.alt>0&&!a.rain){g.save();g.clip(nearGround);g.globalCompositeOperation='screen';let v=radial(clamp(a.sx,0,W),650,530,[[0,`rgba(255,220,122,${.20*a.day})`],[1,'rgba(244,203,117,0)']]);box(0,550,W,H-550,v);g.restore()}
// Fine haze lifts the distant horizon without flattening the foreground.
if(a.rain||a.twilight>.4){box(0,315,W,300,gradient(0,315,0,615,[[0,'rgba(220,223,208,0)'],[.45,`rgba(220,223,208,${a.rain?.15:.09})`],[1,'rgba(220,223,208,0)']]))}
if(!water){const edgeTone=a.day>.08?'27,65,87':'20,27,63';for(const x of [0,W])washOval(x,870,570,310,[[0,`rgba(${edgeTone},${.16+.05*a.day})`],[1,`rgba(${edgeTone},0)`]]);}grain();g=ctx;
}
function draw(now){const w=canvas.clientWidth,h=canvas.clientHeight,d=Math.min(devicePixelRatio||1,1.5);if(!w||!h)return;if(canvas.width!==Math.round(w*d)||canvas.height!==Math.round(h*d)){canvas.width=Math.round(w*d);canvas.height=Math.round(h*d)}ctx.setTransform(1,0,0,1,0,0);ctx.fillStyle='#263a35';ctx.fillRect(0,0,canvas.width,canvas.height);const scale=Math.min(canvas.width/W,canvas.height/H);ctx.setTransform(scale,0,0,scale,(canvas.width-W*scale)/2,(canvas.height-H*scale)/2);const t=still?0:now/1000,s=state,sky=s?.environment?.sky,rain=s?.rain_mm>0?1:0;season=s?.biosphere?.season||'spring';const key=site+':'+season+':'+(map?.version??'none')+':'+LandscapeArt.revision()+':'+landscapeSignature(s);if(key!==paintKey){paintKey=key;atmos=TerrainArt.atmosphere(sky?.sun?.altitude,sky?.sun?.azimuth,TerrainArt.viewBearing(site),rain,W,H,TerrainArt.viewFov(site),TerrainArt.viewHandedness(site));paint()}ctx.drawImage(layer,0,0);const a=atmos,r=random(3002),wet=site==='wetland:edge',water=wet||site==='pond:shore';if(water){ctx.save();ctx.clip(waterShape(wet));for(const p of waterExclusions(wet)){const outside=new Path2D();outside.rect(0,0,W,H);outside.addPath(p);ctx.clip(outside,"evenodd");}if(!wet&&a.alt>0&&a.sx>=0&&a.sx<=W){for(let i=0;i<42;i++){const y=550+r()*350,x=clamp(a.sx,100,1500)+(r()-.5)*(90+(y-550)*1.5),alpha=(.045+.22*a.light)*(1-a.rain*.65)*(.5+.5*Math.sin(t*.9+i));oval(x,y,10+r()*55,1+r()*2,`rgba(255,241,183,${alpha})`)}}for(let i=0;i<35;i++){let x=r()*W,y=550+r()*350;let l=10+r()*65;stroke(curve(x,y,x+l*.3,y-2,x+l*.7,y+2,x+l,y),`rgba(220,240,225,${.12+.1*Math.sin(t+i)})`,1.1)}if(rain){for(let i=0;i<42;i++){let x=r()*W,y=560+r()*340;const q=(t*.65+r())%1;const ring=new Path2D();ring.ellipse(x,y,2+q*24,1+q*7,0,0,TAU);stroke(ring,`rgba(210,234,228,${(1-q)*.37})`,1.2)}}ctx.restore();if(shoreForeground)ctx.drawImage(shoreForeground,0,0)}
const habitat=map?.sites?.find(v=>v.id===site)?.habitat||'meadow',birds=(s?.biosphere?.bird_sightings||[]).filter(b=>b.habitat===habitat);for(let i=0;i<Math.min(12,birds.length);i++){const x=(r()*W+t*12)%(W+30),y=135+r()*270,k=4+Math.sin(t*4+i)*3;stroke(curve(x-10,y-k,x-5,y-k-2,x-2,y,x,y),tone([52,64,62],.2),1.8);stroke(curve(x,y,x+2,y,x+5,y-k-2,x+10,y-k),tone([52,64,62],.2),1.8)}if(rain){for(let i=0;i<160;i++){const x=r()*W,y=(r()*H+t*230)%H;stroke(curve(x,y,x-2,y+5,x-4,y+11,x-6,y+19),'rgba(222,239,242,.25)',1.2)}}
// A handful of sunlit airborne motes in daylight (illustrative pigment, not recorded organisms).
if(!water&&a.alt>5&&!rain&&site.startsWith('woodland')&&(s?.environment?.canopy??0)>.06){
 const rr=random(7121);ctx.save();ctx.globalCompositeOperation='screen';
 for(let i=0;i<19;i++){const x=270+rr()*1060+Math.sin(t*.16+i)*18,y=280+rr()*460+Math.cos(t*.21+i)*15,k=1.3+rr()*2.4;oval(x,y,k,k,`rgba(255,235,150,${(.20+.25*rr())*a.day})`)}ctx.restore();
}
// Animated foreground accents do not cross paths or water.
if(!water&&Object.values(floraCounts(habitat)).some(n=>n>0)){for(let i=0;i<38;i++){let x=i%2?35+r()*360:1230+r()*350,y=770+r()*130,k=15+r()*38;stroke(curve(x,y,x,y-k*.4,x+Math.sin(t*.8+i)*6,y-k*.8,x+Math.sin(t*.8+i)*9,y-k),tone(palettes[season].grass.map(n=>n*.7)),1.4)}}
}
// A neutral upright bear, shown only at a public outdoor viewpoint in the test world.
const bearSprite=new Image();bearSprite.src='./bear-sprite.png';bearSprite.onload=()=>redraw();
function madeObjects(){const objs=(state?.outdoor_objects||state?.home?.outdoor_objects?.filter(o=>o.state.shared).map(o=>({site:o.site,parts:o.state.parts}))||[]).filter(o=>o.site===site&&o.parts?.length);for(const [i,o] of objs.entries()){const x=site==='pond:shore'?1190:1080,y=site==='pond:shore'?875:850,parts=o.parts,k=78;ctx.save();ctx.translate(x+(i%3)*125,y-Math.floor(i/3)*70);const pt=(x,y,z)=>[(x-y)*k*.85,(x+y)*k*.31-z*k];function face(p,c,d){ctx.beginPath();p.forEach((a,j)=>{const b=pt(...a);j?ctx.lineTo(...b):ctx.moveTo(...b)});ctx.closePath();ctx.fillStyle=c;ctx.fill();ctx.fillStyle=`rgba(25,33,23,${d+(1-(atmos?.light??1))*.4})`;ctx.fill();ctx.strokeStyle='rgba(45,43,30,.52)';ctx.lineWidth=1;ctx.stroke()}for(const p of [...parts].sort((a,b)=>a.at[0]+a.at[1]+a.at[2]-b.at[0]-b.at[1]-b.at[2])){const [x,y,z]=p.at,[w,d,h]=p.size,X=x+w,Y=y+d,Z=z+h;face([[x,Y,z],[X,Y,z],[X,Y,Z],[x,Y,Z]],p.color,.24);face([[X,y,z],[X,Y,z],[X,Y,Z],[X,y,Z]],p.color,.12);face([[x,y,Z],[X,y,Z],[X,Y,Z],[x,Y,Z]],p.color,0)}ctx.restore()}}
function bear(){madeObjects();if(stale||document.hidden||performance.now()-residentVerified>=8500||!residentView?.active||!residentView.outdoors||residentView.site!==site||!bearSprite.complete||!bearSprite.naturalWidth)return;
 ctx.save();const pos=({'pond:shore':[800,890],'wetland:edge':[800,810],'woodland:edge':[790,785],'woodland:glade':[875,770],'home:cottage':[790,793],'home:workshop':[730,795],'home:greenhouse':[875,790],'meadow:dry_rise':[850,802]})[site]||[1085,740];ctx.translate(...pos);
 const h=146,w=h*bearSprite.naturalWidth/bearSprite.naturalHeight;oval(0,0,w*.48,8,'rgba(24,38,28,.21)');
 ctx.filter=`brightness(${.42+.58*atmos.light}) saturate(${.80+.20*atmos.day})`;ctx.drawImage(bearSprite,-w/2,-h,w,h);ctx.restore();}
function clearResident(){residentView=null;residentVerified=-Infinity;const label=$('resident-status');if(label)label.textContent='';}
function residentLabel(){const label=$('resident-status');if(label)label.textContent=!stale&&!document.hidden&&performance.now()-residentVerified<8500&&residentView?.active&&residentView.outdoors&&residentView.site===site&&residentView.activity!=='unavailable'?`${residentView.name||'Bear'} · ${residentView.activity||'outside'}`:'';}
async function refreshResident(){if(residentBusy||document.hidden)return;residentBusy=true;const epoch=residentEpoch,controller=new AbortController(),timeout=setTimeout(()=>controller.abort(),3500);
 try{const r=await fetch('/api/resident/public',{cache:'no-store',signal:controller.signal});const next=r.ok?await r.json():null;if(epoch!==residentEpoch||document.hidden)return;residentView=next;residentVerified=performance.now();}
 catch(e){if(epoch===residentEpoch)clearResident();}finally{clearTimeout(timeout);residentBusy=false;if(epoch!==residentEpoch&&!document.hidden)refreshResident();residentLabel();redraw();}}
document.addEventListener('visibilitychange',()=>{residentEpoch++;clearResident();redraw();if(!document.hidden)refreshResident();});
window.addEventListener('pagehide',()=>{residentEpoch++;clearResident();redraw();});
window.addEventListener('pageshow',e=>{if(e.persisted)refreshResident();});
setInterval(()=>{if(residentView&&performance.now()-residentVerified>=8500){clearResident();redraw();}},250);
function redraw(){if(still){draw(0);bear()}}
async function refresh(){if(busy)return;busy=true;const id=++requestId,here=site;try{const get=async p=>{let r=await fetch(p,{cache:'no-store'});if(!r.ok)throw Error(r.status);return r.json()};const [s,m,o]=await Promise.all([get('/api/now'),map||get('/api/map'),get('/api/observe?site='+encodeURIComponent(here))]);if(id!==requestId||site!==here)return;state=s;map=m;survey=o;stale=false;residentLabel();const min=s.minute;$('status').textContent=`Day ${s.day} · ${String(Math.floor(min/60)).padStart(2,'0')}:${String(min%60).padStart(2,'0')} · ${s.biosphere.season} · ${s.rain_mm?'rain':'no rain'}${s.tick!==o.tick?' · survey updating':''}`;redraw()}catch(e){stale=true;survey=null;residentEpoch++;clearResident();$('status').textContent='Connection interrupted · last available view';redraw()}finally{busy=false;if(site!==here)refresh()}}
$('view').onchange=()=>{site=$('view').value;const closeLink=$('close-link');if(closeLink)closeLink.href=closeURL(site);survey=null;residentLabel();$('place').textContent=views.find(v=>v[0]===site)[1];refresh();redraw()};
$('quiet').onclick=()=>{document.body.classList.add('quiet');$('restore').focus()};function restore(){document.body.classList.remove('quiet');$('quiet').focus()}$('restore').onclick=restore;document.addEventListener('keydown',e=>{if(e.key==='Escape'&&document.body.classList.contains('quiet'))restore()});
function motionLabel(){$('motion').textContent=still?'Animate':'Still view';$('motion').setAttribute('aria-pressed',String(still))}motionLabel();$('motion').onclick=()=>{still=!still;motionLabel();redraw()};window.addEventListener('resize',redraw);
// Quiet, opt-in synthetic sounds. Calls require an actual nearby singing observation.
let audio=null,master=null,soundOn=false;function chirp(freq,start,duration){const o=audio.createOscillator(),g=audio.createGain();o.frequency.setValueAtTime(freq,start);o.frequency.exponentialRampToValueAtTime(freq*.78,start+duration);g.gain.setValueAtTime(.0001,start);g.gain.exponentialRampToValueAtTime(.08,start+.025);g.gain.exponentialRampToValueAtTime(.0001,start+duration);o.connect(g).connect(master);o.start(start);o.stop(start+duration+.02)}
$('sound').onclick=async()=>{try{if(!audio){audio=new AudioContext();master=audio.createGain();master.gain.value=.22;master.connect(audio.destination)}soundOn=!soundOn;if(soundOn)await audio.resume();else await audio.suspend();$('sound').textContent=soundOn?'Sound on':'Sound off';$('sound').setAttribute('aria-pressed',String(soundOn))}catch(e){soundOn=false;$('sound').textContent='Sound unavailable'}};
setInterval(()=>{if(!soundOn||stale||!survey||document.hidden)return;const bird=survey.heard?.[0];if(bird){const f={robin:1700,finch:2300,wren:2900}[bird.species]||1900;chirp(f,audio.currentTime+.03,.19);chirp(f*1.12,audio.currentTime+.3,.15)}if(survey.rain){const n=audio.createBuffer(1,audio.sampleRate*2,audio.sampleRate),a=n.getChannelData(0);for(let i=0;i<a.length;i++)a[i]=(Math.random()*2-1)*.035*Math.sin(Math.PI*i/a.length);const source=audio.createBufferSource(),filter=audio.createBiquadFilter();filter.type='lowpass';filter.frequency.value=1100;source.buffer=n;source.connect(filter).connect(master);source.start()}},2600);
LandscapeArt.ready.then(()=>redraw());refresh();setInterval(refresh,5000);refreshResident();setInterval(refreshResident,5000);draw(0);let lastFrame=-100;function frame(t){if(!still&&t-lastFrame>=33){draw(t);bear();lastFrame=t}requestAnimationFrame(frame)}requestAnimationFrame(frame);
