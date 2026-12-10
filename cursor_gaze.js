(function(root){
'use strict';
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function locate(model,f,points){
 if(!model||!f||!f.every(Number.isFinite))return null;
 const ranked=Object.entries(model.centers).map(([key,c])=>({key,d:Math.sqrt(f.reduce((sum,v,i)=>sum+((v-c[i])/model.scales[i])**2*(i>=4?.25:1),0)/f.length)})).sort((a,b)=>a.d-b.d);
 const a=ranked[0],b=ranked[1];
 if(!a||!b||ranked.some(r=>!points[r.key]))return null;
 const weights=ranked.map(r=>1/Math.pow(Math.max(.08,r.d),3));
 const total=weights.reduce((s,v)=>s+v,0);
 const x=ranked.reduce((s,r,i)=>s+points[r.key].x*weights[i],0)/total;
 const y=ranked.reduce((s,r,i)=>s+points[r.key].y*weights[i],0)/total;
 const limit=Math.max(model.radius[a.key],Math.min(3.5,model.separation*.65));
 const valid=a.d<=limit&&b.d-a.d>=.22&&a.d<=b.d*.82;
 return {x:clamp(x,0,1),y:clamp(y,0,1),key:valid?a.key:null,nearest:a.key,d:a.d,margin:b.d-a.d,valid};
}
class Fixation{
 constructor(){this.reset();}
 reset(){this.key=null;this.start=0;this.last=null;this.lock=null;this.away=null;}
 step(key,t,ms){
  if(this.last!==null&&(t-this.last>450||t<this.last)){this.key=null;this.away=null;}
  this.last=t;
  if(this.lock){
   // Only a reliably different gaze releases a selection, never loss of signal.
   if(key&&key!==this.lock){if(this.away===null)this.away=t;if(t-this.away>=350){this.lock=null;this.away=null;this.key=null;}}
   else this.away=null;
   if(this.lock)return {progress:0,fire:null};
  }
  if(!key||key==='rest'){this.key=null;return {progress:0,fire:null};}
  if(this.key!==key){this.key=key;this.start=t;}
  const progress=clamp((t-this.start)/ms,0,1);
  if(progress>=1){this.lock=key;this.key=null;return {progress:1,fire:key};}
  return {progress,fire:null};
 }
}
const api={locate,Fixation};if(typeof module!=='undefined')module.exports=api;else root.CursorGaze=api;
})(globalThis);
