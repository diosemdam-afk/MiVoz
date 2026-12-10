from pathlib import Path
import sys
root=Path(sys.argv[1]);w=root/'android/app/src/main/assets/www'
p=w/'app.js';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
# Direct board calibration, no overlay layout change, no legacy per-card geometry invalidation.
rep('function process(f,t,p,count){','function process(f,t,p,count){\n if(boardTraining){trainBoardFrame(f,t);return;}')
rep("if(gesture.block){boardHold.step(null,t,Number($('duration').value)||1500,false);boardStable.step(null,t);hideCursor();paint(null);return;}", """if(gesture.block&&gesture.ready){boardHold.step(null,t,Number($('duration').value)||1500,false);boardStable.step(null,t);if(cursor&&!cursor.hidden)cursor.classList.add('signalHeld');paint(null);return;}""")
# Cursor geometry must use current board coordinates, not invalidate when categories change.
a=s.index(' if(Math.abs(window.innerWidth-session.viewport.w)>3',s.index('function processBoardEye('))
b=s.index(' const pos=E.toBoard(',a)
s=s[:a]+""" if(!compatibleViewport(session)){
  invalidate('Cambió la orientación o el tamaño de pantalla. Recuperá la postura y calibrá el tablero.');return;
 }
 if(!panel.hidden){boardHold.step(null,t,1500,false);hideCursor();return;}
"""+s[b:]
rep('const result=boardStable.step(signal?pos:null,t);','''const preview=pos&&Number.isFinite(pos.x)&&Number.isFinite(pos.y)?{x:Math.max(0,Math.min(1,pos.x)),y:Math.max(0,Math.min(1,pos.y))}:null;
 const result=boardStable.step(preview,t);''')
