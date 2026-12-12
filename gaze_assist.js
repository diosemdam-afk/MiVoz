(function(root){
'use strict';
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const indices=[33,133,159,145,362,263,386,374,468,473];
function eyeCrop(points,w,h){
 if(!Array.isArray(points)||!Number.isFinite(w)||!Number.isFinite(h)||w<1||h<1)return null;
 const eyes=indices.map(i=>points[i]);
 if(eyes.some(p=>!p||!Number.isFinite(p.x)||!Number.isFinite(p.y)||p.x<0||p.x>1||p.y<0||p.y>1))return null;
 const xs=eyes.map(p=>p.x*w),ys=eyes.map(p=>p.y*h);
 const span=Math.max(...xs)-Math.min(...xs);
 if(span<24)return null;
 const x=clamp(Math.floor(Math.min(...xs)-span*.12),0,w),y=clamp(Math.floor(Math.min(...ys)-span*.14),0,h);
 const right=clamp(Math.ceil(Math.max(...xs)+span*.12),0,w),bottom=clamp(Math.ceil(Math.max(...ys)+span*.14),0,h);
 if(right-x<24||bottom-y<10)return null;
 return {x,y,w:right-x,h:bottom-y};
}
function signalState({running,visible,detected,valid,calibrated,headChanged,armed}){
 if(!running)return {tone:'none',text:'Sin cámara'};
 if(!visible)return {tone:'none',text:'Asistencia en pausa'};
 if(!detected)return {tone:'warn',text:'Ojos fuera de vista'};
 if(!valid)return {tone:'warn',text:'Señal ocular incierta'};
 if(!calibrated)return {tone:'warn',text:'Calibrá la mirada'};
 if(headChanged)return {tone:'warn',text:'Retomá la postura inicial'};
 return armed?{tone:'ok',text:'Señal disponible'}:{tone:'ok',text:'Prueba visual · sin voz ocular'};
}
let mode='off',back=null,board=null,lastFrame=-Infinity,lastDraw=-Infinity,live=false,currentState='none';
const $=id=>document.getElementById(id);
function label(tone,text){
 const el=$('assistSignal');if(!el)return;
 currentState=tone;
 el.dataset.tone=tone;
 if(el.textContent!==text)el.textContent=text;
}
function erase(canvas){
 if(!canvas)return;
 const ctx=canvas.getContext('2d');
 if(ctx)ctx.clearRect(0,0,canvas.width,canvas.height);
}
function clear(text='Sin cámara'){
 if(typeof document==='undefined')return;
 erase($('assistEyes'));erase(back);live=false;lastDraw=-Infinity;
 document.body.classList.remove('assist-live-bg');
 label('none',text);
 selection(null,0,false);
}
function mount(el){
 board=el;
 if(!back){back=document.createElement('canvas');back.id='assistBackground';back.width=480;back.height=160;back.setAttribute('aria-hidden','true');}
 if(mode==='background'&&back.parentNode!==el)el.prepend(back);
 else if(mode!=='background'&&back.parentNode)back.remove();
}
function configure(value){
 mode=['off','mini','background'].includes(value)?value:'off';
 document.body.dataset.gazeAssist=mode;
 $('assistStrip').hidden=mode==='off';
 if(board)mount(board);
 clear(mode==='off'?'Asistencia desactivada':'Activá la cámara');
}
function draw(canvas,video,crop,points,reticle){
 const ctx=canvas?.getContext('2d');if(!ctx)return;
 const W=canvas.width,H=canvas.height;
 ctx.clearRect(0,0,W,H);
 const k=Math.min(W/crop.w,H/crop.h),dw=crop.w*k,dh=crop.h*k,left=(W-dw)/2,top=(H-dh)/2;
 ctx.save();
 try{
  ctx.translate(W,0);ctx.scale(-1,1);
  ctx.drawImage(video,crop.x,crop.y,crop.w,crop.h,left,top,dw,dh);
  if(reticle){
   ctx.strokeStyle='#d7fff3';ctx.lineWidth=1;ctx.setLineDash([3,4]);
   ctx.beginPath();ctx.moveTo(W/2,top);ctx.lineTo(W/2,top+dh);ctx.stroke();ctx.setLineDash([]);
   for(const i of [468,473]){
    const p=points[i],x=left+(p.x*video.videoWidth-crop.x)*k,y=top+(p.y*video.videoHeight-crop.y)*k;
    ctx.beginPath();ctx.arc(x,y,3,0,Math.PI*2);ctx.stroke();
   }
  }
 }finally{ctx.restore();}
}
function frame(video,points,t,state){
 if(mode==='off')return;
 if(!state.running||!state.visible){clear(state.running?'Asistencia en pausa':'Sin cámara');return;}
 lastFrame=t;
 const crop=eyeCrop(points,video.videoWidth,video.videoHeight);
 const q=signalState({...state,detected:!!crop});
 label(q.tone,q.text);
 if(!crop||video.readyState<2){
  if(live){erase($('assistEyes'));erase(back);live=false;lastDraw=-Infinity;}
  document.body.classList.remove('assist-live-bg');selection(null,0,false);return;
 }
 if(!state.valid||state.headChanged){selection(null,0,false);document.body.classList.remove('assist-live-bg');}
 if(t-lastDraw<100)return;
 try{
  draw($('assistEyes'),video,crop,points,true);
  if(mode==='background'&&back&&state.valid&&!state.headChanged){
   draw(back,video,crop,points,false);
   document.body.classList.add('assist-live-bg');
  }else{erase(back);document.body.classList.remove('assist-live-bg');}
  live=true;lastDraw=t;
 }catch(e){clear('Vista de ojos no disponible');}
}
function tick(t){
 if(mode!=='off'&&live&&t-lastFrame>450)clear('Sin fotogramas recientes');
}
function selection(key,progress=0,reliable=true){
 if(mode==='off')return;
 const bar=$('assistProgress'),text=$('assistPercent');if(!bar||!text)return;
 const n=key&&key!=='rest'&&reliable&&currentState==='ok'&&Number.isFinite(progress)?clamp(progress,0,1):0;
 bar.style.width=(n*100)+'%';
 text.textContent=n>0?'Fijación '+Math.round(n*100)+'%':'Fijación —';
}
const api={eyeCrop,signalState,mount,configure,clear,frame,tick,selection};
if(typeof module!=='undefined')module.exports=api;else root.GazeAssist=api;
})(globalThis);