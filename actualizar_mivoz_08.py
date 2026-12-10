from pathlib import Path
import sys
w=Path(sys.argv[1])/'android/app/src/main/assets/www'
p=w/'app.js';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('let calibrationState=', 'let calibrationRetry=null;let calibrationState=')
rep('function invalidate(msg){calibrationState=', '''function invalidate(msg){
 calibrationRetry=null;for(const el of board.children){delete el.dataset.eyeScore;el.classList.remove('eyeBlocked');}
 $('calibrate').textContent='Calibrar';
 calibrationState=''')
rep(' invalidate();showPanel(false);\n requestAnimationFrame', ''' const retry=calibrationRetry;
 invalidate();showPanel(false);
 requestAnimationFrame''')
rep('cal={keys:[\'rest\',...list().map(i=>i[0])],index:0,samples:{},capture:null};',"""cal={keys:retry?.keys?.length?retry.keys:['rest',...list().map(i=>i[0])],index:0,samples:retry?.samples||{},capture:null};""")
rep('cal.next=performance.now()+2200;', 'cal.next=performance.now()+3000;')
rep("Captura automática en 2 s.","Captura automática en 3 s.")
a=s.index('function finishSample(){');b=s.index('function draw(',a)
s=s[:a]+"""function finishSample(){
 const c=cal.capture,k=target();cal.capture=null;
 if(c.data.length<12){cal.waiting=true;cal.next=null;status('Muestras insuficientes de '+k+'. Mirá el punto y pulsá Reintentar.');$('capture').disabled=false;$('capture').textContent='Reintentar';return;}
 cal.samples[k]=c.data;cal.index++;
 if(cal.index<cal.keys.length){guide();return;}
 const samples=cal.samples;
 try{
  const candidate=CursorGaze.adaptiveCalibration(samples,calPoints,cardGeometry());
  endCalibration();
  screenModel=candidate;model=candidate.enabled.length?candidate:null;armed=false;dwell.reset();smoothed=null;
  const r=board.getBoundingClientRect();calGeometry={x:r.x,y:r.y,w:r.width,h:r.height};
  const total=list().length,ok=candidate.enabled.length;
  const retryKeys=candidate.retry.length?candidate.retry:ok<total?list().map(i=>i[0]):[];
  calibrationRetry=retryKeys.length?{keys:retryKeys,samples}:null;
  $('calibrate').textContent=calibrationRetry?'Repetir puntos':'Calibrar';
  for(const el of board.querySelectorAll('.tile')){
   const k=el.dataset.key;el.dataset.eyeScore=Math.round(candidate.scores[k]*100)+'%';
   el.classList.toggle('eyeBlocked',!candidate.enabled.includes(k));
  }
  const labels=list().map(i=>i[2]+' '+Math.round(candidate.scores[i[0]]*100)+'%').join(' · ');
  calibrationState='Prueba experimental: '+ok+'/'+total+' tarjetas aptas. '+labels+(calibrationRetry?' · Repetí puntos pendientes.':' · Pulsá Mirada para probar.');
  status(calibrationState);refresh();
 }catch(e){endCalibration();invalidate(e.message);$('visionStats').textContent=e.message;}
}
"""+s[b:]
rep('CursorGaze.projectCalibrated(screenModel,f)','CursorGaze.adaptiveProject(screenModel,f)')
rep(' return {...smoothed,valid:pos.valid};',' return {...smoothed,valid:pos.valid,key:pos.key};')
rep('const raw=CursorGaze.hitCard(pos,geo.cards,geo.neutral);','const raw=CursorGaze.adaptiveHit(screenModel,pos,geo);')
rep('const displayed=CursorGaze.hitCard(visible,geo.cards,geo.neutral);','const displayed=CursorGaze.adaptiveHit(screenModel,visible,geo);')
rep("!active?'Mirada desactivada'","!active?calibrationState")
rep("if(screenModel)status(reason+(key?", "if(screenModel)status(reason+(active&&key?")
# Fix retry geometry invalidation even if no card passed.
rep('if(!calGeometry||(!cal&&!model))return;','if(!calGeometry||(!cal&&!screenModel))return;')
# Avoid silently using partial calibration as a validated AAC configuration.
rep("const active=armed&&panel.hidden&&!!screenModel;","const active=armed&&panel.hidden&&!!screenModel&&screenModel.enabled.length>0;")
# Give every target an explicit central fixation dot, including neutral.
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
body.calibrating #board .cal-target{position:relative}
body.calibrating #board .rest.cal-target{position:absolute}
body.calibrating #board .cal-target::after{content:'';position:absolute;left:50%;top:50%;width:14px;height:14px;border:3px solid white;background:#10bfa8;border-radius:50%;transform:translate(-50%,-50%);box-shadow:0 0 0 7px #13e5c566;pointer-events:none;z-index:3}
#board .tile[data-eye-score]::before{content:attr(data-eye-score);position:absolute;right:8px;top:8px;color:#86ffe0;font-size:.7rem;border:1px solid #3d987e;padding:3px 6px;border-radius:6px}
#board .tile.eyeBlocked::before{content:'Recalibrar · ' attr(data-eye-score);color:#ffc67c;border-color:#bd8542}
#board .tile.eyeBlocked{border-color:#8d633f}
body.calibrating #board .tile[data-eye-score]::before{display:none}
""")
test=Path(sys.argv[1])/'tests/adaptive.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const C=require('../android/app/src/main/assets/www/cursor_gaze.js');
const v=(x,y)=>[x,y,x,y,0,.3],cloud=(x,y)=>Array.from({length:30},(_,i)=>v(x+(i%5-2)*.001,y+(i%3-1)*.001));
const points={rest:{x:.5,y:.5},water:{x:.25,y:.25},hug:{x:.75,y:.25},play:{x:.25,y:.75},resting:{x:.75,y:.75}};
const geo={cards:Object.entries(points).filter(([k])=>k!=='rest').map(([key,p])=>({key,left:p.x-.24,right:p.x+.24,top:p.y-.24,bottom:p.y+.24})),neutral:{x:.5,y:.5,rx:.05,ry:.05}};
const data={rest:cloud(.5,0),water:cloud(.4,-.08),hug:cloud(.6,-.08),play:cloud(.4,.08),resting:cloud(.6,.08)};
const good=C.adaptiveCalibration(data,points,geo);assert.equal(good.enabled.length,4);
const bad=C.adaptiveCalibration({...data,water:cloud(.5,0)},points,geo);
assert(!bad.enabled.includes('water'));assert(bad.retry.includes('water'));assert(bad.enabled.length>=2);
assert(!C.adaptiveHit(bad,C.adaptiveProject(bad,v(.5,0)),geo)||C.adaptiveHit(bad,C.adaptiveProject(bad,v(.5,0)),geo)==='rest');
assert.equal(C.adaptiveHit(good,null,geo),null);
console.log('OK: calibración parcial, zonas ambiguas bloqueadas, neutral sin voz y reintento selectivo');
""")
print('Mi Voz 0.8: calibración adaptativa con reintento por tarjeta')
