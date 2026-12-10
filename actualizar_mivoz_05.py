from pathlib import Path
import sys, shutil
w=Path(sys.argv[1])/'android/app/src/main/assets/www'
shutil.copyfile('cursor_gaze.js',w/'cursor_gaze.js')
h=w/'index.html'
s=h.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<script src="engine.js"></script>','<script src="engine.js"></script><script src="cursor_gaze.js"></script>')
rep('<button id="stop" disabled>Detener</button>','<button id="stop" disabled>Detener</button><button id="diagnose" aria-pressed="false">Diagnóstico</button>')
a=s.index('<div class="preview">');b=s.index('</div>',a)+6
preview=s[a:b];s=s[:a]+s[b:]
rep('<section id="board"', '<aside id="visionLab" aria-hidden="true">'+preview+'<div id="visionStats">MediaPipe: sin iniciar</div></aside><section id="board"')
rep('<button id="testVoice">Probar voz</button>','<button id="testVoice">Probar voz</button><label>Voz <select id="voiceMode"><option value="local">Voz incorporada</option><option value="android">Voz natural Android</option></select></label>')
h.write_text(s)
p=w/'app.js';s=p.read_text()
rep('const dwell=new Gaze.Dwell();','const dwell=new CursorGaze.Fixation();')
rep("function invalidate(msg){model=null;","function invalidate(msg){model=null;calPoints=null;smoothed=null;hideCursor();")
rep("function stop(){generation++;","function stop(){hideCursor();$('visionStats').textContent='MediaPipe: detenido';generation++;")
rep("status('Cargando modelo de visión…');","status('Cargando modelo de visión…');$('visionStats').textContent='Cargando MediaPipe…';")
rep("running=true;busy=false;","running=true;busy=false;fps=0;fpsCount=0;fpsAt=performance.now();$('visionStats').textContent='Modelo cargado; esperando rostro';")
rep("function calibrate(){", "function calibrate(){")
a=s.index('function calibrate(){');b=s.index('function draw(',a)
s=s[:a]+"""function calibrate(){
 if(!running||cal)return;
 invalidate();showPanel(false);
 requestAnimationFrame(()=>requestAnimationFrame(()=>{
  if(!running||cal)return;
  const rect=board.getBoundingClientRect();
  calPoints={};
  for(const el of board.children){const r=el.getBoundingClientRect();calPoints[el.dataset.key]={x:(r.x+r.width/2-rect.x)/rect.width,y:(r.y+r.height/2-rect.y)/rect.height};}
  cal={keys:['rest',...list().map(i=>i[0])],index:0,samples:{},capture:null};
  document.body.classList.add('calibrating');$('calControls').setAttribute('aria-hidden','false');guide();refresh();
 }));
}
function finishSample(){
 const c=cal.capture,k=target();cal.capture=null;
 if(c.data.length<12){status('Solo '+c.data.length+' muestras válidas. Revisá Diagnóstico, iluminación y distancia; repetí este punto.');$('capture').disabled=false;return;}
 cal.samples[k]=c.data;cal.index++;
 if(cal.index<cal.keys.length){guide();return;}
 try{
  const candidate=Gaze.fit(cal.samples);endCalibration();
  if(candidate.separation<1.4){invalidate('Calibración insuficiente: zonas similares ('+candidate.separation.toFixed(2)+'). Probá 2 opciones.');return;}
  model=candidate;armed=true;dwell.reset();smoothed=null;status('Mirada activa. Mové los ojos; fijá el cursor en una opción.');refresh();
 }catch(e){endCalibration();invalidate(e.message);}
}
"""+s[b:]
a=s.index('function process(');b=s.index("$('camera').onclick",a)
s=s[:a]+"""let calPoints=null,smoothed=null,cursor=null,fps=0,fpsCount=0,fpsAt=0,lastDiag=0;
function hideCursor(){if(cursor)cursor.hidden=true;}
function showCursor(pos){
 if(!pos){hideCursor();smoothed=null;return;}
 if(!cursor){cursor=document.createElement('div');cursor.id='gazeCursor';cursor.setAttribute('aria-hidden','true');document.body.append(cursor);}
 smoothed=smoothed?{x:.40*pos.x+.60*smoothed.x,y:.40*pos.y+.60*smoothed.y}:{x:pos.x,y:pos.y};
 const rect=board.getBoundingClientRect();
 cursor.style.left=(rect.left+rect.width*smoothed.x)+'px';cursor.style.top=(rect.top+rect.height*smoothed.y)+'px';
 cursor.classList.toggle('uncertain',!pos.valid);cursor.hidden=false;
}
function process(f,t,p,count){
 $('signal').textContent=f?'Ojos detectados':'Sin señal fiable';
 const pos=cal||!model?null:CursorGaze.locate(model,f,calPoints);
 if(t-lastDiag>200){
  lastDiag=t;
  const raw=p&&p.length>=478?'Iris X/Y: '+p[468].x.toFixed(3)+' / '+p[468].y.toFixed(3):'Iris: —';
  const mapped=pos?'Cursor '+Math.round(pos.x*100)+'%, '+Math.round(pos.y*100)+'% · '+(pos.key||'incierto')+' · d '+pos.d.toFixed(2):'Cursor: sin calibración/señal';
  $('visionStats').textContent='MediaPipe activo · '+fps.toFixed(1)+' FPS\\nRostros: '+count+' · Puntos: '+(p?.length||0)+'\\n'+raw+'\\n'+(f?'Señal ocular válida':'Señal rechazada')+'\\n'+mapped;
 }
 if(cal?.capture){
  const c=cal.capture;
  if(t>=c.start+350&&f)c.data.push(f);
  if(t-c.start>=2000&&c.data.length>=12||t-c.start>=5000)finishSample();
  return;
 }
 if(cal){hideCursor();return;}
 if(!panel.hidden){hideCursor();return;}
 showCursor(pos);
 if(!armed){if(running&&t-lastSignalUpdate>500){lastSignalUpdate=t;status(f?(model?'Mirada pausada. Pulsá Mirada.':'Ojos detectados. Pulsá Calibrar.'):'Buscando señal ocular válida. Abrí Diagnóstico.');}return;}
 // The continuous cursor is informative; only a confident classified target may speak.
 const key=pos?.key||null;
 const r=dwell.step(key,t,Number($('duration').value));
 paint(key,r.progress);
 if(r.fire){
  send(r.fire,'Mirada');
  const el=board.querySelector('[data-key="'+r.fire+'"]');
  if(el){el.classList.add('confirmed');setTimeout(()=>el.classList.remove('confirmed'),900);}
  status('Seleccionado: '+last+'. Mirá otra opción para volver a seleccionar.');
 }else if(t-lastSignalUpdate>250){
  lastSignalUpdate=t;
  const item=list().find(i=>i[0]===key);
  status(!f?'Sin señal ocular válida':dwell.lock?'Mensaje emitido · mirá otra opción':key==='rest'?'Zona neutral':item?item[2]+' · '+Math.round(r.progress*100)+'%':'Mirada incierta · no se emitirá voz');
 }
}
function loop(t){
 if(!running)return;
 raf=requestAnimationFrame(loop);
 if(t-lastInference<45||video.readyState<2||video.currentTime===lastFrame){
  if(t-lastGood>450){hideCursor();smoothed=null;if(armed){dwell.step(null,t,Number($('duration').value));paint(null);}}
  if(t-lastInference>1200&&t-lastDiag>500){lastDiag=t;$('visionStats').textContent='MediaPipe cargado · sin fotogramas nuevos';}
  if(cal?.capture&&t-cal.capture.start>=5000)finishSample();
  return;
 }
 lastInference=t;lastFrame=video.currentTime;
 try{
  const result=landmarker.detectForVideo(video,t),count=result.faceLandmarks.length,p=count===1?result.faceLandmarks[0]:null;
  const f=Gaze.features(p,video.videoWidth,video.videoHeight);
  fpsCount++;if(t-fpsAt>=1000){fps=fpsCount*1000/(t-fpsAt);fpsCount=0;fpsAt=t;}
  if(document.body.classList.contains('diagnostic'))draw(p);
  if(f)lastGood=t;
  process(f,t,p,count);
 }catch(e){stop();$('visionStats').textContent='Error MediaPipe: '+e.message;status('Error de visión: '+e.message);}
}
"""+s[b:]
# New mode and native speech option, without removing the reliable local recording fallback.
rep("function speak(text){try{","function speak(text){try{\n  if($('voiceMode').value==='android'&&window.NativeVoice?.speak){if(voiceAudio){voiceAudio.pause();voiceAudio=null;}window.NativeVoice.speak(text);return;}")
s+="""
$('diagnose').onclick=()=>{
 const active=document.body.classList.toggle('diagnostic');
 $('diagnose').setAttribute('aria-pressed',String(active));
 $('visionLab').setAttribute('aria-hidden',String(!active));
 if(active&&!running&&!busy)start();
};
try{const saved=localStorage.getItem('mivoz.voice');if(saved==='android')$('voiceMode').value=saved;$('voiceMode').onchange=()=>localStorage.setItem('mivoz.voice',$('voiceMode').value);}catch(_){}
"""
p.write_text(s)
css=w/'style.css'
with css.open('a') as f:f.write("""
/* Keep the actual video rendered even when the diagnostic panel is closed. */
.toolbar{grid-template-columns:repeat(5,minmax(0,1fr))}
.toolbar button{font-size:clamp(.65rem,2.5vw,.8rem)}
#visionLab{position:fixed;top:70px;right:8px;z-index:10;width:1px;height:1px;overflow:hidden;opacity:.01;pointer-events:none}
#visionLab .preview{width:144px;height:108px;max-height:none;position:relative}
#visionLab .preview video,#visionLab .preview canvas{display:block}
body.diagnostic #visionLab{width:min(94vw,340px);height:auto;opacity:1;background:#09192cee;border:1px solid #42d8e9;border-radius:12px;padding:8px;display:flex;gap:8px;align-items:center;box-shadow:0 4px 20px #0008}
#visionStats{white-space:pre-line;font-size:10px;line-height:1.45;color:#9fe9f4;overflow-wrap:anywhere;flex:1}
#gazeCursor{position:fixed;width:32px;height:32px;border:3px solid #64ffdd;box-shadow:0 0 0 3px #061323aa,0 0 20px #38eac5;border-radius:50%;transform:translate(-50%,-50%);z-index:20;pointer-events:none}
#gazeCursor::after{content:'';position:absolute;width:5px;height:5px;left:50%;top:50%;transform:translate(-50%,-50%);background:#fff;border-radius:50%}
#gazeCursor.uncertain{border-color:#ffc56d;box-shadow:0 0 0 3px #061323aa}
#gazeCursor[hidden]{display:none}
#board .tile.active{border-color:#58ffe0;box-shadow:inset 0 0 25px #3ff1e240}
#board .tile .bar{background:#64ffe2;height:12px}
""")
java=Path(sys.argv[1])/'android/app/src/main/java/ar/mivoz/app/MainActivity.java'
s=java.read_text()
s=s.replace('if (selected == null || v.getLocale().getCountry().equals("AR")) selected = v;\\n                    if (v.getLocale().getCountry().equals("AR")) break;','if (selected == null || (v.getQuality() + (v.getLocale().getCountry().equals("AR") ? 20 : 0)) > (selected.getQuality() + (selected.getLocale().getCountry().equals("AR") ? 20 : 0))) selected = v;')
s=s.replace('if (ready && tts != null) tts.speak(message, TextToSpeech.QUEUE_FLUSH, null, "mi-voz");','if (ready && tts != null) { tts.setPitch(1.08f); tts.setSpeechRate(0.94f); tts.speak(message, TextToSpeech.QUEUE_FLUSH, null, "mi-voz"); }')
java.write_text(s)
test=Path(sys.argv[1])/'tests/cursor.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const G=require('../android/app/src/main/assets/www/engine.js');
const C=require('../android/app/src/main/assets/www/cursor_gaze.js');
const f=(x,y)=>[x,y,x,y,0,.3];
const cloud=(x,y)=>Array.from({length:20},(_,i)=>f(x+(i%4-1.5)*.002,y+(i%3-1)*.002));
const points={rest:{x:.5,y:.5},water:{x:.25,y:.25},hug:{x:.75,y:.25},play:{x:.25,y:.75},resting:{x:.75,y:.75}};
const samples={rest:cloud(.5,0),water:cloud(.3,-.1),hug:cloud(.7,-.1),play:cloud(.3,.1),resting:cloud(.7,.1)};
const m=G.fit(samples);
for(const [key,p] of Object.entries(points)){const r=C.locate(m,samples[key][0],points);assert.equal(r.key,key);assert(Math.abs(r.x-p.x)<.03);assert(Math.abs(r.y-p.y)<.03);}
assert.equal(C.locate(m,null,points),null);assert.equal(C.locate(m,f(3,3),points).key,null);
const a=C.locate(m,f(.38,-.1),points),b=C.locate(m,f(.62,-.1),points);assert(a.x<b.x);
const d=new C.Fixation();let hits=[];
for(let t=0;t<=2500;t+=100){let r=d.step('water',t,1000);if(r.fire)hits.push(r.fire);}
for(let t=2600;t<=4400;t+=100){let r=d.step('hug',t,1000);if(r.fire)hits.push(r.fire);}
assert.deepEqual(hits,['water','hug']);
d.reset();d.step('water',0,1000);assert.equal(d.step(null,500,1000).fire,null);assert.equal(d.step('water',600,1000).progress,0);
console.log('OK: cursor en 4 cuadrantes, rechazo de señal, desplazamiento y fijación sin pausa obligatoria.');
""")
print('Mi Voz 0.5: diagnóstico, cursor continuo y fijación')
