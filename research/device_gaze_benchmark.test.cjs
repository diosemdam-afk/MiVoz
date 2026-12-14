'use strict';
const assert=require('node:assert/strict');
const {Session,makeTargets,mount}=require('./device_gaze_benchmark');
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

(function pairedCoverage(){
 const unreliable={
  step(p,t){return {point:p,show:t%2===0,reliable:t%2===0,ready:false};}
 };
 const s=new Session({...params,Cursor:unreliable,mode:'mirada'});
 const goal=s.target(0);
 for(let t=1800;t<1900;t++)s.observe(t%2?{x:.01,y:.01}:goal,t);
 s.progress(3850);
 const r=s.report().fixed;
 assert(r.rawP90CssPx>0);
 assert.equal(r.shownP90CssPx,0);
 assert.equal(r.rawPairedP90CssPx,r.shownPairedP90CssPx);
 assert.equal(r.pairedCoveragePct,50);
 assert.equal(r.pairedScoredFrames,50);
 assert.equal(r.scoredFrames,100);
})();
(function mountedPointerEvents(){
 let time=0,callback=null;
 class El{
  constructor(){this.children=[];this.style={};this.listeners={};this.value='';}
  append(...k){this.children.push(...k);}
  after(el){this.next=el;}
  setAttribute(){}
  addEventListener(e,fn){this.listeners[e]=fn;}
  getBoundingClientRect(){return {left:10,top:20,width:400,height:600};}
  setPointerCapture(id){this.captured=id;}
  focus(){}
  select(){}
 }
 const startAfter=new El(),field=new El();
 global.document={createElement:()=>new El(),getElementById:()=>startAfter,addEventListener(){},hidden:false};
 Object.defineProperty(global,'performance',{configurable:true,value:{now:()=>time}});
 global.requestAnimationFrame=next=>(callback=next,1);
 global.cancelAnimationFrame=()=>{callback=null;};
 global.GazeStability={Cursor,Dwell};
 const mounted=mount(field,{allowed:()=>true,config:()=>({profile:'balanced',dwell:1000})});
 mounted.setEnabled(true);startAfter.next.onclick();
 const [overlay,panel]=field.children;
 const [target,,hint]=overlay.children;
 const [controls,,exportButton,output]=panel.children;
 const [mode,start]=controls.children;
 const frame=(dt)=>{time+=dt;callback?.(time);};
 const evt=(name,id=9,buttons=1)=>overlay.listeners[name]({
  target:overlay,pointerType:'touch',isPrimary:true,pointerId:id,button:0,buttons,preventDefault(){},
  clientX:10+4*parseFloat(target.style.left),clientY:20+6*parseFloat(target.style.top)
 });
 mode.value='tacto';start.onclick();frame(0);
 for(let i=0;i<6;i++){
  assert(hint.textContent.includes('Tocá el punto'));
  evt('pointerdown');evt('pointerup',9,0);frame(3850);
 }
 assert(hint.textContent.includes('arrastralo'));
 evt('pointermove',9,0); // no contact
 evt('pointerdown');assert.equal(overlay.captured,9);
 frame(100);evt('pointermove');
 evt('pointermove',10); // different pointer
 evt('pointercancel',9,0);
 frame(100);evt('pointermove',9,0); // canceled, no samples
 evt('pointerdown');frame(100);evt('pointermove');
 evt('lostpointercapture',9,0);
 frame(3050);
 evt('pointermove',9,0);
 frame(3350);
 exportButton.onclick();
 const out=JSON.parse(output.value);
 assert.equal(out.schema,2);
 const r=out.reports[0];
 assert.equal(r.fixed.hits,6);
 assert.equal(r.moving.samples,4);
 assert.equal(r.moving.shownP90CssPx,0);
 assert.equal(r.moving.hits,null);
 assert.equal(r.moving.wrongActivations,null);
})();
console.log('OK: paired coverage and actual mounted touch handlers.');
