(function(root){
'use strict';
const E=root.EyeLabEngine;
const $=id=>document.getElementById(id);
const stableCursor=new GazeStability.Cursor('fine');
const trainPoints=[{x:.5,y:.5},...[.15,.5,.85].flatMap(y=>[.15,.5,.85].filter(x=>x!==.5||y!==.5).map(x=>({x,y})))];
const testPoints=[{x:.32,y:.28},{x:.72,y:.37},{x:.25,y:.73},{x:.68,y:.76},{x:.52,y:.19}];
let opened=false,stage='idle',index=0,rows=[],checks=[],model=null,cv=0,smooth=null,base=null,current=[],begin=0,lastFrame=0,geometry=null,lastUI=0,report=null,headRef=null;
const field=()=>$('eyeLabField').getBoundingClientRect();
const point=()=> (stage==='train'?trainPoints:testPoints)[index];
const info=text=>$('eyeLabInfo').textContent=text;
const reset=()=>{NeuroMotion.stop();$('neuroMotionStart').disabled=true;$('neuroMotionStart').textContent='NeuroMotion';stableCursor.reset();EyeGame.stop();$('eyeGameStart').disabled=true;$('eyeGameLevel').disabled=true;$('eyeGameStart').textContent='Jugar';stage='idle';index=0;rows=[];checks=[];model=null;cv=0;current=[];smooth=null;base=null;report=null;headRef=null;geometry=null;$('eyeLabTarget').hidden=true;$('eyeLabPointer').hidden=true;$('eyeLabMetrics').textContent='Sin calibración';$('eyeLabStart').disabled=false;$('eyeLabValidate').disabled=true;$('eyeLabApply').disabled=true;$('eyeLabReport').hidden=true;};
function place(el,p){el.style.left=(p.x*100)+'%';el.style.top=(p.y*100)+'%';el.hidden=false;}
function setup(next,t){NeuroMotion.stop();$('neuroMotionStart').disabled=true;$('neuroMotionStart').textContent='NeuroMotion';stableCursor.reset();EyeGame.stop();$('eyeGameStart').disabled=true;$('eyeGameLevel').disabled=true;$('eyeGameStart').textContent='Jugar';stage=next;index=0;current=[];begin=t;smooth=null;geometry={w:field().width,h:field().height};$('eyeLabStart').disabled=true;$('eyeLabValidate').disabled=true;$('eyeLabApply').disabled=true;$('eyeLabReport').hidden=true;showTarget();}
function showTarget(){place($('eyeLabTarget'),point());$('eyeLabTarget').classList.remove('capturing');$('eyeLabPointer').hidden=true;info((stage==='train'?'Calibración ':'Validación ')+(index+1)+'/'+(stage==='train'?9:5)+' · Mirá el punto verde.');}
function nextTarget(t){const p=point();if(current.length<16){current=[];begin=t;info('Señal insuficiente. Repetimos este mismo punto.');return;}
 if(stage==='train'){rows.push({p,samples:current.slice()});if(index===0)headRef=E.headReference(rows);}else checks.push({p,predictions:current.slice()});
 index++;current=[];begin=t;
 if(index<(stage==='train'?9:5)){showTarget();return;}
 $('eyeLabTarget').hidden=true;
 if(stage==='train'){
  try{const result=E.train(rows,geometry.w,geometry.h);model=result.model;cv=result.cv;headRef=E.headReference(rows);stage='track';smooth=null;stableCursor.configure($('eyeStabilityProfile').value,model.mesh?.noise);
   info('Calibración solo con iris. Mové los ojos sin mover el cuello. Medí precisión o probá las tarjetas.');
   $('eyeLabMetrics').textContent='Modelo: '+model.name+' · Error interno '+cv.toFixed(1)+' px';
   $('eyeLabValidate').disabled=false;$('eyeLabApply').disabled=false;$('eyeGameStart').disabled=false;$('eyeGameLevel').disabled=false;$('neuroMotionStart').disabled=false;
  }catch(e){stage='idle';info('No se pudo entrenar: '+e.message);}
 }else{
  stage='track';smooth=null;stableCursor.reset();report=E.summarize(checks,geometry.w,geometry.h);
  $('eyeLabMetrics').textContent='Mediana '+report.median.toFixed(1)+' px · P90 '+report.p90.toFixed(1)+' px · Media '+report.mean.toFixed(1)+' px';
  $('eyeLabReport').hidden=false;$('eyeLabReport').textContent='Validación independiente (5 puntos): '+report.targets.map((r,i)=>(i+1)+': '+r.median.toFixed(0)+' px').join(' · ')+' | Error medio: '+report.normalized.toFixed(1)+'% de la diagonal.';
  info('Prueba terminada. El cursor sigue activo. Pulsá Probar tarjetas para transferir esta calibración al tablero.');$('eyeLabValidate').disabled=false;$('eyeLabApply').disabled=false;$('eyeGameStart').disabled=false;$('eyeGameLevel').disabled=false;$('neuroMotionStart').disabled=false;
 }
 $('eyeLabStart').disabled=false;
}
function frame(f,t){
 if(!opened)return;
 lastFrame=performance.now();
 if(geometry&&(Math.abs(field().width-geometry.w)>3||Math.abs(field().height-geometry.h)>3)){reset();info('Cambió el tamaño del área. Recalibrá.');return;}
 if(E.finite(f)&&!base)base=f.slice();
 const valid=E.finite(f),headMoved=valid&&headRef&&E.headChanged(headRef,f);
 $('eyeLabSignal').textContent=!valid?'Sin señal ocular válida':headMoved?'Cambió la posición de la cabeza: volvé a la posición inicial':'Señal ocular válida · cabeza estable';
 const collecting=stage==='train'||stage==='validate';
 if(collecting){
  const elapsed=t-begin;
  if(elapsed>=1800){$('eyeLabTarget').classList.add('capturing');if(valid&&!headMoved){if(stage==='train')current.push(f.slice());else{const p=E.predict(model,f);if(p&&Number.isFinite(p.x)&&Number.isFinite(p.y))current.push(p);}}}
  if(t-lastUI>200){lastUI=t;$('eyeLabMetrics').textContent=(elapsed<1800?'Preparación':'Captura')+' · '+current.length+' muestras · '+(valid?'ojos detectados':'sin señal');}
  // Hide predicted cursor during held-out targets to avoid feedback influencing the test.
  $('eyeLabPointer').hidden=true;
  if(elapsed>=3500&&current.length>=16||elapsed>=6500)nextTarget(t);
  return;
 }
 let p=valid&&model?E.predict(model,f):null;
 if(!p&&valid&&base&&!model)p={x:.5+((f[0]+f[2]-base[0]-base[2])/2)*7,y:.5+((f[1]+f[3]-base[1]-base[3])/2)*10};
 const result=stableCursor.step(valid&&!headMoved?p:null,t);
 const pointer=$('eyeLabPointer');
 if(result.show&&result.point){pointer.classList.toggle('uncalibrated',!model||!result.reliable);pointer.classList.toggle('signalHeld',!result.reliable);place(pointer,result.point);}
 else pointer.hidden=true;
 if(EyeGame.isActive())EyeGame.frame(model&&result.reliable?result.point:null,t);
 if(NeuroMotion.isActive())NeuroMotion.frame(model&&result.reliable&&result.ready?result.point:null);
 if(t-lastUI>200){lastUI=t;$('eyeLabXY').textContent=(result.point?'X '+Math.round(result.point.x*field().width)+' · Y '+Math.round(result.point.y*field().height)+' px':'X — · Y —')+' · '+result.reason+' · saltos filtrados: '+result.rejected;}
}
function init(onOpen,onClose,onApply){
 $('eyeStabilityProfile').onchange=()=>{stableCursor.configure($('eyeStabilityProfile').value,model?.mesh?.noise);NeuroMotion.frame(null);$('eyeLabPointer').hidden=true;EyeGame.pause();};
 $('eyeLabOpen').onclick=()=>{opened=true;$('eyeLab').hidden=false;reset();onOpen();info('Apoyá el teléfono a la altura de los ojos. Mantené el cuello quieto, mirá el centro y pulsá Calibrar 9 puntos.');};
 $('eyeLabClose').onclick=()=>{opened=false;reset();$('eyeLab').hidden=true;onClose();};
 $('eyeLabStart').onclick=()=>{reset();setup('train',performance.now());};
 $('neuroMotionStart').onclick=()=>{if(!model||stage!=='track')return;if(NeuroMotion.isActive()){NeuroMotion.stop();$('neuroMotionStart').textContent='NeuroMotion';info('Simulación finalizada. Calibración conservada.');return;}EyeGame.stop();$('eyeGameStart').textContent='Jugar';$('eyeGameLevel').disabled=false;NeuroMotion.start();$('neuroMotionStart').textContent='Salir de NeuroMotion';info('Simulación visual: mirá a distintos sectores. No mueve dispositivos ni activa la voz.');};
 $('eyeGameStart').onclick=()=>{if(!model||stage!=='track')return;NeuroMotion.stop();$('neuroMotionStart').textContent='NeuroMotion';if(EyeGame.isActive()){EyeGame.stop();$('eyeGameStart').textContent='Jugar';$('eyeGameLevel').disabled=false;info('Juego finalizado. Calibración conservada.');return;}EyeGame.start(Number($('eyeGameLevel').value));$('eyeGameStart').textContent='Salir del juego';$('eyeGameLevel').disabled=true;info('Conducí con los ojos. Mantené el cuello quieto. La voz permanece desactivada.');};
 $('eyeLabApply').onclick=()=>{if(!model||stage!=='track'||!headRef)return;NeuroMotion.stop();EyeGame.stop();const r=field();const session={model,headRef,source:{left:r.left,top:r.top,width:r.width,height:r.height},viewport:{w:window.innerWidth,h:window.innerHeight},report,cv,stabilityProfile:stableCursor.profile};opened=false;$('eyeLab').hidden=true;onApply(session);};
 $('eyeLabValidate').onclick=()=>{if(!model)return;checks=[];setup('validate',performance.now());};
 $('eyeLabCenter').onclick=()=>{if(!model){base=null;smooth=null;stableCursor.reset();}};
 setInterval(()=>{if(opened&&performance.now()-lastFrame>900){NeuroMotion.frame(null);EyeGame.pause();stableCursor.step(null,performance.now());$('eyeLabPointer').hidden=true;smooth=null;$('eyeLabSignal').textContent='Esperando cámara / señal';if(stage==='train'||stage==='validate'){current=[];begin=performance.now();}}},400);
}
root.EyeLab={init,frame,isOpen:()=>opened};
})(globalThis);