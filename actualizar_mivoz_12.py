from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]); w=root/'android/app/src/main/assets/www'
shutil.copyfile('gaze_stability.js',w/'gaze_stability.js')
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<script src="eye_lab_ui.js"></script>','<script src="gaze_stability.js"></script><script src="eye_lab_ui.js"></script>')
rep('<div class="eyeGameControls">','<div class="eyeStabilityControls"><label for="eyeStabilityProfile">Estabilidad</label><select id="eyeStabilityProfile"><option value="comfort">Confort (recomendado)</option><option value="balanced">Equilibrado</option><option value="fast">Rápido</option></select></div><div class="eyeGameControls">')
p.write_text(s)
p=w/'app.js';s=p.read_text()
rep('function showCursor(pos){','function showCursor(pos,direct=false){')
rep('smoothed=smoothed?{x:.40*pos.x+.60*smoothed.x,y:.40*pos.y+.60*smoothed.y}:{x:pos.x,y:pos.y};','smoothed=direct?{x:pos.x,y:pos.y}:smoothed?{x:.40*pos.x+.60*smoothed.x,y:.40*pos.y+.60*smoothed.y}:{x:pos.x,y:pos.y};')
rep('var boardEye=null,boardEyeStatusAt=0;','var boardEye=null,boardEyeStatusAt=0,boardStable=null,boardHold=null;')
rep(' boardEye=null;',' boardEye=null;if(boardStable)boardStable.reset();if(boardHold)boardHold.reset();')
a=s.index(' const pos=E.toBoard(E.predict(session.model,f),session.source,rect);',s.index('function processBoardEye('))
b=s.index('\n}\nEyeLab.init(',a)
s=s[:a]+""" const pos=E.toBoard(E.predict(session.model,f),session.source,rect);
 const headMoved=E.headChanged(session.headRef,f);
 const signal=!!pos?.valid&&!headMoved;
 $('signal').textContent=!f?'Sin señal':headMoved?'Posición de cabeza diferente':'Ojos detectados';
 const result=boardStable.step(signal?pos:null,t);
 let visible=null;
 if(result.show&&result.point&&panel.hidden){
  visible=showCursor({...result.point,valid:result.reliable},true);
  if(cursor){cursor.classList.remove('previewCursor');cursor.classList.toggle('signalHeld',!result.reliable);}
 }else{hideCursor();smoothed=null;}
 const geo=cardGeometry(),enabled=armed&&panel.hidden;
 let key=null;
 // Stable displayed point and current valid gaze must agree; never accumulate a frozen cursor.
 if(signal&&visible&&enabled&&result.ready){
  const raw=E.cardAt(pos,geo.cards,geo.neutral),shown=E.cardAt(visible,geo.cards,geo.neutral);
  if(raw===shown)key=shown;
 }
 const ms=Number($('duration').value)||1500;
 const r=boardHold.step(key,t,ms,enabled);
 paint(r.key,r.progress);
 if(r.fire&&enabled&&signal&&result.ready){
  send(r.fire,'Mirada experimental');
  const el=board.querySelector('[data-key="'+r.fire+'"]');
  if(el){el.classList.add('confirmed');setTimeout(()=>el.classList.remove('confirmed'),900);}
  boardEyeStatusAt=t;
 }else if(t-boardEyeStatusAt>=200){
  boardEyeStatusAt=t;
  const item=list().find(i=>i[0]===r.key);
  const message=!enabled?'Mirada pausada · pulsá Mirada':!f?'Señal perdida · selección en pausa':headMoved?'Cabeza fuera de posición · selección en pausa':!pos?.valid?'Mirada fuera del área · selección en pausa':boardHold.lock?'Mensaje emitido · mirá otra tarjeta':r.paused&&r.key?'Fijación en pausa · '+Math.round(r.progress*100)+'%':item?'Fijando '+item[2]+' · '+Math.round(r.progress*100)+'%':key==='rest'?'Zona neutral':result.reason;
  status(message);
  $('visionStats').textContent=['Eye Lab · '+session.model.name,'Estabilidad: '+boardStable.profile,'Cabeza: '+(headMoved?'fuera de posición':'estable'),'Cursor: '+(result.point?Math.round(result.point.x*100)+'%, '+Math.round(result.point.y*100)+'%':'—'),'Saltos filtrados: '+result.rejected,'Tarjeta: '+(key||'—'),'Fijación: '+Math.round(r.progress*100)+'%',message].join(String.fromCharCode(10));
 }"""+s[b:]
