(function(root){
'use strict';
const goals=[{x:.22,y:.22},{x:.78,y:.24},{x:.78,y:.76},{x:.22,y:.78},{x:.5,y:.18},{x:.5,y:.82}];
const blocks=[{x:.42,y:.39,w:.16,h:.22}];
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const distance=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
const inside=(p,b)=>p.x>=b.x-.035&&p.x<=b.x+b.w+.035&&p.y>=b.y-.025&&p.y<=b.y+b.h+.025;
function create(level=1){return {level,index:0,car:{x:.5,y:.5},last:null,hold:0,elapsed:0,validMs:0,errors:[],hits:0,contact:false,done:false,paused:true};}
function update(s,p,t){
 if(s.done)return s;
 const gap=s.last===null||t<s.last||t-s.last>250;
 if(gap)s.hold=0;
 const dt=gap||s.paused?0:t-s.last;
 s.last=t;
 const valid=p&&Number.isFinite(p.x)&&Number.isFinite(p.y)&&p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1;
 s.elapsed+=dt;
 if(!valid){s.paused=true;s.hold=0;s.contact=false;return s;}
 s.paused=false;s.validMs+=dt;
 const target=goals[s.index],dx=p.x-s.car.x,dy=p.y-s.car.y,d=Math.hypot(dx,dy);
 const amount=d?Math.min(1,dt*.00065/d):0;
 const next={x:clamp(s.car.x+dx*amount,.04,.96),y:clamp(s.car.y+dy*amount,.035,.965)};
 const contact=s.level===2&&blocks.some(b=>inside(next,b));
 if(contact&&!s.contact)s.hits++;
 s.contact=contact;
 if(!contact)s.car=next;
 const radius=s.level===1?.105:.078;
 if(!contact&&distance(p,target)<=radius&&distance(s.car,target)<=radius){
  s.hold+=dt;
  if(dt>0)s.errors.push(distance(p,target));
  if(s.hold>=700){s.index++;s.hold=0;if(s.index===goals.length)s.done=true;}
 }else s.hold=0;
 return s;
}
const api={create,update,goals,blocks};
if(typeof module!=='undefined'){module.exports=api;return;}
const $=id=>document.getElementById(id);
let state=null,active=false,lastPaint=0;
function place(el,p){el.style.left=p.x*100+'%';el.style.top=p.y*100+'%';}
function render(force=false,t=0){
 if(!state)return;
 const s=state;place($('eyeGameCar'),s.car);
 const target=$('eyeGameGoal');target.hidden=s.done;
 if(!s.done){place(target,goals[s.index]);target.style.setProperty('--hold',Math.min(100,s.hold/7)+'%');}
 $('eyeGameObstacle').hidden=s.level!==2;
 if(!force&&t-lastPaint<160)return;lastPaint=t;
 $('eyeGameScore').textContent=s.index+'/'+goals.length+' destinos · '+s.hits+' contactos';
 $('eyeGameInfo').textContent=s.done?'¡Recorrido completo!':s.paused?'Pausa: recuperá una mirada estable':s.contact?'Rodeá el obstáculo mirando a un costado':'Mirá la estrella y mantené la vista 0,7 s';
 if(s.done){const mean=s.errors.length?s.errors.reduce((a,b)=>a+b,0)/s.errors.length:0;
 $('eyeGameInfo').textContent='¡Recorrido completo! '+(s.elapsed/1000).toFixed(1)+' s de juego · error durante fijaciones '+(mean*100).toFixed(1)+'% en coordenadas normalizadas. No es una medición clínica.';}
}
function start(level){state=create(level);if(level===2)state.car={x:.5,y:.82};active=true;lastPaint=0;$('eyeGameLayer').hidden=false;$('eyeGameScore').hidden=false;$('eyeGameInfo').hidden=false;render(true);}
function stop(){active=false;state=null;$('eyeGameLayer').hidden=true;$('eyeGameScore').hidden=true;$('eyeGameInfo').hidden=true;}
function frame(p,t){if(!active)return;update(state,p,t);render(false,t);}
function pause(){if(active&&state){state.last=null;state.hold=0;state.paused=true;state.contact=false;render(true);}}
root.EyeGame={start,stop,frame,pause,isActive:()=>active};
})(globalThis);