'use strict';
const assert=require('node:assert/strict');
const E=require('../android/app/src/main/assets/www/eye_lab_engine.js');
const {Cursor,Dwell}=require('../android/app/src/main/assets/www/gaze_stability.js');
const feature=(x,y,i=0)=>{
 const xx=x+.24*(y-.5)**2+.14*(x-.5)*(y-.5), yy=y-.22*(x-.5)**2;
 const n=(i%5-2)*.0002;
 return [.5+.12*(xx-.5)+n,.03+.08*(yy-.5)+n,.47+.105*(xx-.5)+n*.7,.04+.072*(yy-.5)+n,.02,.3];
};
const rows=[.12,.5,.88].flatMap(y=>[.12,.5,.88].map(x=>({p:{x,y},samples:Array.from({length:36},(_,i)=>feature(x,y,i))})));
const model=E.train(rows,412,720).model;
assert(model.mesh&&model.mesh.nodes.length===9);
const held=[.23,.34,.41,.58,.68,.77].flatMap(y=>[.24,.36,.46,.57,.67,.78].map(x=>({x,y})));
const p90=arr=>[...arr].sort((a,b)=>a-b)[Math.ceil(arr.length*.9)-1];
const errors=pred=>held.map(p=>E.error(pred(model,feature(p.x,p.y,2)),p,412,720));
const raw=p90(errors(E.predictLinear)),mesh=p90(errors(E.predict));
assert(mesh<raw*.80,'paired held-out nonlinear synthetic improvement');
for(const y of [.18,.32,.5,.68,.82]){
 let last=-Infinity;
 for(let x=.16;x<=.85;x+=.001){
  const p=E.predict(model,feature(x,y,2));
  assert(p.x>last&&p.x-last<.006 || last===-Infinity,'continuity and monotonicity across cell boundaries');
  last=p.x;
 }
}
const blob=JSON.parse(JSON.stringify(E.pack(model)));
const restored=E.unpack(blob), linear=E.unpack({...blob,mesh:undefined});
assert(restored.mesh);assert(!linear.mesh);
assert.deepEqual(E.predict(restored,feature(.45,.59)),E.predict(model,feature(.45,.59)));
assert.deepEqual(E.predict(linear,feature(.45,.59)),E.predictLinear(model,feature(.45,.59)));
const corrupted=structuredClone(blob);corrupted.mesh.nodes[0].x=1;
assert(!E.unpack(corrupted).mesh);
assert.equal(E.predict(model,null),null);
const gaze=(x,y=.51)=>({x,y});
for(const dt of [33,46,67]){
 const normal=new Cursor('comfort'),fine=new Cursor('fine',.0025);
 let t=0,settled,x,y;
 for(let i=0;i<34;i++){
  t+=dt;const p=gaze(.5+.001*Math.sin(i));
  x=normal.step(p,t);y=fine.step(p,t);
 }
 settled=y.point.x;
 assert(Math.abs(settled-.5)<.0025);
 for(let i=0;i<14;i++){
  t+=dt;x=normal.step(gaze(.508),t);y=fine.step(gaze(.508),t);
 }
 assert(y.point.x-settled > .005,'detect a sustained fractional motion');
 assert(x.point.x<.502,'existing default has a larger dead zone');
 const before=y.point;
 const jump=fine.step(gaze(.93,.91),t+=dt);
 assert.deepEqual(jump.point,before);assert(!jump.ready);
 assert.equal(fine.step(null,t+=dt).ready,false);
 assert.equal(fine.step(gaze(.5),t+=800).ready,false);
}
const noisy=new Cursor('fine',.009),normal=new Cursor('comfort');
let x,y;
const vals=[];
for(let i=0;i<80;i++){
 const p=gaze(.5+.007*Math.sin(i*.9),.51+.006*Math.cos(i*.9));
 y=noisy.step(p,i*46);x=normal.step(p,i*46);
 if(i>15)vals.push(y.point.x);
}
assert(Math.max(...vals)-Math.min(...vals)<.004,'noise-aware quiet fixation');
const dwell=new Dwell();
for(let i=0;i<9;i++)assert.equal(dwell.step('card',i*100,1000).fire,null);
assert.equal(dwell.step(null,900,1000,false).fire,null);
assert.equal(dwell.step('card',1000,1000).progress,0);
console.log('0.17 synthetic held-out P90 CSS px: linear',raw.toFixed(1),'mesh',mesh.toFixed(1),'; micro-movement, jitter, loss and restore verified.');
