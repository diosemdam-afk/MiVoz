from pathlib import Path
import sys
w=Path(sys.argv[1])/'android/app/src/main/assets/www'
p=w/'app.js';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('let calPoints=null,screenModel=null,calGeometry=null,smoothed=null,','let calibrationState="Sin calibrar. Pulsá Calibrar.",previewBase=null,calPoints=null,screenModel=null,calGeometry=null,smoothed=null,')
rep('function invalidate(msg){model=null;','function invalidate(msg){calibrationState=msg||"Sin calibrar. Pulsá Calibrar.";model=null;')
rep("function stop(){hideCursor();","function stop(){previewBase=null;hideCursor();")
rep("running=true;busy=false;fps=0;","running=true;busy=false;previewBase=null;calibrationState='Cámara lista. Pulsá Calibrar.';fps=0;")
a=s.index('function guide(){');b=s.index('function calibrate(){',a)
s=s[:a]+"""function guide(){
 const key=target(),name=key==='rest'?'PAUSA':list().find(i=>i[0]===key)[2];
 for(const el of board.children)el.classList.toggle('cal-target',el.dataset.key===key);
 cal.next=performance.now()+2200;cal.waiting=false;
 $('instruction').textContent=(cal.index+1)+'/'+cal.keys.length+': mirá '+name;
 $('capture').disabled=false;
 $('capture').textContent='Capturar ahora';
 status('Mirá '+name+' sin mover el teléfono. Captura automática en 2 s.');
}
"""+s[b:]
rep('cal={keys:', 'calibrationState="Calibrando…";cal={keys:')
a=s.index('function finishSample(){');b=s.index('function draw(',a)
s=s[:a]+"""function finishSample(){
 const c=cal.capture,k=target();cal.capture=null;
 if(c.data.length<12){
  cal.waiting=true;cal.next=null;
  status('Solo '+c.data.length+' muestras de '+k+'. Mirá el objetivo y pulsá Capturar ahora.');
  $('capture').disabled=false;$('capture').textContent='Reintentar';
  return;
 }
 cal.samples[k]=c.data;cal.index++;
 if(cal.index<cal.keys.length){guide();return;}
 try{
  const candidate=CursorGaze.calibrateScreen(cal.samples,calPoints,cardGeometry());
  endCalibration();screenModel=candidate;model=candidate;armed=true;dwell.reset();smoothed=null;
  const r=board.getBoundingClientRect();calGeometry={x:r.x,y:r.y,w:r.width,h:r.height};
  calibrationState='Calibración válida · '+Math.round(candidate.worst*100)+'% · '+({both:'ambos ojos',left:'ojo izquierdo',right:'ojo derecho'}[candidate.mode]);
  status(calibrationState);refresh();
 }catch(e){endCalibration();invalidate(e.message);$('visionStats').textContent=e.message;}
}
"""+s[b:]
a=s.index('function process(');b=s.index('function loop(',a)
s=s[:a]+"""function process(f,t,p,count){
 $('signal').textContent=f?'Ojos detectados':'Sin señal fiable';
 if(f&&!previewBase)previewBase=[...f];
 if(cal&&!cal.capture&&!cal.waiting&&t>=cal.next){
  cal.capture={start:t,data:[]};$('capture').disabled=true;
 }
 if(cal){
  if(cal.capture){
   const c=cal.capture;
   if(t>=c.start+350&&f)c.data.push(f);
   $('capture').textContent='Muestras: '+c.data.length;
   if((t-c.start>=2400&&c.data.length>=12)||t-c.start>=5500){finishSample();return;}
  }
  if(t-lastDiag>200){
   lastDiag=t;
   $('visionStats').textContent=['MediaPipe · '+fps.toFixed(1)+' FPS','Puntos: '+(p?.length||0),'Objetivo: '+target(),'Muestras: '+(cal.capture?.data.length||0),cal.waiting?'Reintentar captura':'Paso '+(cal.index+1)+' de '+cal.keys.length].join(String.fromCharCode(10));
  }
  hideCursor();return;
 }
 const pos=screenModel?CursorGaze.projectCalibrated(screenModel,f):CursorGaze.previewCursor(f,previewBase);
 const visible=panel.hidden?showCursor(pos):null;
 if(!visible)hideCursor();
 if(cursor)cursor.classList.toggle('previewCursor',!!pos?.preview);
 let key=null;
 if(visible&&pos?.valid&&screenModel){
  const geo=cardGeometry();
  const raw=CursorGaze.hitCard(pos,geo.cards,geo.neutral);
  const displayed=CursorGaze.hitCard(visible,geo.cards,geo.neutral);
  if(raw===displayed)key=displayed;
 }
 const active=armed&&panel.hidden&&!!screenModel;
 let r={progress:0,fire:null};
 if(active){
  r=dwell.step(key,t,Number($('duration').value));paint(key,r.progress);
  if(r.fire){send(r.fire,'Mirada');const el=board.querySelector('[data-key="'+r.fire+'"]');if(el){el.classList.add('confirmed');setTimeout(()=>el.classList.remove('confirmed'),900);}}
 }else{dwell.reset();paint(null);}
 if(t-lastDiag>200){
  lastDiag=t;
  const raw=f?'Iris X/Y: '+((f[0]+f[2])/2).toFixed(3)+' / '+((f[1]+f[3])/2).toFixed(3):'Iris: sin señal válida';
  const mapped=visible?'Cursor: '+Math.round(visible.x*100)+'%, '+Math.round(visible.y*100)+'%':'Cursor: sin señal';
  const reason=!screenModel?calibrationState:!f?'Señal ocular rechazada':!active?'Mirada desactivada':!pos?.valid?'Fuera del área calibrada':!key?'Fuera de tarjeta o en tránsito':dwell.lock?'Mensaje emitido · cambiar de tarjeta':'Fijación '+Math.round(r.progress*100)+'%';
  $('visionStats').textContent=['MediaPipe · '+fps.toFixed(1)+' FPS','Rostros: '+count+' · Puntos: '+(p?.length||0),raw,mapped,'Tarjeta: '+(key||'—'),screenModel?calibrationState:'Cursor naranja de prueba · sin voz',reason].join(String.fromCharCode(10));
  if(screenModel)status(reason+(key?' · '+(list().find(i=>i[0]===key)?.[2]||'PAUSA'):''));
  else if($('status').textContent!==calibrationState)status(calibrationState);
 }
}
"""+s[b:]
# Preserve calibration until board actually changes dimensions; settings overlay/scroll is not a change of normalized geometry.
rep('if(Math.max(Math.abs(r.x-g.x),Math.abs(r.y-g.y),Math.abs(r.width-g.w),Math.abs(r.height-g.h))>6){','if(Math.max(Math.abs(r.width-g.w),Math.abs(r.height-g.h))>12){')
rep("  endCalibration();invalidate('Cambió la geometría del tablero. Recalibrá.');","  endCalibration();invalidate('Cambió el tamaño del tablero. Volvé a calibrar.');")
# A failed calibration is visible even when diagnostics are closed.
s+="""
$('status').addEventListener('click',()=>{if(!screenModel&&!cal)alert(calibrationState);});
$('recenter').onclick=()=>{if(!cal&&!screenModel){previewBase=null;smoothed=null;status(calibrationState);}};
"""
p.write_text(s)
h=w/'index.html';s=h.read_text()
rep('<div id="visionStats">MediaPipe: sin iniciar</div>','<div id="visionStats">MediaPipe: sin iniciar</div><button id="recenter" aria-label="Centrar cursor de prueba">Centrar</button>')
h.write_text(s)
# Recenter only the uncalibrated cursor, never the active selection.
with (w/'style.css').open('a') as f:f.write("""
#gazeCursor.previewCursor{border-color:#ffb65d;box-shadow:0 0 0 3px #061323aa,0 0 14px #ffb65d}
#status{white-space:normal;overflow:auto;cursor:pointer}
#visionStats{white-space:pre-line;max-height:148px;overflow:auto;pointer-events:auto}
#recenter{font-size:.65rem;padding:3px;min-height:32px;pointer-events:auto}
body.calibrating #recenter{display:none}
body.calibrating .tile.cal-target{outline:4px solid #54f5d9;outline-offset:-8px;opacity:1}
body.calibrating #visionLab{pointer-events:none}
""")
test=Path(sys.argv[1])/'tests/calibration.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const C=require('../android/app/src/main/assets/www/cursor_gaze.js');
const f=(x,y)=>[x,y,x,y,0,.3], cloud=(x,y)=>Array.from({length:24},(_,i)=>f(x+(i%4-1.5)*.001,y+(i%3-1)*.001));
const points={rest:{x:.5,y:.5},water:{x:.25,y:.25},hug:{x:.75,y:.25},play:{x:.25,y:.75},resting:{x:.75,y:.75}};
const samples={rest:cloud(.5,0),water:cloud(.45,-.04),hug:cloud(.55,-.04),play:cloud(.45,.04),resting:cloud(.55,.04)};
const geo={cards:Object.entries(points).filter(([k])=>k!=='rest').map(([key,p])=>({key,left:p.x-.24,right:p.x+.24,top:p.y-.24,bottom:p.y+.24})),neutral:{x:.5,y:.5,rx:.05,ry:.05}};
const cal=C.calibrateScreen(samples,points,geo);
for(const [key,fs] of Object.entries(samples))for(const v of fs)assert.equal(C.hitCard(C.projectCalibrated(cal,v),geo.cards,geo.neutral),key);
assert.throws(()=>C.calibrateScreen(Object.fromEntries(Object.keys(samples).map(k=>[k,cloud(.5,0)])),points,geo));
const p=C.previewCursor(f(.55,0),f(.5,0));assert(p.x>.5);assert.equal(C.hitCard(p,geo.cards,geo.neutral),null);
console.log('OK: calibración validada con muestras separadas; señal plana rechazada; cursor de prueba sin emisión.');
""")
print('Mi Voz 0.7: calibración automática, diagnóstico persistente y cursor de prueba')
