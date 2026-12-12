from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]);w=root/'android/app/src/main/assets/www'
shutil.copyfile('photo_gaze.js',w/'photo_gaze.js')
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<script src="gaze_assist.js"></script>','<script src="gaze_assist.js"></script><script src="photo_gaze.js"></script>')
rep('<button id="boardRestore">Recuperar calibración</button>','''<small id="photoExplain">Tablero sin puntero: calibra PAUSA y el centro de cada tarjeta. Guarda recortes de ambos ojos en escala de grises (24 × 12 píxeles por ojo) y posiciones de iris solo en el teléfono. Con autorización del adulto, pulsá Calibrar. Selección: 1,5 segundos de coincidencia continua. Borrar calibración elimina las referencias fotográficas guardadas. El motor de cursor queda solo en el laboratorio.</small><button id="boardRestore">Recuperar calibración fotográfica</button>''')
p.write_text(s)
p=w/'app.js';s=p.read_text()
rep('function process(f,t,p,count){','''function process(f,t,p,count){
 if(!EyeLab.isOpen()){processPhotoFrame(f,t,p);return;}''')
rep('function startBoardTraining(){','function legacyStartBoardTraining(){')
rep('function restoreBoardCalibration(){','function legacyRestoreBoardCalibration(){')
rep('function invalidate(msg){','function invalidate(msg){\n photoSession=null;if(photoHold)photoHold.reset();')
rep('function render(){','function render(){if(photoHold)photoHold.reset();')
rep('function showPanel(open){','function showPanel(open){if(photoHold)photoHold.reset();')
rep('function stop(){','function stop(){photoSession=null;if(photoHold)photoHold.reset();')
rep('function send(key,origin){','function send(key,origin){if(photoHold)photoHold.reset();')
# Previous versions call GazeAssist.frame before process; reflect photo posture check.
rep('headChanged:!!(boardEye&&f&&EyeLabEngine.headChanged(boardEye.headRef,f)),','headChanged:!!(photoSession&&f&&photoHeadMoved(f)),')
rep("armed:armed&&boardEye?.engine!=='neural'","armed:armed&&!!photoSession")
# Ensure legacy lab calibration is never advertised as photo calibration.
rep('installBoardCalibration(session,true);\n\n});','status("Eye Lab: para seleccionar tarjetas, calibrá las referencias fotográficas desde el tablero.");\n\n});') if 'installBoardCalibration(session,true);\n\n});' in s else None
s+="""
var photoSession=null,photoHold=new PhotoGaze.Hold(),photoStatusAt=0;
const PHOTO_KEY='mivoz.photo-gaze.v1.';
function photoKey(){return PHOTO_KEY+$('layout').value;}
function photoGeometry(){
 const els=[board.querySelector('.rest'),...board.querySelectorAll('.tile')];
 if(els.some(e=>!e)||els.length!==Number($('layout').value)+1)return null;
 return {w:window.innerWidth,h:window.innerHeight,videoW:video.videoWidth,videoH:video.videoHeight,points:els.map(e=>{const r=e.getBoundingClientRect();return [r.left+r.width/2,r.top+r.height/2];})};
}
function photoCompatible(a,b){
 return !!a&&!!b&&a.w===b.w&&a.h===b.h&&a.videoW===b.videoW&&a.videoH===b.videoH&&Array.isArray(a.points)&&a.points.length===b.points.length&&a.points.every((p,i)=>Array.isArray(p)&&p.length===2&&p.every((v,j)=>Number.isFinite(v)&&Math.abs(v-b.points[i][j])<=6));
}
function photoHeadMoved(f){
 return !!photoSession&&[4,5].some((i,j)=>Math.abs(f[i]-photoSession.model.head[j])>photoSession.model.headTolerance[j]);
}
function restoreBoardCalibration(){
 if(EyeLab.isOpen())return false;
 try{
  const d=JSON.parse(localStorage.getItem(photoKey()));
  if(!d||!PhotoGaze.unpack(d.model)||!photoCompatible(d.geometry,photoGeometry()))return false;
  installPhoto(d,false);return true;
 }catch(e){return false;}
}
function installPhoto(d,save){
 showPanel(false);photoSession=d;boardEye=null;screenModel=null;model={photo:true};armed=false;photoHold.reset();dwell.reset();hideCursor();paint(null);
 let saved=true;
 if(save){try{localStorage.setItem(photoKey(),JSON.stringify(d));}catch(e){saved=false;}}
 calibrationState=saved?'Referencias oculares disponibles. Pulsá Mirada y mirá PAUSA.':'Referencias activas, pero no se pudieron guardar.';
 refresh();status(calibrationState);
}
function startBoardTraining(){
 if(!running||EyeLab.isOpen())return;
 if(boardTraining){cancelBoardTraining();refresh();status('Calibración cancelada.');return;}
 if(cal)endCalibration();
 invalidate();showPanel(false);armed=false;hideCursor();paint(null);
 const geometry=photoGeometry();
 if(!geometry||!geometry.videoW||!geometry.videoH){status('Activá la cámara y esperá la imagen.');return;}
 const target=document.createElement('div');target.id='boardTrainingTarget';target.setAttribute('aria-hidden','true');document.body.append(target);
 boardTraining={photo:true,geometry,index:0,rows:[],samples:[],begin:performance.now(),lastSample:-Infinity,retries:0};
 $('boardTrainingCancel').hidden=false;
 refresh();$('calibrate').textContent='Calibrando…';
 for(const id of ['pagePrev','pageNext','pageSelect','quickHelp','layout','settings','eyeLabOpen','diagnose','arm'])$(id).disabled=true;
 photoTarget();
}
function photoTarget(){
 const c=boardTraining,pt=c.geometry.points[c.index],el=$('boardTrainingTarget');
 el.style.left=pt[0]+'px';el.style.top=pt[1]+'px';
 status('Calibración '+(c.index+1)+'/'+c.geometry.points.length+' · mirá '+(c.index===0?'PAUSA':'el punto verde')+' sin mover el teléfono.');
}
function trainPhoto(f,t,p){
 const c=boardTraining;
 if(!photoCompatible(c.geometry,photoGeometry())){cancelBoardTraining();refresh();status('Cambió el tablero o la cámara. Volvé a calibrar.');return;}
 const elapsed=t-c.begin;
 if(elapsed>=1200&&t-c.lastSample>=120&&c.samples.length<18){
  c.lastSample=t;
  const sample=PhotoGaze.capture(video,p,f);
  if(sample)c.samples.push(sample);
 }
 if(t-photoStatusAt>=300){photoStatusAt=t;status('Calibración '+(c.index+1)+'/'+c.geometry.points.length+' · '+c.samples.length+'/18 imágenes válidas');}
 if(c.samples.length<18){
  if(elapsed>8500){
   if(++c.retries>=3){cancelBoardTraining();refresh();status('No hay suficientes imágenes fiables. Probá mejor luz o dos tarjetas.');return;}
   c.samples=[];c.begin=t;c.lastSample=-Infinity;photoTarget();
  }
  return;
 }
 c.rows.push({slot:c.index,samples:c.samples});c.index++;c.samples=[];c.begin=t;c.lastSample=-Infinity;c.retries=0;
 if(c.index<c.geometry.points.length){photoTarget();return;}
 try{
  const result={geometry:c.geometry,model:PhotoGaze.fit(c.rows)};
  cancelBoardTraining();installPhoto(result,true);
 }catch(e){cancelBoardTraining();refresh();status('Calibración insuficiente: '+e.message);}
}
function processPhotoFrame(f,t,p){
 hideCursor();
 if(boardTraining?.photo){trainPhoto(f,t,p);return;}
 if(!panel.hidden||document.hidden||cal){photoHold.reset();paint(null);return;}
 if(!photoSession){photoHold.reset();paint(null);if(t-photoStatusAt>=450){photoStatusAt=t;status('Calibrá las imágenes de los ojos.');}return;}
 if(!photoCompatible(photoSession.geometry,photoGeometry())){
  invalidate('Cambió el tablero o la cámara. Recuperá o repetí la calibración fotográfica.');return;
 }
 const sample=PhotoGaze.capture(video,p,f);
 const slot=PhotoGaze.predict(photoSession.model,sample);
 const items=list(),key=slot===0?'rest':slot===null?null:items[slot-1]?.[0]||null;
 $('signal').textContent=slot===null?'Sin coincidencia fiable':'Ojos detectados';
 const r=photoHold.step(slot,t,armed&&running);
 // Preview lights the matched card even with the voice paused; never accumulates time while paused.
 paint(key,r.progress,slot!==null&&armed);
 if(r.fire!==null&&key&&key!=='rest'&&armed&&running&&panel.hidden&&!document.hidden){
  send(key,'Mirada fotográfica');
  const tile=[...board.querySelectorAll('.tile')].find(e=>e.dataset.key===key);
  if(tile){tile.classList.add('confirmed');setTimeout(()=>tile.classList.remove('confirmed'),900);}
  status('Seleccionado: '+last+' · mirá PAUSA para otra elección.');photoStatusAt=t;
 }else if(t-photoStatusAt>=250){
  photoStatusAt=t;
  status(!armed?'Prueba visual · pulsá Mirada para emitir':slot===null?'Sin coincidencia fiable':!photoHold.ready?'Mirá PAUSA antes de elegir':slot===0?'PAUSA · lista para elegir':'Fijando '+(items[slot-1]?.[2]||'')+' · '+Math.round(r.progress*100)+'%');
  $('visionStats').textContent='Clasificación fotográfica local · '+(slot===null?'sin coincidencia':key)+' · '+Math.round(r.progress*100)+'%';
 }
}
$('calibrate').onclick=startBoardTraining;
$('boardRestore').onclick=()=>{if(running&&!boardTraining&&!EyeLab.isOpen()){showPanel(false);if(!restoreBoardCalibration())status('No hay referencias compatibles. Calibrá nuevamente.');}};
$('boardForget').onclick=()=>{try{for(const n of [2,4])localStorage.removeItem(PHOTO_KEY+n);}catch(e){}invalidate('Referencias fotográficas eliminadas.');};
$('arm').onclick=()=>{
 if(boardTraining||EyeLab.isOpen()||!photoSession||!running)return;
 armed=!armed;photoHold.reset();dwell.reset();paint(null);hideCursor();refresh();
 status(armed?'Mirada activa · mirá PAUSA y luego una tarjeta durante 1,5 segundos.':'Mirada pausada · sin emisión ocular.');
};
$('layout').addEventListener('change',()=>{photoHold.reset();if(running&&!boardTraining&&!EyeLab.isOpen())restoreBoardCalibration();});
$('eyeEngine').disabled=true;
$('blinkPages').checked=false;$('blinkPages').disabled=true;
$('duration').value='1500';$('duration').disabled=true;
$('eyeLabApply').addEventListener('click',e=>{e.preventDefault();e.stopImmediatePropagation();status('Para el tablero sin puntero, cerrá Eye Lab y usá Calibrar.');},true);
document.addEventListener('visibilitychange',()=>{if(document.hidden){armed=false;photoHold.reset();paint(null);if(boardTraining?.photo)cancelBoardTraining();refresh();}});
"""
# The original initialization attaches startBoardTraining by name; the replacement is hoisted.
# Never leave arm disabled after training (original refresh governs model availability).
rep("for(const id of ['pagePrev','pageNext','pageSelect','quickHelp','layout','settings','eyeLabOpen','diagnose'])$(id).disabled=false;","for(const id of ['pagePrev','pageNext','pageSelect','quickHelp','layout','settings','eyeLabOpen','diagnose','arm'])$(id).disabled=false;")
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
#board .tile.active{border-color:#75ffe0!important;box-shadow:inset 0 0 0 3px #75ffe0,inset 0 0 30px #45e8cf55!important;background-color:#245f5d}
#photoExplain{display:block;font-size:.8rem;line-height:1.35;color:#cce8e6}
""")
(root/'tests/photo_gaze.test.cjs').write_text("""
const assert=require('node:assert/strict');
const A=require('../android/app/src/main/assets/www/photo_gaze.js');
const rows=Array.from({length:5},(_,slot)=>({slot,samples:Array.from({length:18},(_,i)=>({f:[.3+slot*.075,.01+slot*.025,.32+slot*.075,.015+slot*.025,.5,.4],image:Array.from({length:576},(_,j)=>((j+slot*37)%180<50?30:210)+i%3)}))}));
const m=A.fit(rows);
for(const r of rows)assert.equal(A.predict(m,r.samples[17]),r.slot);
assert.equal(A.predict(m,null),null);
assert.equal(A.predict(m,{...rows[2].samples[17],f:[...rows[2].samples[17].f.slice(0,4),.9,.9]}),null);
assert.equal(A.predict(m,{...rows[2].samples[17],image:Array(576).fill(128)}),null);
assert(A.unpack(JSON.parse(JSON.stringify(m))));
assert.throws(()=>A.fit(rows.map(r=>({...r,samples:rows[0].samples}))));
assert.equal(A.normalize(Array(288).fill(120)),null);
let h=new A.Hold(),fires=[];
for(let t=0;t<=350;t+=50)h.step(0,t,true);
for(let t=400;t<=3000;t+=50){const r=h.step(2,t,true);if(r.fire!==null)fires.push(t);}
assert.deepEqual(fires,[1900]);
h.reset();for(let t=0;t<=350;t+=50)h.step(0,t,true);
for(let t=400;t<1800;t+=50)assert.equal(h.step(2,t,true).fire,null);
assert.equal(h.step(null,1800,true).progress,0);
assert.equal(h.step(2,1850,true).progress,0);
assert.equal(h.step(2,1900,false).progress,0);
console.log('OK: imágenes, separación, señal incierta, 1500ms continuos y bloqueo de repetición');
""")
print('Mi Voz 0.20: clasificación fotográfica sin puntero')
