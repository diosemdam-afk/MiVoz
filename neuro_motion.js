(function(root){
'use strict';
// Visual-only avatar. No device commands, network, motor interface or physical units.
function direction(p){
 if(!p||!Number.isFinite(p.x)||!Number.isFinite(p.y)||p.x<0||p.x>1||p.y<0||p.y>1)return null;
 const x=p.x<.34?'left':p.x>.66?'right':'center';
 const y=p.y<.34?'up':p.y>.66?'down':'center';
 return x==='center'&&y==='center'?'center':x==='center'?y:y==='center'?x:x+'-'+y;
}
const labels={center:'Centro',left:'Izquierda',right:'Derecha',up:'Arriba',down:'Abajo','left-up':'Izquierda arriba','left-down':'Izquierda abajo','right-up':'Derecha arriba','right-down':'Derecha abajo'};
if(typeof module!=='undefined'){module.exports={direction};return;}
const $=id=>document.getElementById(id);
let active=false,last=null;
function start(){active=true;last=null;$('neuroMotionLayer').hidden=false;frame(null);}
function stop(){active=false;last=null;$('neuroMotionLayer').hidden=true;}
function frame(p){
 if(!active)return;
 const d=direction(p);
 if(d===last&&d!==null)return;
 last=d;
 const avatar=$('neuroMotionAvatar');
 avatar.dataset.pose=d||'center';
 avatar.classList.toggle('noSignal',!d);
 $('neuroMotionStatus').textContent=d?'Mirada estimada: '+labels[d]:'Sin señal estable · avatar en reposo';
}
root.NeuroMotion={start,stop,frame,isActive:()=>active};
})(globalThis);