'use strict';
const assert=require('node:assert/strict');
const {Session,makeTargets}=require('./device_gaze_benchmark');
const {Cursor,Dwell}=require('../gaze_stability');
const {train,predict,toBoard,cardAt,headChanged,headReference}=require('../eye_lab_engine.js');
const {execFileSync}=require('node:child_process');
const sample=(x,y)=>Array.from({length:24},(_,i)=>[.5+.12*(x-.5)+(i%3-1)*.0006,.03+.08*(y-.5)+(i%5-2)*.0003,.5+.10*(x-.5),.04+.075*(y-.5),.02,.3]);
const rows=[.15,.5,.85].flatMap(y=>[.15,.5,.85].map(x=>({p:{x,y},samples:sample(x,y)})));
const {model}=train(rows,400,600);
const geo={left:20,top:100,width:400,height:600},board={left:28,top:140,width:384,height:510};
const pos=toBoard(predict(model,sample(.75,.25)[0]),geo,board);
assert(cardAt(pos,[{key:'upper-right',left:.51,right:1,top:0,bottom:.49}],null)==='upper-right');
assert(!toBoard({x:1.1,y:.6},geo,board).valid);
assert(headChanged(headReference(rows),[...sample(.75,.25)[0].slice(0,4),.22,.3]));
assert.deepEqual(makeTargets(12),makeTargets(12));
assert.notDeepEqual(makeTargets(12),makeTargets(13));
for(const seed of [1,12,0,2**32-1]){
 const targets=makeTargets(seed);
 assert.equal(targets.length,8);
 assert.equal(targets.filter(x=>x.kind==='fixed').length,6);
 for (const p of targets)assert(p.x>=.2&&p.x<=.8&&p.y>=.2&&p.y<=.8);
}
const params={w:400,h:600,seed:12,dwell:1000,Cursor:new Cursor('balanced'),Dwell,t:0};
for(const mode of ['tacto','mouse']){
 const s=new Session({...params,mode});
 for(let t=0;s.target(t);t+=50){
  s.progress(t);const p=s.target(t);
  if(p)s.observe(p,t,t-s.begin===300&&p.kind==='fixed');
 }
 const r=s.report();
 assert.equal(r.fixed.hits,6);assert.equal(r.fixed.activationP90Ms,300);assert.equal(r.fixed.wrongActivations,0);
 assert.equal(r.fixed.shownP90CssPx,0);assert.equal(r.moving.shownP90CssPx,0);
 assert.equal(r.fixed.inputLossPct,null);assert.equal(r.physicalMm,null);
}
const gaze=new Session({...params,mode:'mirada'});
for(let t=0;gaze.target(t);t+=33){
 gaze.progress(t);const p=gaze.target(t);
 if(p)gaze.observe((t-gaze.begin>=1600&&t-gaze.begin<1860)?null:p,t);
}
const r=gaze.report();
assert.equal(r.fixed.hits,6);assert.equal(r.fixed.wrongActivations,0);
assert(r.fixed.activationP90Ms>=1000);assert(r.fixed.inputLossPct>0);
assert.equal(r.moving.trials,2);assert(r.moving.shownP90CssPx>0);
assert(!Object.hasOwn(r.fixed,'pos'));
const noCamera=new Session({...params,Cursor:new Cursor(),mode:'mirada'});
noCamera.progress(3850);
assert.equal(noCamera.report().fixed.gapOrInputLossPct,100);
assert.equal(noCamera.report().fixed.hits,0);
const wrong=new Session({...params,Cursor:new Cursor(),mode:'mirada'});
for(let t=0;t<3850;t+=33)wrong.observe({x:.05,y:.05},t);
wrong.progress(3850);
assert.equal(wrong.report().fixed.hits,0);
assert.equal(wrong.report().fixed.wrongActivations,1);
const touch=new Session({...params,mode:'tacto'});
touch.observe({x:.05,y:.05},200,true);
touch.observe(touch.target(300),300,true);
touch.observe(touch.target(400),400,true);
touch.progress(3850);
assert.equal(touch.report().fixed.wrongActivations,1);
assert.equal(touch.report().fixed.extraActivations,1);
if(process.env.GAZE_BASE_REF){
 const m={exports:{}};
 const source=execFileSync('git',['show',process.env.GAZE_BASE_REF+':gaze_stability.js'],{encoding:'utf8'});
 new Function('module',source)(m);
 for(const name of ['comfort','balanced','fast']){
  const old=new m.exports.Cursor(name),current=new Cursor(name);
  let t=0;
  for(let i=0;i<1300;i++){
   t+=(i%79===0?750:15+i%60);
   const p=i%37<3?null:{x:.5+.37*Math.sin(i/17),y:.5+.4*Math.cos(i/13)};
   assert.deepEqual(current.step(p,t),old.step(p,t),name+' frame '+i);
  }
 }
}
console.log('OK: matched targets; transfer and head veto; entry/activation; loss, false/duplicate activation, and trajectory metrics.');
