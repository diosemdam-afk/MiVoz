from pathlib import Path
import sys
w=Path(sys.argv[1])/'android/app/src/main/assets/www'
p=w/'app.js';s=p.read_text()
def rep(a,b):
 global s
 assert a in s, a
 s=s.replace(a,b,1)
rep('let calPoints=null,smoothed=null,','let calPoints=null,screenModel=null,calGeometry=null,smoothed=null,')
rep('model=null;calPoints=null;','model=null;calPoints=null;screenModel=null;calGeometry=null;')
# Capture geometry after the calibration controls have been shown.
rep('  const rect=board.getBoundingClientRect();\n  calPoints={};','  document.body.classList.add("calibrating");$("calControls").setAttribute("aria-hidden","false");\n  const rect=board.getBoundingClientRect();\n  calGeometry={x:rect.x,y:rect.y,w:rect.width,h:rect.height};\n  calPoints={};')
rep('  const candidate=Gaze.fit(cal.samples);endCalibration();\n  if(candidate.separation<1.4){invalidate(\'Calibración insuficiente: zonas similares (\'+candidate.separation.toFixed(2)+\'). Probá 2 opciones.\');return;}\n  model=candidate;armed=true;','''  const candidate=Gaze.fit(cal.samples);
  const mapped=CursorGaze.fitScreen(candidate,calPoints);
  const geo=cardGeometry();
  // Validate actual card hits using each calibration sample.
  for(const [key,samples] of Object.entries(cal.samples)){
   const accuracy=samples.filter(f=>CursorGaze.hitCard(CursorGaze.projectScreen(mapped,f),geo.cards,geo.neutral)===key).length/samples.length;
   if(accuracy<.70)throw Error('Calibración inestable en '+(list().find(i=>i[0]===key)?.[2]||'PAUSA')+' ('+Math.round(accuracy*100)+'%). Repetí con el teléfono fijo.');
  }
  endCalibration();
  screenModel=mapped;model=candidate;armed=true;''')
