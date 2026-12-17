'use strict';
// Pure, read-only visual transforms of the public metric map. No simulation writes.
const TerrainArt=(()=>{
 const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n));
 function sampler(map){
  const cells=new Map((map?.grid||[]).filter(p=>p.length>=3&&p.every(Number.isFinite)).map(([x,y,z])=>[`${x},${y}`,z]));
  return (x,y)=>{
   // Grid elevations are sampled at cell centres, not at southwest corners.
   const ix=Math.floor((x-5)/10)*10,iy=Math.floor((y-5)/10)*10;
   const fx=(x-ix-5)/10,fy=(y-iy-5)/10;let sum=0,weight=0;
   for(const [dx,dy,w] of [[0,0,(1-fx)*(1-fy)],[10,0,fx*(1-fy)],[0,10,(1-fx)*fy],[10,10,fx*fy]]){
    const z=cells.get(`${ix+dx},${iy+dy}`);if(z!==undefined){sum+=z*w;weight+=w;}
   }
   // Do not extend the model beyond its known footprint.
   return weight>.5?sum/weight:null;
  };
 }
 function ridges(map,site,bearing,width=1600,layers=4,fov=94){
  const loc=map?.sites?.find(v=>v.id===site),sample=sampler(map),rad=Math.PI/180;
  const bands=[];
  for(let j=0;j<layers;j++){
   const depth=[175,112,72,42][j]||42,base=334+j*59,points=[];
   for(let i=0;i<=40;i++){
    const t=i/40,x=t*width,angle=(bearing+(t-.5)*fov*viewHandedness(site))*rad;
    const z=loc?sample(loc.x+Math.sin(angle)*depth,loc.y+Math.cos(angle)*depth):null;
    const fallback=14*Math.sin(t*6.2+j*.9)+6*Math.sin(t*14+j);
    const relief=z===null||!Number.isFinite(loc?.z)?fallback:clamp((loc.z-z)*1.65,-37,37)+fallback*.25;
    points.push([x,base+relief]);
   }
   // Adjacent bands use a stable silhouette, with an explicit minimum separation.
   if(j)for(let i=0;i<points.length;i++)points[i][1]=Math.max(points[i][1],bands[j-1][i][1]+20);
   bands.push(points);
  }
  return bands;
 }
 // A single sampled ground contour drives both the paint and visual root anchors.
 // The contour is intentionally illustrative, not a new geographic elevation model.
 function curveProfile(curves,width=1600){
  const points=[];
  for(const [index,[a,b,c,d]] of curves.entries())for(let i=index?1:0;i<=64;i++){
   const t=i/64,u=1-t,blend=(k)=>u*u*u*a[k]+3*u*u*t*b[k]+3*u*t*t*c[k]+t*t*t*d[k];
   points.push([blend(0)*width/1600,blend(1)]);
  }return points;
 }
 function groundProfile(width=1600){return curveProfile([[[0,580],[430,540],[620,580],[800,555]],[[800,555],[1120,550],[1420,583],[1600,560]]],width);}
 function shoreProfile(wet,width=1600){return curveProfile(wet?[[[0,642],[330,604],[535,590],[760,600]],[[760,600],[1120,573],[1400,606],[1600,646]]]:[[[0,690],[118,642],[390,587],[672,592]],[[672,592],[1100,562],[1435,614],[1600,674]]],width);}
 function pondFrontProfile(width=1600){return curveProfile([[[0,813],[265,773],[440,885],[770,865]],[[770,865],[1110,844],[1390,795],[1600,762]]],width);}
 function profileY(points,x){
  if(!points.length)return 0;
  if(x<=points[0][0])return points[0][1];if(x>=points[points.length-1][0])return points[points.length-1][1];
  let lo=0,hi=points.length-1;
  while(hi-lo>1){const mid=(lo+hi)>>1;if(points[mid][0]<=x)lo=mid;else hi=mid;}
  const [ax,ay]=points[lo],[bx,by]=points[hi];return ay+(by-ay)*(x-ax)/(bx-ax);
 }
 function rootedTree(profile,x,depth,height,span=90,shore=null){
  const surface=profileY(profile,x),d=clamp(depth,0,1);
  const landEnd=shore?profileY(shore,x)-9:surface+span+8;
  // A root is always inside the visible surface, not on the sky side of its crest.
  // Small variations in height maintain an organic canopy rather than a strict grid.
  return {x,y:surface+Math.max(0,Math.min(landEnd-surface,8+d*span)),height:height*(.82+.18*d)};
 }
 // A schematic camera: visible woodland footprint, not individual tree locations.
 // Angles increase clockwise from north. Looking south, west is on the right.
 function bearingPoint(loc,x,y,bearing,width=1600,fov=94){
  if(!loc||![loc.x,loc.y,x,y,bearing,width,fov].every(Number.isFinite))return null;
  const dx=x-loc.x,dy=y-loc.y,distance=Math.hypot(dx,dy);
  if(distance<1)return null;
  const angle=((Math.atan2(dx,dy)*180/Math.PI-bearing+540)%360)-180;
  if(Math.abs(angle)>fov/2)return null;
  return {x:width*(.5+angle/fov),angle,distance};
 }
 function woodlandSlots(map,site,bearing,width=1600,fov=94){
  const loc=map?.sites?.find(v=>v.id===site),origin=map?.habitats?.woodland,size=map?.cell_m;
  if(!loc||!Number.isFinite(loc.z)||!Array.isArray(origin)||!Number.isFinite(size))return [];
  const sample=sampler(map),out=[];
  for(const cell of map.grid||[]){
   if(!Array.isArray(cell)||cell.length<3||!cell.every(Number.isFinite))continue;
   const [cx,cy,z]=cell,x=cx+5,y=cy+5;
   if(x<origin[0]||x>=origin[0]+size||y<origin[1]||y>=origin[1]+size)continue;
   const v=bearingPoint(loc,x,y,bearing,width,fov);if(!v||v.distance>230||v.distance<18)continue;
   // Check a representative canopy-top ray, not a guaranteed visible trunk.
   const eye=loc.z+1.6,top=z+7;let visible=true;
   for(let f=0.1;f<.95;f+=.1){const h=sample(loc.x+(x-loc.x)*f,loc.y+(y-loc.y)*f);
    if(h===null||h>eye+(top-eye)*f){visible=false;break;}}
   if(!visible)continue;
   const seed=((cx*73856093)^(cy*19349663))>>>0;
   // Height and floor anchors are illustrative, bounded to distant hills.
   out.push({world:[x,y],x:storyX(site,v.x,width),y:clamp(492+(loc.z-z)*5+850/v.distance,455,585),height:clamp(3900/v.distance*(94/fov),25,130),distance:v.distance,seed});
  }
  // Stable subset: canopy decline removes a suffix, not a fresh random forest.
  return out.sort((a,b)=>a.seed-b.seed);
 }
 // Small, distant plants near a tree's root belong to its background cel.
 // Keep their screen positions unchanged, but prevent them from floating on bark.
 function plantDepth(v,trees,understorey=false){
  const [x,y,k]=v;let d=y-(understorey?36:0);
  for(const [tx,ty,tk] of trees){
   if(k<=tk*.27&&Math.abs(x-tx)<tk*.24&&y>=ty-45&&y<=ty+Math.min(24,tk*.09))d=Math.min(d,ty-.5);
  }
  return d;
 }
 function reflectionBands(height=900,axis=570,step=4){
  const result=[];
  for(let y=axis;y<height;y+=step){const d=y-axis,sy=axis-d*.92; if(sy<0)break;
   result.push({y,sy,dx:Math.sin(d*.14)*(1+d*.021)+Math.sin(d*.047)*2,alpha:clamp(1-d/600,.25,1)});
  }
  return result;
 }
 // Shared exposure and camera convention; no world state is mutated.
 function atmosphere(alt,azimuth,bearing,raining,width=1600,height=900,fov=94,handedness=1){
  alt=Number.isFinite(alt)?alt:-8;azimuth=Number.isFinite(azimuth)?azimuth:180;
  const day=clamp((alt+8)/28,0,1),twilight=clamp(1-Math.abs(alt-1)/15,0,1),rain=raining?1:0;
  const rgb=(a,b,t)=>`rgb(${a.map((v,i)=>Math.round(v+(b[i]-v)*clamp(t,0,1))).join(',')})`;
  const project=o=>[width*(.5+handedness*(((o.azimuth-bearing+540)%360)-180)/fov),height*(.53-o.altitude/100)];
  const [sx,sy]=project({azimuth,altitude:alt});
  return {alt,day,twilight,rain,light:(.22+.78*day)*(1-rain*.25),sx,sy,dir:sx<width/2?-1:1,project,
   top:rgb([17,26,67],rain?[88,125,152]:[47,150,209],day),
   horizon:rgb([65,70,122],rain?[166,192,198]:[255,225,169],day*.76+twilight*.48),
   haze:[36+day*134,48+day*139,92+day*126],indoor:day*(rain?.67:1)};
 }
 // The hill looks toward the actual clearing, not due south away from it.
 function viewBearing(site){return site==='meadow:dry_rise'?203:site.startsWith('home:')||site==='woodland:glade'?0:180;}
 // The illustrated hill uses the familiar cottage-left composition. The atlas
 // retains the geographic coordinates; this is a storybook view convention.
 function viewHandedness(site){return site==='meadow:dry_rise'?-1:1;}
 function storyX(site,x,width=1600){return viewHandedness(site)<0?width-x:x;}
 function viewFov(site){return site==='meadow:dry_rise'?60:94;}
 function overlookBuildings(map,width=1600){
  const site='meadow:dry_rise',loc=map?.sites?.find(v=>v.id===site),fov=viewFov(site);
  return ['cottage','workshop'].flatMap(kind=>{const b=map?.sites?.find(v=>v.id==='home:'+kind);if(!b)return [];
   const v=bearingPoint(loc,b.x,b.y,viewBearing(site),width,fov);if(!v)return [];
   const k=clamp((kind==='cottage'?8500:5600)/v.distance*(94/fov)*(width/1600),35,160);
   return [[storyX(site,v.x,width)-k*.515,clamp(565+(loc.z-b.z)*4,565,620),k,kind,.30]];});
 }
 // Depth-dependent perspective applied consistently to all ground anchors.
 function roomPoint(pos,rect,room,W=1648){
  const [rx,ry,rw,rh]=rect,d=clamp((pos[1]-ry)/rh,0,1),u=clamp((pos[0]-rx)/rw,0,1);
  const q=d/(1.16-.16*d),scale=(room==='attic'?105:119)+(room==='attic'?65:104)*q;
  return {x:W/2+(u-.5)*W*(.82+.13*q),y:(room==='attic'?650:620)+q*(room==='attic'?230:268),scale,d:q};
 }
 return {sampler,ridges,reflectionBands,bearingPoint,woodlandSlots,atmosphere,viewBearing,viewFov,overlookBuildings,roomPoint,groundProfile,shoreProfile,pondFrontProfile,profileY,rootedTree,plantDepth,viewHandedness,storyX};
})();
if(typeof module!=='undefined')module.exports=TerrainArt;
