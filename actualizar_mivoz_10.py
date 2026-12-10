from pathlib import Path
import sys
root=Path(sys.argv[1]);w=root/'android/app/src/main/assets/www'
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<button id="eyeLabCenter">Centrar</button>','<button id="eyeLabCenter">Centrar</button><button id="eyeLabApply" disabled>Probar tarjetas</button>')
p.write_text(s)
p=w/'app.js';s=p.read_text()
rep('function invalidate(msg){','function invalidate(msg){\n boardEye=null;')
rep('if(EyeLab.isOpen()){EyeLab.frame(f,t);return;}','if(EyeLab.isOpen()){EyeLab.frame(f,t);return;}\n if(boardEye){processBoardEye(f,t);return;}')
rep('EyeLab.init(()=>{','''var boardEye=null,boardEyeStatusAt=0;
function processBoardEye(f,t){
 const E=EyeLabEngine,session=boardEye;
 if(!session)return;
 const rect=board.getBoundingClientRect(),g=session.board;
 if(Math.abs(window.innerWidth-session.viewport.w)>3||Math.abs(window.innerHeight-session.viewport.h)>3||
    Math.max(Math.abs(rect.left-g.left),Math.abs(rect.top-g.top),Math.abs(rect.width-g.width),Math.abs(rect.height-g.height))>12){
  invalidate('Cambió la pantalla. Volvé a calibrar desde Eye Lab.');return;
 }
 const pos=E.toBoard(E.predict(session.model,f),session.source,rect);
 const headMoved=E.headChanged(session.headRef,f);
 const signal=!!pos?.valid&&!headMoved;
 $('signal').textContent=!f?'Sin señal':headMoved?'Posición de cabeza diferente':'Ojos detectados';
 let visible=null;
 if(pos?.valid&&panel.hidden){
  visible=showCursor({...pos,valid:signal});
  if(cursor)cursor.classList.remove('previewCursor');
 }else{hideCursor();smoothed=null;}
 const geo=cardGeometry();
 let key=null;
 if(signal&&visible&&armed&&panel.hidden){
  const raw=E.cardAt(pos,geo.cards,geo.neutral),shown=E.cardAt(visible,geo.cards,geo.neutral);
  if(raw===shown)key=shown;
 }
 const ms=Number($('duration').value)||1500;
 const r=dwell.step(key,t,ms);
 paint(key,r.progress);
 if(r.fire&&armed&&signal&&panel.hidden){
  send(r.fire,'Mirada experimental');
  const el=board.querySelector('[data-key="'+r.fire+'"]');
  if(el){el.classList.add('confirmed');setTimeout(()=>el.classList.remove('confirmed'),900);}
  boardEyeStatusAt=t;
 }else if(t-boardEyeStatusAt>=200){
  boardEyeStatusAt=t;
  const item=list().find(i=>i[0]===key);
  const message=!armed?'Mirada pausada · pulsá Mirada':!f?'Sin señal ocular':headMoved?'Cabeza fuera de posición · volvé a la postura inicial':!pos?.valid?'Mirada fuera del área':dwell.lock?'Mensaje emitido · mirá otra tarjeta':item?'Fijando '+item[2]+' · '+Math.round(r.progress*100)+'%':key==='rest'?'Zona neutral':'Buscando tarjeta';
  status(message);
  $('visionStats').textContent=['Eye Lab · '+session.model.name,'Cabeza: '+(headMoved?'fuera de posición':'estable'),'Cursor: '+(pos?Math.round(pos.x*100)+'%, '+Math.round(pos.y*100)+'%':'—'),'Tarjeta: '+(key||'—'),'Fijación: '+Math.round(r.progress*100)+'%',message].join(String.fromCharCode(10));
 }
}
EyeLab.init(()=>{''')
rep('},()=>{stop();});','''},()=>{stop();},session=>{
 if(!running){status('Cámara detenida. Abrí Eye Lab nuevamente.');return;}
 if(cal)endCalibration();
 invalidate();showPanel(false);
 const r=board.getBoundingClientRect();
 boardEye={...session,board:{left:r.left,top:r.top,width:r.width,height:r.height}};
 model={eyeLab:true};armed=true;smoothed=null;dwell.reset();paint(null);
 status('Prueba con adulto · fijá la mirada en una tarjeta durante el tiempo elegido.');
 refresh();
});''')
# Keep the lab model alive when pausing or opening settings, but discard on stop/layout/rotation.
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
.eyeLabButtons{grid-template-columns:repeat(2,minmax(0,1fr))}
#eyeLabApply{border-color:#3bbda8;color:#a6ffeb}
#board .tile.confirmed{border-color:#7effbd!important;background:linear-gradient(150deg,#1e715c,#123d38)!important}
""")
test=root/'tests/eye_board.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const E=require('../android/app/src/main/assets/www/eye_lab_engine.js');
const C=require('../android/app/src/main/assets/www/cursor_gaze.js');
const sample=(x,y)=>Array.from({length:24},(_,i)=>[.5+.12*(x-.5)+(i%3-1)*.0006,.03+.08*(y-.5)+(i%5-2)*.0003,.5+.10*(x-.5),.04+.075*(y-.5),.02,.3]);
const rows=[.15,.5,.85].flatMap(y=>[.15,.5,.85].map(x=>({p:{x,y},samples:sample(x,y)})));
const m=E.train(rows,400,600).model,f=sample(.75,.25)[0];
assert.deepEqual(E.predict(m,f),E.predict(m,[...f.slice(0,4),.2,.5]));
assert.throws(()=>E.train(rows.map(r=>({...r,samples:r.samples.map(()=>[.5,0,.5,0,r.p.x,r.p.y])})),400,600));
const source={left:10,top:100,width:400,height:600},board={left:10,top:120,width:400,height:560};
const rects=[{key:'hug',left:.51,right:1,top:0,bottom:.49},{key:'water',left:0,right:.49,top:0,bottom:.49}];
const at=(f)=>E.cardAt(E.toBoard(E.predict(m,f),source,board),rects,null);
assert.equal(at(f),'hug');assert.equal(at(sample(.25,.25)[0]),'water');assert.equal(at(null),null);
const d=new C.Fixation(),hits=[];
for(let t=0;t<=2500;t+=100){const r=d.step(at(f),t,1500);if(r.fire)hits.push(r.fire);}
assert.deepEqual(hits,['hug']);
for(let t=2600;t<=5000;t+=100){const r=d.step(at(sample(.25,.25)[0]),t,1500);if(r.fire)hits.push(r.fire);}
assert.deepEqual(hits,['hug','water']);
assert(E.headChanged(E.headReference(rows),[...f.slice(0,4),.2,.5]));
console.log('OK: iris independiente de cabeza, proyección real, fijación y mensaje una sola vez por objetivo.');
""")
print('Mi Voz 0.10: calibración ocular del laboratorio conectada al tablero')