rep('visible=showCursor({...result.point,valid:result.reliable},true);','visible=showCursor({...result.point,valid:signal&&result.reliable},true);')
rep("cursor.classList.toggle('signalHeld',!result.reliable);","cursor.classList.toggle('signalHeld',!signal||!result.reliable);")
# No invalid sample or stale point may accumulate time.
rep(' const r=boardHold.step(key,t,ms,enabled);',' const r=boardHold.step(key,t,ms,enabled&&signal);')
# Clear fixation on explicit pause; preserve stored calibration.
rep("if(armed){armed=false;dwell.reset();paint(null);","if(armed){armed=false;dwell.reset();if(boardHold)boardHold.reset();paint(null);")
rep("function showPanel(open){panel.hidden=!open;","function showPanel(open){if(open&&boardHold)boardHold.reset();panel.hidden=!open;")
rep("$('duration').onchange=()=>dwell.reset();","$('duration').onchange=()=>{dwell.reset();if(boardHold)boardHold.reset();};")
rep("function invalidate(msg){","function invalidate(msg){\n cancelBoardTraining();")
# Restore only in preview mode, never enable voice automatically on startup.
rep('raf=requestAnimationFrame(loop);}catch(e){','raf=requestAnimationFrame(loop);if(!EyeLab.isOpen())restoreBoardCalibration();}catch(e){')
# Use one common install function for laboratory and actual board.
a=s.index(' if(!running){status(',s.index('EyeLab.init('))
b=s.index('\n});',a)
s=s[:a]+""" if(!running){status('Cámara detenida. Activá la cámara.');return;}
 installBoardCalibration(session,true);
"""+s[b:]
# Avoid old render-time category-dependent geometry observer interfering with shared models.
rep('if(!calGeometry||(!cal&&!screenModel))return;','if(boardEye||boardTraining||!calGeometry||(!cal&&!screenModel))return;')
# Variables deliberately declared with var because original render/refresh runs before appended initializers.
s+="""
var boardTraining=null;
const BOARD_CAL_KEY='mivoz.board-calibration.v1';
function rectData(r){return {left:r.left,top:r.top,width:r.width,height:r.height};}
function compatibleViewport(session){return session&&Math.abs(window.innerWidth-session.viewport.w)<=3&&Math.abs(window.innerHeight-session.viewport.h)<=3;}
function saveBoardCalibration(session){
 try{
  const data={schema:1,model:EyeLabEngine.pack(session.model),headRef:session.headRef,source:session.source,viewport:session.viewport,stabilityProfile:session.stabilityProfile,cv:session.cv};
  localStorage.setItem(BOARD_CAL_KEY,JSON.stringify(data));return true;
 }catch(e){return false;}
}
function readBoardCalibration(){
 try{
  const d=JSON.parse(localStorage.getItem(BOARD_CAL_KEY));
  if(!d||d.schema!==1||!compatibleViewport(d))return null;
  const model=EyeLabEngine.unpack(d.model),r=d.source,h=d.headRef;
  if(!model||!r||![r.left,r.top,r.width,r.height].every(Number.isFinite)||r.width<=0||r.height<=0||!h||!Array.isArray(h.center)||!Array.isArray(h.tolerance)||h.center.length!==2||h.tolerance.length!==2||![...h.center,...h.tolerance].every(Number.isFinite)||h.tolerance.some(v=>v<=0))return null;
  return {...d,model};
 }catch(e){return null;}
}
function installBoardCalibration(session,save=false){
 if(cal)endCalibration();
 invalidate();showPanel(false);
 boardEye={...session,board:rectData(board.getBoundingClientRect())};
 boardStable=new GazeStability.Cursor(session.stabilityProfile);
 boardHold=new GazeStability.Dwell();
 model={eyeLab:true};armed=false;pageAwaitNeutral=false;smoothed=null;dwell.reset();paint(null);
 const saved=save?saveBoardCalibration(session):true;
 calibrationState=saved?'Calibración disponible · pulsá Mirada para habilitar voz.':'Calibración activa en memoria · no se pudo guardar. Pulsá Mirada.';
 $('calibrate').textContent='Calibrar';
 refresh();status(calibrationState);
}
function restoreBoardCalibration(){
 const session=readBoardCalibration();
 if(session){installBoardCalibration(session,false);pageAwaitNeutral=true;status('Calibración recuperada. Pulsá Mirada y mirá PAUSA para verificar.');return true;}
 return false;
}
function cancelBoardTraining(){
 if(!boardTraining)return;
 boardTraining=null;
 $('boardTrainingTarget')?.remove();
 $('boardTrainingCancel').hidden=true;
 $('calibrate').textContent='Calibrar';
 for(const id of ['pagePrev','pageNext','pageSelect','quickHelp','layout','settings','eyeLabOpen','diagnose'])$(id).disabled=false;
}
function startBoardTraining(){
 if(!running||EyeLab.isOpen())return;
 if(boardTraining){cancelBoardTraining();refresh();status('Calibración cancelada.');return;}
 if(cal)endCalibration();
 invalidate();showPanel(false);armed=false;
 const r=rectData(board.getBoundingClientRect());
 if(r.width<100||r.height<100){status('Tablero demasiado pequeño.');return;}
 const points=[{x:.5,y:.5},...[.12,.5,.88].flatMap(y=>[.12,.5,.88].filter(x=>x!==.5||y!==.5).map(x=>({x,y})))];
 const target=document.createElement('div');target.id='boardTrainingTarget';target.setAttribute('aria-hidden','true');document.body.append(target);
 boardTraining={source:r,viewport:{w:window.innerWidth,h:window.innerHeight},points,rows:[],index:0,samples:[],begin:performance.now(),last:0,ref:null};
 $('boardTrainingCancel').hidden=false;
 refresh();$('calibrate').textContent='Calibrando…';
 for(const id of ['pagePrev','pageNext','pageSelect','quickHelp','layout','settings','eyeLabOpen','diagnose'])$(id).disabled=true;
 placeTrainingTarget();
}
function placeTrainingTarget(){
 const c=boardTraining,p=c.points[c.index],r=c.source,el=$('boardTrainingTarget');
 el.style.left=(r.left+p.x*r.width)+'px';el.style.top=(r.top+p.y*r.height)+'px';
 status('Calibración '+(c.index+1)+'/9 · mirá el punto verde sin mover el teléfono.');
}
function trainBoardFrame(f,t){
 const c=boardTraining;if(!c)return;
 const r=rectData(board.getBoundingClientRect());
 if(!compatibleViewport(c)||['left','top','width','height'].some(k=>Math.abs(r[k]-c.source[k])>5)){
  cancelBoardTraining();refresh();status('El tablero cambió de tamaño. Repetí la calibración.');return;
 }
 const elapsed=t-c.begin;
 if(elapsed>=1600&&EyeLabEngine.finite(f)&&(!c.ref||!EyeLabEngine.headChanged(c.ref,f)))c.samples.push(f.slice());
 if(t-c.last>=250){c.last=t;status('Calibración '+(c.index+1)+'/9 · '+(elapsed<1600?'mirá el punto':'capturando '+c.samples.length+' muestras'));}
 if(elapsed<3400||c.samples.length<16&&elapsed<6500)return;
 if(c.samples.length<16){c.samples=[];c.begin=t;status('Señal insuficiente. Repetí el punto.');return;}
 c.rows.push({p:c.points[c.index],samples:c.samples});
 if(c.index===0)c.ref=EyeLabEngine.headReference(c.rows);
 c.index++;c.samples=[];c.begin=t;
 if(c.index<c.points.length){placeTrainingTarget();return;}
 try{
  const trained=EyeLabEngine.train(c.rows,c.source.width,c.source.height);
  if(!Number.isFinite(trained.cv)||trained.cv>Math.hypot(c.source.width,c.source.height)*.18)throw Error('Error interno demasiado alto. Repetí la calibración.');
  const session={model:trained.model,headRef:EyeLabEngine.headReference(c.rows),source:c.source,viewport:c.viewport,cv:trained.cv,stabilityProfile:$('eyeStabilityProfile').value};
  cancelBoardTraining();installBoardCalibration(session,true);
 }catch(e){cancelBoardTraining();refresh();status('No se pudo calibrar: '+e.message);}
}
$('calibrate').onclick=startBoardTraining;
$('boardTrainingCancel').onclick=()=>{cancelBoardTraining();refresh();status('Calibración cancelada.');};
$('boardRestore').onclick=()=>{if(running&&!boardTraining&&!EyeLab.isOpen()&&!restoreBoardCalibration())status('No hay calibración guardada compatible. Pulsá Calibrar.');};
$('boardForget').onclick=()=>{try{localStorage.removeItem(BOARD_CAL_KEY);}catch(e){}invalidate('Calibración eliminada. Pulsá Calibrar.');};
board.addEventListener('click',e=>{if(boardTraining){e.preventDefault();e.stopImmediatePropagation();}},true);
"""
# Training guard also applies to keyboard/voice controls.
rep("function send(key,origin){","function send(key,origin){if(boardTraining)return;")
# Restore on page changes without invalidating the persisted model.
rep("if(boardEye){boardStable.reset();boardHold.reset();pageAwaitNeutral=true;","if(boardEye){boardStable.reset();boardHold.reset();pageAwaitNeutral=true;")
# Include restore button status and direct board calibrating toggle.
rep("function refresh(){","function refresh(){if($('boardRestore'))$('boardRestore').disabled=!running||!!boardTraining;")
p.write_text(s)
h=w/'index.html';s=h.read_text()
rep('<button id="closePanel">Cerrar ajustes</button>','<button id="closePanel">Cerrar ajustes</button><button id="boardRestore">Recuperar calibración</button><button id="boardForget">Borrar calibración guardada</button>')
rep('<button id="calibrate" disabled>Calibrar</button>','<button id="calibrate" disabled>Calibrar</button><button id="boardTrainingCancel" hidden>Cancelar calibración</button>')
rep('Requiere Eye Lab y volver a PAUSA después del cambio.','Requiere calibrar la mirada y volver a PAUSA después del cambio.')
h.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
#boardTrainingTarget{position:fixed;width:22px;height:22px;transform:translate(-50%,-50%);background:#41edac;border:3px solid white;box-shadow:0 0 0 8px #41edac55,0 0 24px #41edac;z-index:80;border-radius:50%;pointer-events:none}
#boardTrainingCancel[hidden]{display:none!important}
#boardTrainingCancel{position:fixed;bottom:8px;right:8px;z-index:85;background:#172b3e;color:white;border:1px solid #88dacc}
#gazeCursor{z-index:90}
""")
# Update existing catalog assertions, which otherwise fail after adding pages.
test=root/'tests/communication_pages.test.cjs';s=test.read_text()
s=s.replace('A.pages(4).length,15','A.pages(4).length,19').replace('A.pages(2).length,30','A.pages(2).length,38').replace('Object.keys(A.phrases).length,60','Object.keys(A.phrases).length,76')
test.write_text(s)
(root/'tests/calibration_storage.test.cjs').write_text("""
const assert=require('node:assert/strict');
const E=require('../android/app/src/main/assets/www/eye_lab_engine.js');
const sample=(x,y)=>Array.from({length:24},()=>[.5+.12*(x-.5),.03+.08*(y-.5),.5+.1*(x-.5),.04+.075*(y-.5),.02,.3]);
const rows=[.12,.5,.88].flatMap(y=>[.12,.5,.88].map(x=>({p:{x,y},samples:sample(x,y)})));
const model=E.train(rows,400,600).model;
const restored=E.unpack(JSON.parse(JSON.stringify(E.pack(model))));
assert.deepEqual(E.predict(model,sample(.7,.4)[0]),E.predict(restored,sample(.7,.4)[0]));
assert.equal(E.unpack({name:model.name}),null);
const source={left:10,top:200,width:400,height:600};
const p=E.toBoard(E.predict(restored,sample(.75,.25)[0]),source,source);
assert(p.valid);assert.equal(E.cardAt(p,[{key:'right',left:.51,right:1,top:0,bottom:.49}],null),'right');
assert.equal(E.toBoard(E.predict(restored,null),source,source),null);
console.log('OK: persistencia, modelo reconstruido y coordenadas del tablero');
""")
print('Mi Voz 0.15: calibración persistente directa sobre tablero y entretenimiento')
