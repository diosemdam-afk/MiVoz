(function(root){
'use strict';
const profiles={comfort:{dead:.018,jump:.105,cluster:.055,confirm:120,speed:.85,tau:125,ready:.045},balanced:{dead:.012,jump:.12,cluster:.065,confirm:85,speed:1.3,tau:85,ready:.045},fast:{dead:.008,jump:.14,cluster:.075,confirm:65,speed:1.8,tau:55,ready:.04}};
const dist=(a,b)=>Math.hypot(a.x-b.x,a.y-b.y);
const med=a=>{const b=[...a].sort((x,y)=>x-y);return b[b.length>>1];};
const center=a=>({x:med(a.map(p=>p.x)),y:med(a.map(p=>p.y))});
const valid=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y)&&p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1;
class Cursor{
 constructor(profile='comfort', smooth=null){this.smooth=smooth;this.configure(profile);}
 configure(profile){this.profile=profiles[profile]?profile:'comfort';this.cfg=profiles[this.profile];this.reset();}
 reset(){this.pos=null;this.anchor=null;this.history=[];this.pending=[];this.pendingAt=0;this.last=null;this.goodAt=null;this.rejected=0;this.smooth?.reset();}
 result(t,reliable,ready,reason){return {point:this.pos?{...this.pos}:null,show:!!this.pos&&this.goodAt!==null&&t-this.goodAt<=500,reliable,ready,reason,rejected:this.rejected};}
 step(p,t){
  const c=this.cfg;
  const gap=this.last===null||t<this.last||t-this.last>250;
  const dt=gap?0:Math.min(100,t-this.last);
  this.last=t;
  if(gap){this.pending=[];this.history=[];this.anchor=null;this.smooth?.reset();}
  if(!valid(p)){this.pending=[];this.history=[];return this.result(t,false,false,'Señal perdida');}
  // A single anomalous sample cannot move the pointer. A sustained new direction can.
  if(!this.anchor||dist(p,this.anchor)>c.jump){
   if(!this.pending.length||dist(p,center(this.pending))>c.cluster){this.pending=[p];this.pendingAt=t;}
   else this.pending.push(p);
   if(this.pending.length<3||t-this.pendingAt<c.confirm){if(this.anchor)this.rejected++;return this.result(t,false,false,'Confirmando movimiento');}
   this.history=this.pending.slice(-5);this.anchor=center(this.history);this.pending=[];
  }else{
   this.pending=[];this.history.push(p);if(this.history.length>5)this.history.shift();this.anchor=center(this.history);
  }
  this.goodAt=t;
  const target=this.anchor;
  const smoothed=this.smooth?.step(target,t)??target;
  if(!this.pos)this.pos={...target};
  const d=dist(smoothed,this.pos);
  if(d>c.dead&&dt>0){
   const step=Math.min(d-c.dead*.45,c.speed*dt/1000,this.smooth?d:d*(1-Math.exp(-dt/c.tau)));
   this.pos={x:this.pos.x+(smoothed.x-this.pos.x)*step/d,y:this.pos.y+(smoothed.y-this.pos.y)*step/d};
  }
  const ready=dist(this.pos,target)<=c.ready&&dist(this.pos,p)<=c.ready&&this.history.length>=3;
  return this.result(t,true,ready,ready?'Fijación estable':'Desplazamiento suave');
 }
}
class Dwell{
 constructor(){this.reset();}
 reset(){this.key=null;this.ms=0;this.last=null;this.missingAt=null;this.lock=null;this.awayMs=0;this.awayKey=null;this.previous=null;}
 step(key,t,required,enabled=true){
  const gap=this.last===null||t<this.last||t-this.last>250;
  const dt=gap?0:t-this.last;this.last=t;
  if(gap||!enabled){this.key=null;this.ms=0;this.previous=null;this.missingAt=null;this.awayMs=0;this.awayKey=null;}
  if(!enabled)return {key:null,progress:0,fire:null};
  if(this.lock){
   if(key&&key!==this.lock){if(this.awayKey!==key){this.awayKey=key;this.awayMs=0;}else this.awayMs+=dt;
    if(this.awayMs>=350){this.lock=null;this.awayKey=null;this.awayMs=0;this.key=null;this.ms=0;}
   }else{this.awayMs=0;this.awayKey=null;}
   if(this.lock)return {key:null,progress:0,fire:null};
  }
  if(!key){
   if(this.missingAt===null)this.missingAt=t;
   if(t-this.missingAt>180){this.key=null;this.ms=0;}
   this.previous=null;
   return {key:this.key,progress:this.key?Math.min(1,this.ms/required):0,fire:null,paused:true};
  }
  if(key==='rest'){this.key=null;this.ms=0;this.previous=null;this.missingAt=null;return {key:null,progress:0,fire:null};}
  if(this.key!==key||this.missingAt!==null&&t-this.missingAt>180){this.key=key;this.ms=0;}
  else if(this.previous===key)this.ms+=dt;
  this.previous=key;this.missingAt=null;
  const progress=Math.min(1,this.ms/required);
  if(progress>=1){this.lock=key;this.key=null;this.ms=0;this.previous=null;return {key,progress:1,fire:key};}
  return {key,progress,fire:null};
 }
}
const api={Cursor,Dwell,profiles};if(typeof module!=='undefined')module.exports=api;else root.GazeStability=api;
})(globalThis);