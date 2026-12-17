'use strict';
// A local illustration planner, not an agent or a physical animation engine.
// Never infer a task from a piece of furniture or from a public status message.
const Embodiment=(()=>{
 const dist=(a,b)=>Math.hypot(a.position[0]-b.position[0],a.position[1]-b.position[1]);
 function plan(actor,room,items){
  if(!actor||actor.activity==='private'||actor.room!==room||!['studio','attic'].includes(room))return null;
  const objects=items.filter(o=>o.room===room&&Array.isArray(o.position)&&o.position.length===2&&o.position.every(Number.isFinite));
  const pick=(name)=>objects.find(o=>o.name===name);
  const nearest=(name,to)=>objects.filter(o=>o.name===name).sort((a,b)=>dist(a,to)-dist(b,to)||a.id.localeCompare(b.id))[0];
  const activity=actor.activity;
  const neutral={cel:'bear',anchor:null,activity,breath:activity==='idle'||activity==='resting',layer:'floor'};
  if(activity==='sleeping'){
   const bed=pick('bed');return bed?{...neutral,cel:'sleepPose',anchor:bed,breath:true,layer:'bed'}:neutral;
  }
  if(activity==='reading'){
   const chair=pick('soft armchair');return {...neutral,cel:'readPose',anchor:chair||null,breath:false,layer:'seat'};
  }
  if(activity==='cooking'){
   const stove=pick('stove');return stove?{...neutral,cel:'cookPose',anchor:stove,breath:false,layer:'front'}:neutral;
  }
  if(activity==='eating'||(activity==='sitting'&&actor.place==='table')){
   const table=pick('dining table'),chair=table?nearest('dining chair',table):pick('dining chair');
   return chair?{...neutral,cel:activity==='eating'?'eatPose':'seatPose',anchor:chair,breath:false,layer:'seat'}:neutral;
  }
  if(activity==='sitting'&&actor.place==='chair'){
   const chair=pick('soft armchair');return chair?{...neutral,cel:'seatPose',anchor:chair,breath:false,layer:'seat'}:neutral;
  }
  if(activity==='working'&&actor.writing===true){
   const desk=pick('writing desk'),chair=desk?nearest('desk chair',desk):null;
   if(desk&&chair&&dist(desk,chair)<1.8)return {...neutral,cel:'writePose',anchor:desk,breath:false,layer:'desk'};
  }
  if(activity==='standing'&&actor.place==='kitchen'){
   const counter=pick('worktop');if(counter)return {...neutral,anchor:counter,layer:'front'};
  }
  // Rest is not automatically reading, sitting in a specific chair, or sleeping.
  return neutral;
 }
 function breath(t,enabled,reduced){return enabled&&!reduced?Math.sin(t*1.7)*.65:0;}
 // Bounded keyframes are interpolated only for an explicitly authored visual cue.
 function motion(frames,t,reduced=false){
  const neutral={angle:0,lift:0,stretch:1};
  if(reduced||!Array.isArray(frames)||frames.length<2||t<0||t>=frames[frames.length-1].t)return neutral;
  const i=frames.findIndex(f=>f.t>t);if(i<1)return neutral;
  const a=frames[i-1],b=frames[i],u=(t-a.t)/(b.t-a.t),e=u*u*(3-2*u);
  return Object.fromEntries(['angle','lift','stretch'].map(k=>[k,a[k]+(b[k]-a[k])*e]));
 }
 return {plan,breath,motion};
})();
if(typeof module!=='undefined')module.exports=Embodiment;
