'use strict';

const assert = require('node:assert/strict');
const {Cursor, Dwell, profiles} = require('../gaze_stability.js');
const point = (x, y) => ({x,y});
const clamp = v => Math.max(0,Math.min(1,v));
const axes = ['x','y'];
const alpha = (hz, dt) => 1 / (1 + 1/(2*Math.PI*hz*dt));
const pct = (arr, p) => arr.length ? [...arr].sort((a,b)=>a-b)[Math.ceil(arr.length*p)-1] : null;
const rms = a => a.length ? Math.sqrt(a.reduce((sum,v)=>sum+v*v,0)/a.length) : null;
const dist = (p,q) => Math.hypot((p.x-q.x)*400,(p.y-q.y)*700);
const split = {dev:[127,131,137,139], pilot:[149,151,157,163,167,173,179,181], held:[191,193,197,199,211,223,227,229]};
const scenarios = ['clean','bursts','long bursts','variable','drift','pursuit'];
const oneEuro = (min, beta) => ({
  reset(){ this.p=null; this.raw=null; this.at=null; this.v=point(0,0); },
  step(p,t){
    if(!this.p){this.p=this.raw=p;this.at=t;return p;}
    const dt=Math.max(.001,(t-this.at)/1000);
    for(const a of axes) this.v[a]+=alpha(1,dt)*((p[a]-this.raw[a])/dt-this.v[a]);
    this.p=Object.fromEntries(axes.map(a=>[a,this.p[a]+alpha(min+beta*Math.abs(this.v[a]),dt)*(p[a]-this.p[a])]));
    this.raw=p;this.at=t;return this.p;
  }
});
const kalman = (q,r) => ({
  reset(){this.axes=null;this.at=null;},
  step(p,t){
    if(!this.axes){this.axes=axes.map(k=>({x:p[k],v:0,a:r,b:0,c:.08}));this.at=t;return p;}
    const dt=Math.max(.001,(t-this.at)/1000);this.at=t;
    const out={};
    this.axes=this.axes.map(({x,v,a,b,c},i)=>{
      const k=axes[i], x0=x+v*dt, a0=a+2*b*dt+c*dt*dt+q*dt**3/3, b0=b+c*dt+q*dt*dt/2, c0=c+q*dt;
      const kx=a0/(a0+r),kv=b0/(a0+r),e=p[k]-x0;
      out[k]=clamp(x0+kx*e);
      return {x:out[k],v:v+kv*e,a:(1-kx)*a0,b:(1-kx)*b0,c:Math.max(0,c0-kv*b0)};
    });return out;
  }
});
const factories = {
  '0.13 Confort':()=>new Cursor('comfort'),
  '0.13 Equilibrado':()=>new Cursor('balanced'),
  '0.13 Rápido':()=>new Cursor('fast'),
  'Equilibrado + confirmación 230 ms':()=>{const c=new Cursor('balanced');c.cfg={...c.cfg,confirm:230};return c;},
  'One Euro .8/8':()=>new Cursor('balanced',oneEuro(.8,8)),
  'One Euro 1.5/12':()=>new Cursor('balanced',oneEuro(1.5,12)),
  'Kalman .025':()=>new Cursor('balanced',kalman(.025,.00018)),
  'Kalman .12':()=>new Cursor('balanced',kalman(.12,.00018))
};
function* stream(seed,caseName) {
  let z=seed>>>0, t=0, noise=point(0,0), prev=null;
  const rand=()=>((z=(Math.imul(1664525,z)+1013904223)>>>0)/2**32);
  for(let k=0;k<10;k++){
    let target;
    do {target=point(.17+.66*rand(),.17+.66*rand());} while(prev&&dist(prev,target)<130);
    const start=t, frames=[];
    while(t-start<3250){
      const age=t-start;
      const goal=caseName==='pursuit'?point(target.x+.12*Math.sin(age/460),target.y+.09*Math.sin(age/600)):target;
      for(const a of axes) noise[a]=.76*noise[a]+(rand()-.5)*(caseName==='clean'?.009:.025);
      const blink=(caseName!=='clean'&&age>=880&&age<1040)||(caseName==='variable'&&age>=1930&&age<2250);
      const burst=(caseName==='bursts'&&age>=2040&&age<2240)||(caseName==='long bursts'&&age>=1450&&age<3000);
      const bias=caseName==='drift'?.032*age/3250:0;
      const p=blink?null:burst?point(clamp(goal.x+.25),clamp(goal.y-.26)):point(clamp(goal.x+noise.x+bias),clamp(goal.y+noise.y-bias/2));
      frames.push({t,age,goal,p,burst,k});
      t+=caseName==='variable'?15+Math.floor(rand()*82):33;
    }
    prev=target;yield frames;
  }
}
function run(factory,seeds,caseName){
  const all=[],raw=[],spread=[],drift=[],acquire=[],select=[],burst=[],hiddenError=[];
  let hits=0,trials=0,falseDwell=0,repeats=0,samples=0,missing=0,reliable=0,lostMs=0,totalMs=0;
  for(const seed of seeds){
    const c=factory(), d=new Dwell();let last=null,lastOk=false;
    for(const frames of stream(seed,caseName)){
      let first=null, selected=null, before=null;
      const fixed=[];
      trials++;
      for(const f of frames){
        const r=c.step(f.p,f.t), err=r.point?dist(r.point,f.goal):null;
        samples++;if(!f.p)missing++;
        if(last!==null){totalMs+=f.t-last;if(!lastOk)lostMs+=f.t-last;}
        last=f.t;lastOk=!!f.p;
        if(r.reliable)reliable++;
        if(f.age>=1250||caseName==='pursuit'){
          if(f.p)raw.push(dist(f.p,f.goal));
          if(r.show&&err!==null)all.push(err);else hiddenError.push(1);
          if(caseName!=='pursuit'&&r.reliable&&r.point&&!f.burst)fixed.push({t:f.age,p:r.point});
        }
        if(f.burst&&r.point&&before)burst.push(dist(r.point,before));
        if(!f.burst&&r.point)before=r.point;
        if(first===null&&r.reliable&&err!==null&&err<=25)first=f.age;
        // Same 650 ms Dwell as a comparison proxy; a different visual cell is
        // considered a wrong target only if raw and filtered cells agree.
        const cell=p=>p&&Math.floor(p.x*4)+':'+Math.floor(p.y*4);
        let key=null;
        if(r.ready&&r.reliable&&r.point&&f.p){
          if(err<=25&&dist(f.p,f.goal)<=25)key='ok-'+f.k;
          else if(err>35&&dist(f.p,f.goal)>35&&cell(r.point)===cell(f.p))key='miss-'+cell(f.p);
        }
        const fired=d.step(key,f.t,650).fire;
        if(fired?.startsWith('miss-'))falseDwell++;
        if(fired?.startsWith('ok-')){if(selected!==null)repeats++;else {selected=f.age;hits++;}}
      }
      if(first!==null)acquire.push(first);
      if(selected!==null)select.push(selected);
      if(fixed.length>=4){
        const mean=a=>point(a.reduce((s,v)=>s+v.p.x,0)/a.length,a.reduce((s,v)=>s+v.p.y,0)/a.length);
        const center=mean(fixed);spread.push(...fixed.map(a=>dist(a.p,center)));
        const a=fixed.filter(f=>f.t<1750),b=fixed.filter(f=>f.t>2700);
        if(a.length&&b.length)drift.push(dist(mean(a),mean(b)));
      }
    }
  }
  return {trials,hits, firstEntryN:acquire.length,p50:pct(all,.5),p90:pct(all,.9),rawP90:pct(raw,.9),fixRms:rms(spread),driftP50:pct(drift,.5),burstP90:pct(burst,.9),entryP90:pct(acquire,.9),selectP50:pct(select,.5),selectP90:pct(select,.9),falseDwell,repeats,inputLostPct:100*missing/samples,inputLostTimePct:100*lostMs/totalMs,unreliablePct:100*(samples-reliable)/samples,hiddenSteady:hiddenError.length};
}
function guardTests(){
 for(const make of Object.values(factories)){
  const c=make();let r,t=0;
  for(let i=0;i<30;i++)r=c.step(point(.3,.3),t+=33);
  assert(r.ready);
  const before=r.point;
  r=c.step(point(.92,.95),t+=33);
  assert.deepEqual(r.point,before);assert(!r.ready);
  assert(!c.step(null,t+=33).ready);
  assert(!c.step(null,t+=650).show);
  assert(!c.step(point(.8,.2),t+=33).ready);
  for(let i=0;i<90;i++)r=c.step(point(.8,.2),t+=33);
  assert(r.ready&&dist(r.point,point(.8,.2))<15);
 }
 for(const seed of split.dev)assert(!split.held.includes(seed));
}
function main(){
 guardTests();
 const runSplit=seeds=>Object.fromEntries(Object.entries(factories).map(([name,make])=>[name,Object.fromEntries(scenarios.map(s=>[s,run(make,seeds,s)]))]));
 return {geometryCSS:[400,700],synthetic:true,scenarios,dev:runSplit(split.dev),pilot:runSplit(split.pilot),held:runSplit(split.held)};
}
if(require.main===module)console.log(JSON.stringify(main(),null,2));
module.exports={main};
