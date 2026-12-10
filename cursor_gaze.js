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

// Estimate screen coordinates from both irises, not a discrete nearest-centre decision.
function eyeVector(f){return [(f[0]+f[2])/2,(f[1]+f[3])/2];}
function fitScreen(model,points){
 const rows=Object.entries(model.centers).map(([key,f])=>({key,v:eyeVector(f),p:points[key]}));
 if(rows.some(r=>!r.p))throw Error('Faltan coordenadas de calibración');
 const mean=(a)=>a.reduce((s,v)=>s+v,0)/a.length;
 const u=[0,1].map(i=>mean(rows.map(r=>r.v[i])));
 const p={x:mean(rows.map(r=>r.p.x)),y:mean(rows.map(r=>r.p.y))};
 const scale=[0,1].map(i=>Math.max(.001,...rows.map(r=>Math.abs(r.v[i]-u[i]))));
 const rs=rows.map(r=>({...r,z:r.v.map((v,i)=>(v-u[i])/scale[i])}));
 let a=0,b=0,c=0;for(const r of rs){a+=r.z[0]**2;b+=r.z[0]*r.z[1];c+=r.z[1]**2;}
 if(rows.length>3&&(a*c-b*b)<.06)throw Error('La calibración no distingue los dos ejes. Mirá cada tarjeta sin mover el teléfono.');
 // Small ridge handles a one-dimensional two-card board.
 a+=.012;c+=.012;const det=a*c-b*b;
 const weights=axis=>{let q=0,w=0;for(const r of rs){q+=r.z[0]*(r.p[axis]-p[axis]);w+=r.z[1]*(r.p[axis]-p[axis]);}return [(c*q-b*w)/det,(a*w-b*q)/det];};
 const screen={u,p,scale,wx:weights('x'),wy:weights('y'),rows:rs,two:rows.length===3};
 if(screen.two)screen.wy=[0,0];
 for(const r of rs){const s=projectScreen(screen,model.centers[r.key]);if(Math.hypot(s.x-r.p.x,s.y-r.p.y)>.18)throw Error('Calibración inconsistente en '+r.key);}
 return screen;
}
function projectScreen(screen,f){
 if(!screen||!f||f.length!==6||!f.every(Number.isFinite))return null;
 const z=eyeVector(f).map((v,i)=>(v-screen.u[i])/screen.scale[i]);
 const dot=(w)=>w[0]*z[0]+w[1]*z[1];
 const x=screen.p.x+dot(screen.wx),y=screen.p.y+dot(screen.wy);
 const d=Math.min(...screen.rows.map(r=>Math.hypot(z[0]-r.z[0],screen.two?0:z[1]-r.z[1])));
 // Reject extrapolation outside the calibrated board, not just ambiguous classes.
 const valid=x>=0&&x<=1&&y>=0&&y<=1&&d<=2.2;
 return {x,y,d,valid,key:null};
}
function hitCard(pos,rects,neutral){
 if(!pos?.valid||!Number.isFinite(pos.x)||!Number.isFinite(pos.y))return null;
 if(neutral&&Math.hypot((pos.x-neutral.x)/neutral.rx,(pos.y-neutral.y)/neutral.ry)<=1)return 'rest';
 for(const r of rects){const mx=(r.right-r.left)*.035,my=(r.bottom-r.top)*.035;
  if(pos.x>=r.left+mx&&pos.x<=r.right-mx&&pos.y>=r.top+my&&pos.y<=r.bottom-my)return r.key;}
 return null;
}


function eyeMode(f,mode){
 if(mode==='left')return [f[0],f[1],f[0],f[1],f[4],f[5]];
 if(mode==='right')return [f[2],f[3],f[2],f[3],f[4],f[5]];
 return f;
}
function median(a){const s=[...a].sort((a,b)=>a-b),i=Math.floor(s.length/2);return s.length%2?s[i]:(s[i-1]+s[i])/2;}
function centersOf(samples,mode){return Object.fromEntries(Object.entries(samples).map(([k,fs])=>[k,Array.from({length:6},(_,i)=>median(fs.map(f=>eyeMode(f,mode)[i]))) ]));}
function calibrateScreen(samples,points,geo){
 const entries=Object.entries(samples);
 if(entries.length<3||entries.some(([k,fs])=>fs.length<12))throw Error('Faltan muestras de los objetivos.');
 const failures=[],candidates=[];
 for(const mode of ['both','left','right']){
  try{
   const train=Object.fromEntries(entries.map(([k,fs])=>[k,fs.filter((_,i)=>i%2===0)]));
   const test=Object.fromEntries(entries.map(([k,fs])=>[k,fs.filter((_,i)=>i%2===1)]));
   const centers=centersOf(train,mode),vectors=Object.values(centers).map(eyeVector);
   const span=[0,1].map(i=>Math.max(...vectors.map(v=>v[i]))-Math.min(...vectors.map(v=>v[i])));
   if(span[0]<.018||(entries.length>3&&span[1]<.012))throw Error('movimiento ocular insuficiente en '+(span[0]<.018?'X':'Y')+' (ΔX '+span[0].toFixed(3)+', ΔY '+span[1].toFixed(3)+')');
   const screen=fitScreen({centers},points);
   const scores=Object.fromEntries(Object.entries(test).map(([k,fs])=>[k,fs.filter(f=>hitCard(projectScreen(screen,eyeMode(f,mode)),geo.cards,geo.neutral)===k).length/fs.length]));
   const worst=Math.min(...Object.values(scores)),avg=Object.values(scores).reduce((a,b)=>a+b,0)/entries.length;
   if(worst<.7)throw Error(Object.entries(scores).map(([k,v])=>k+' '+Math.round(v*100)+'%').join(', '));
   const full=fitScreen({centers:centersOf(samples,mode)},points);
   candidates.push({screen:full,mode,scores,worst,avg,span});
  }catch(e){failures.push(mode+': '+e.message);}
 }
 if(!candidates.length)throw Error('No se pudo validar la mirada. '+failures.join(' | '));
 candidates.sort((a,b)=>b.worst-a.worst||b.avg-a.avg);
 return candidates[0];
}
function projectCalibrated(cal,f){return cal&&f?projectScreen(cal.screen,eyeMode(f,cal.mode)):null;}
function previewCursor(f,base){
 if(!f||!base||!f.every(Number.isFinite))return null;
 const v=eyeVector(f),b=eyeVector(base);
 return {x:clamp(.5+(v[0]-b[0])*7,0,1),y:clamp(.5+(v[1]-b[1])*10,0,1),valid:false,preview:true};
}

const api={locate,Fixation,fitScreen,projectScreen,hitCard,calibrateScreen,projectCalibrated,previewCursor};if(typeof module!=='undefined')module.exports=api;else root.CursorGaze=api;
})(globalThis);
