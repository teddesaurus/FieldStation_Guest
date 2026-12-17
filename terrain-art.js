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
    const t=i/40,x=t*width,angle=(bearing+(t-.5)*fov)*rad;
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
   out.push({world:[x,y],x:v.x,y:clamp(492+(loc.z-z)*5+850/v.distance,455,585),height:clamp(3900/v.distance*(94/fov),25,130),distance:v.distance,seed});
  }
  // Stable subset: canopy decline removes a suffix, not a fresh random forest.
  return out.sort((a,b)=>a.seed-b.seed);
 }
 function reflectionBands(height=900,axis=570,step=4){
  const result=[];
  for(let y=axis;y<height;y+=step){const d=y-axis,sy=axis-d*.92; if(sy<0)break;
   result.push({y,sy,dx:Math.sin(d*.14)*(1+d*.021)+Math.sin(d*.047)*2,alpha:clamp(1-d/600,.25,1)});
  }
  return result;
 }
 // Shared exposure and camera convention; no world state is mutated.
 function atmosphere(alt,azimuth,bearing,raining,width=1600,height=900,fov=94){
  alt=Number.isFinite(alt)?alt:-8;azimuth=Number.isFinite(azimuth)?azimuth:180;
  const day=clamp((alt+8)/28,0,1),twilight=clamp(1-Math.abs(alt-1)/15,0,1),rain=raining?1:0;
  const rgb=(a,b,t)=>`rgb(${a.map((v,i)=>Math.round(v+(b[i]-v)*clamp(t,0,1))).join(',')})`;
  const project=o=>[width*(.5+(((o.azimuth-bearing+540)%360)-180)/fov),height*(.53-o.altitude/100)];
  const [sx,sy]=project({azimuth,altitude:alt});
  return {alt,day,twilight,rain,light:(.22+.78*day)*(1-rain*.25),sx,sy,dir:sx<width/2?-1:1,project,
   top:rgb([18,32,57],rain?[116,148,164]:[100,165,193],day),
   horizon:rgb([48,65,89],rain?[170,186,184]:[249,214,155],day*.72+twilight*.45),
   haze:[30+day*158,45+day*143,68+day*115],indoor:day*(rain?.67:1)};
 }
 // The hill looks toward the actual clearing, not due south away from it.
 function viewBearing(site){return site==='meadow:dry_rise'?203:site.startsWith('home:')||site==='woodland:glade'?0:180;}
 function viewFov(site){return site==='meadow:dry_rise'?60:94;}
 function overlookBuildings(map,width=1600){
  const site='meadow:dry_rise',loc=map?.sites?.find(v=>v.id===site),fov=viewFov(site);
  return ['cottage','workshop'].flatMap(kind=>{const b=map?.sites?.find(v=>v.id==='home:'+kind);if(!b)return [];
   const v=bearingPoint(loc,b.x,b.y,viewBearing(site),width,fov);if(!v)return [];
   const k=clamp((kind==='cottage'?8500:5600)/v.distance*(94/fov)*(width/1600),35,160);
   return [[v.x-k*.515,clamp(565+(loc.z-b.z)*4,565,620),k,kind,.30]];});
 }
 // Depth-dependent perspective applied consistently to all ground anchors.
 function roomPoint(pos,rect,room,W=1648){
  const [rx,ry,rw,rh]=rect,d=clamp((pos[1]-ry)/rh,0,1),u=clamp((pos[0]-rx)/rw,0,1);
  const q=d/(1.16-.16*d),scale=(room==='attic'?105:119)+(room==='attic'?65:104)*q;
  return {x:W/2+(u-.5)*W*(.82+.13*q),y:(room==='attic'?650:620)+q*(room==='attic'?230:268),scale,d:q};
 }
 return {sampler,ridges,reflectionBands,bearingPoint,woodlandSlots,atmosphere,viewBearing,viewFov,overlookBuildings,roomPoint};
})();
if(typeof module!=='undefined')module.exports=TerrainArt;