rep('boardEye={...session,board:{left:r.left,top:r.top,width:r.width,height:r.height}};','boardEye={...session,board:{left:r.left,top:r.top,width:r.width,height:r.height}};boardStable=new GazeStability.Cursor(session.stabilityProfile);boardHold=new GazeStability.Dwell();')
# When switching between the old cursor and the lab cursor, clear stale visual styles.
rep(" cursor.classList.toggle('uncertain',!pos.valid);cursor.hidden=false;"," cursor.classList.toggle('uncertain',!pos.valid);if(!direct)cursor.classList.remove('signalHeld');cursor.hidden=false;")
# The common loop already clears old gaze after a gap; immediately suspend the new dwell too.
rep("if(t-lastGood>450){hideCursor();smoothed=null;if(armed){dwell.step(null,t,Number($('duration').value));paint(null);}}","if(t-lastGood>450){hideCursor();smoothed=null;if(boardEye&&boardHold){boardHold.step(null,t,Number($('duration').value)||1500,false);boardStable.step(null,t);}if(armed){dwell.step(null,t,Number($('duration').value));paint(null);}}")
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
.eyeStabilityControls{display:flex;align-items:center;justify-content:space-between;gap:8px;flex-shrink:0;color:#aedbdf;font-size:.75rem}
.eyeStabilityControls select{font-size:.75rem;min-height:32px;max-width:65%;padding:3px 6px}
#gazeCursor.signalHeld,#eyeLabPointer.signalHeld{opacity:.48;border-color:#ffc58a;box-shadow:none}
""")
test=root/'tests/stability.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const {Cursor,Dwell}=require('../android/app/src/main/assets/www/gaze_stability.js');
let c=new Cursor(),t=0,r;
for(let i=0;i<12;i++)r=c.step({x:.3+(i%3-1)*.006,y:.3},t+=50);
assert(r.ready);const start=r.point;let max=0;
for(let i=0;i<40;i++){r=c.step(i%7===0?{x:.9,y:.9}:{x:.3+(i%3-1)*.009,y:.3},t+=50);max=Math.max(max,Math.hypot(r.point.x-start.x,r.point.y-start.y));}
assert(max<.025);assert(r.rejected>0);
let elapsed=0,prior=r.point;
for(let i=0;i<40;i++){r=c.step({x:.7,y:.65},t+=50);elapsed+=50;assert(Math.hypot(r.point.x-prior.x,r.point.y-prior.y)<=.85*.05+1e-8);prior=r.point;if(r.ready)break;}
assert(r.ready);assert(elapsed<=1500);
r=c.step(null,t+=50);assert(r.show&&!r.ready&&!r.reliable);
r=c.step(null,t+=600);assert(!r.show&&!r.ready);
let d=new Dwell(),hits=[];
for(let i=0;i<40;i++){const q=d.step(i%7===3?null:'water',i*50,1000);if(q.fire)hits.push(q.fire);}
assert.deepEqual(hits,['water']);
d.reset();for(let i=0;i<=18;i++)assert.equal(d.step('water',i*50,1000).fire,null);
for(let i=19;i<27;i++)assert.equal(d.step(null,i*50,1000).fire,null);
assert.equal(d.step('water',1350,1000).progress,0);
d.reset();d.step('water',0,1000);d.step('water',100,1000);assert.equal(d.step('water',500,1000).progress,0);
d.reset();for(let i=0;i<80;i++)assert.equal(d.step(i%2?'water':'hug',i*50,1000).fire,null);
console.log('OK: rechazo de saltos, velocidad limitada, cambio sostenido, ausencia de señal y fijación sin emisión dudosa');
""")
print('Mi Voz 0.12: filtro de estabilidad compartido y fijación con pausas seguras')
