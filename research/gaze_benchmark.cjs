'use strict';
// Reproducible synthetic replay. Values are normalized coordinates, not camera measurements.
function benchmark(Cursor){
 const norm=(p,q)=>Math.hypot(p.x-q.x,p.y-q.y);
 const median=a=>percentile(a,.5);
 function percentile(a,q){if(!a.length)return null;const s=[...a].sort((x,y)=>x-y);return s[Math.ceil(s.length*q)-1];}
 const round=x=>x===null?null:Math.round(x*10000)/10000;
 const variants=[['EMA 0.42',()=>{let p=null;return {step(q){if(!q){p=null;return {point:null,show:false,ready:false};}p=p?{x:p.x+.42*(q.x-p.x),y:p.y+.42*(q.y-p.y)}:{...q};return {point:p,show:true,ready:true};}};}],...['comfort','balanced','fast'].map(k=>[k,()=>new Cursor(k)])];
 function data(seed){
  let z=seed>>>0;const rand=()=>{z=(Math.imul(1664525,z)+1013904223)>>>0;return z/4294967296;};
  const frames=[];const pts=[{x:.25,y:.25},{x:.75,y:.75},{x:.25,y:.75},{x:.75,y:.25}];
  for(let i=0;i<240;i++){
   const t=i*50,k=Math.floor(i/60),goal=pts[k],age=i%60*50;
   const gap=i%47===24||i%47===25;
   const jump=i%19===11;
   const noise=()=>.025*(rand()-.5);
   const p=gap?null:jump?{x:rand(),y:rand()}:{x:goal.x+noise(),y:goal.y+noise()};
   frames.push({t,k,goal,age,p,jump,gap});
  }return frames;
 }
 const results=[];
 for(const [name,factory] of variants){
  const jitter=[],error=[],latencies=[],falseReady=[],jumps=[],rejected=[];
  let missing=0,eligible=0,acquired=0,attempts=0;
  for(const seed of [3,7,19,29,41,59,71,83,97,113]){
   const c=factory();let prev=null,current=-1,found=false;
   for(const frame of data(seed)){
    const {t,k,goal,age,p,jump,gap}=frame;
    if(k!==current){current=k;found=false;attempts++;prev=null;}
    const r=c.step(p,t);
    if(!r.show)missing++;
    if(r.ready&&r.point){
     if(norm(r.point,goal)>.10)falseReady.push(1);
     if(!found&&norm(r.point,goal)<=.05){latencies.push(age);found=true;acquired++;}
    }
    if(jump&&r.point&&prev&&age>=1400)jumps.push(norm(r.point,prev));
    if(age>=1400&&!gap){
     eligible++;
     if(r.show&&r.point){error.push(norm(r.point,goal));if(prev)jitter.push(norm(r.point,prev));}
    }
    if(r.rejected!==undefined)rejected.push(r.rejected);
    prev=r.show&&r.point?r.point:null;
   }
  }
  results.push({profile:name,medianError:round(median(error)),p90Error:round(percentile(error,.9)),rmsFrameJitter:round(Math.sqrt(jitter.reduce((s,v)=>s+v*v,0)/jitter.length)),p90JumpDisplacement:round(percentile(jumps,.9)),medianAcquireMs:median(latencies),p90AcquireMs:percentile(latencies,.9),acquired,attempts,falseReadyFrames:falseReady.length,hiddenFrames:missing,steadySamples:eligible});
 }
 return results;
}
if(require.main===module){const {Cursor}=require('../gaze_stability.js');console.log(JSON.stringify(benchmark(Cursor),null,2));}
module.exports={benchmark};