rep('function hideCursor(){','''function cardGeometry(){
 const b=board.getBoundingClientRect();
 const norm=el=>{const r=el.getBoundingClientRect();return {key:el.dataset.key,left:(r.left-b.left)/b.width,right:(r.right-b.left)/b.width,top:(r.top-b.top)/b.height,bottom:(r.bottom-b.top)/b.height};};
 const cards=[...board.querySelectorAll('.tile')].map(norm),n=norm(board.querySelector('.rest'));
 return {cards,neutral:{x:(n.left+n.right)/2,y:(n.top+n.bottom)/2,rx:(n.right-n.left)/2,ry:(n.bottom-n.top)/2}};
}
function hideCursor(){''')
rep(" cursor.classList.toggle('uncertain',!pos.valid);cursor.hidden=false;"," cursor.classList.toggle('uncertain',!pos.valid);cursor.hidden=false;\n return {...smoothed,valid:pos.valid};")
a=s.index('function process(');b=s.index('function loop(',a)
s=s[:a]+"""function process(f,t,p,count){
 $('signal').textContent=f?'Ojos detectados':'Sin señal fiable';
 if(cal?.capture){
  const c=cal.capture;
  if(t>=c.start+350&&f)c.data.push(f);
  if(t-c.start>=2000&&c.data.length>=12||t-c.start>=5000)finishSample();
  if(t-lastDiag>200){lastDiag=t;$('visionStats').textContent='MediaPipe · '+fps.toFixed(1)+' FPS\\\\nPuntos: '+(p?.length||0)+'\\\\nCapturando '+c.data.length+' muestras válidas';}
  return;
 }
 const pos=cal||!screenModel?null:CursorGaze.projectScreen(screenModel,f);
 const visible=!cal&&panel.hidden?showCursor(pos):null;
 if(!visible)hideCursor();
 let key=null,rawKey=null;
 if(visible&&pos?.valid){
  const geo=cardGeometry();
  rawKey=CursorGaze.hitCard(pos,geo.cards,geo.neutral);
  const cursorKey=CursorGaze.hitCard(visible,geo.cards,geo.neutral);
  // Require agreement of actual visible cursor and latest gaze to prevent firing while moving.
  if(rawKey===cursorKey)key=cursorKey;
 }
 const active=armed&&!cal&&panel.hidden&&!!screenModel;
 let r={progress:0,fire:null};
 if(active){
  r=dwell.step(key,t,Number($('duration').value));
  paint(key,r.progress);
  if(r.fire){
   send(r.fire,'Mirada');
   const el=board.querySelector('[data-key="'+r.fire+'"]');
   if(el){el.classList.add('confirmed');setTimeout(()=>el.classList.remove('confirmed'),900);}
  }
 }else{dwell.reset();paint(null);}
 if(t-lastDiag>200){
  lastDiag=t;
  const raw=f?'Iris relativo X/Y: '+((f[0]+f[2])/2).toFixed(3)+' / '+((f[1]+f[3])/2).toFixed(3):'Iris relativo: sin señal válida';
  const mapped=visible?'Cursor: '+Math.round(visible.x*100)+'%, '+Math.round(visible.y*100)+'%':'Cursor: sin señal/calibración';
  const reason=!f?'Puntos detectados pero señal ocular rechazada':!screenModel?'Falta calibración':!active?'Mirada desactivada':!pos?.valid?'Fuera del área calibrada':!key?'Fuera de tarjeta o cursor en tránsito':dwell.lock?'Mensaje emitido · cambiar de tarjeta':'Fijación '+Math.round(r.progress*100)+'%';
  $('visionStats').textContent='MediaPipe · '+fps.toFixed(1)+' FPS\\\\nRostros: '+count+' · Puntos: '+(p?.length||0)+'\\\\n'+raw+'\\\\n'+mapped+'\\\\nTarjeta: '+(key||'—')+' · '+reason;
  if(!cal)status(reason+(key?' · '+(list().find(i=>i[0]===key)?.[2]||'PAUSA'):''));
 }
}
"""+s[b:]
# Do not silently invalidate on subpixel layout changes; significant changes still require calibration.
a=s.index("let geom='';new ResizeObserver(");b=s.index("render();refresh();",a)
s=s[:a]+"""new ResizeObserver(()=>{
 if(!calGeometry||(!cal&&!model))return;
 const r=board.getBoundingClientRect(),g=calGeometry;
 if(Math.max(Math.abs(r.x-g.x),Math.abs(r.y-g.y),Math.abs(r.width-g.w),Math.abs(r.height-g.h))>6){
  endCalibration();invalidate('Cambió la geometría del tablero. Recalibrá.');
 }
}).observe(board);"""+s[b:]
# Keep the neutral target distinct and diagnostics out of the way of the cards.
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
body.diagnostic #visionLab{top:auto;bottom:4px;right:4px;width:min(94vw,350px)}
body.diagnostic #visionLab .preview{width:100px;height:75px;flex-shrink:0}
#visionStats{max-height:100px;overflow:auto}
#board .tile.active .bar{min-height:9px}
""")
test=Path(sys.argv[1])/'tests/screen.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const G=require('../android/app/src/main/assets/www/engine.js');
const C=require('../android/app/src/main/assets/www/cursor_gaze.js');
const f=(x,y)=>[x,y,x,y,0,.3];
const points={rest:{x:.5,y:.5},water:{x:.25,y:.25},hug:{x:.75,y:.25},play:{x:.25,y:.75},resting:{x:.75,y:.75}};
const cloud=(x,y)=>Array.from({length:20},(_,i)=>f(x+(i%4-1.5)*.001,y+(i%3-1)*.001));
const samples={rest:cloud(.5,0),water:cloud(.3,-.1),hug:cloud(.7,-.1),play:cloud(.3,.1),resting:cloud(.7,.1)};
const m=C.fitScreen(G.fit(samples),points);
const cards=Object.entries(points).filter(([k])=>k!=='rest').map(([key,p])=>({key,left:p.x-.24,right:p.x+.24,top:p.y-.24,bottom:p.y+.24}));
const neutral={x:.5,y:.5,rx:.05,ry:.05};
const hit=(v)=>C.hitCard(C.projectScreen(m,v),cards,neutral);
for(const [key,cloud] of Object.entries(samples))for(const v of cloud)assert.equal(hit(v),key);
assert.equal(hit(null),null);assert.equal(hit(f(3,3)),null);
assert.equal(hit(f(.5,-.1)),null);
assert.equal(hit(f(.38,-.12)),'water');assert.equal(hit(f(.62,.12)),'resting');
const d=new C.Fixation();let fired=[];
for(let t=0;t<=1800;t+=100){const r=d.step(hit(f(.38,-.12)),t,1000);if(r.fire)fired.push(r.fire);}
for(let t=1900;t<=3800;t+=100){const r=d.step(hit(f(.62,.12)),t,1000);if(r.fire)fired.push(r.fire);}
assert.deepEqual(fired,['water','resting']);
const two=C.fitScreen(G.fit({rest:cloud(.5,0),yes:cloud(.3,0),no:cloud(.7,0)}),{rest:{x:.5,y:.5},yes:{x:.25,y:.5},no:{x:.75,y:.5}});
assert(C.projectScreen(two,f(.35,0)).x<.5);assert(C.projectScreen(two,f(.65,0)).x>.5);
console.log('OK: mirada → coordenada → tarjeta real → fijación; zonas neutrales y pérdida de señal');
""")
print('Mi Voz 0.6: la tarjeta bajo el cursor gobierna la fijación')
