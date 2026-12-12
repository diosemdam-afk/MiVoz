(function(root){
'use strict';
// Local, calibrated appearance classification; no continuous screen projection.
const W=24,H=12,N=W*H,COUNT=2*N,MAX=10;
const med=a=>{const b=[...a].sort((x,y)=>x-y);return b[Math.floor(b.length/2)];};
function valid(s){return !!s&&Array.isArray(s.f)&&s.f.length===6&&s.f.every(Number.isFinite)&&Array.isArray(s.image)&&s.image.length===COUNT&&s.image.every(x=>Number.isInteger(x)&&x>=0&&x<=255);}
function normalize(gray){
 if(gray.length!==N||!Array.from(gray).every(Number.isFinite))return null;
 const sorted=Array.from(gray).sort((a,b)=>a-b),lo=sorted[Math.floor(N*.08)],hi=sorted[Math.floor(N*.9)];
 if(hi-lo<18)return null;
 return Array.from(gray,x=>Math.round(255*Math.max(0,Math.min(1,(x-lo)/(hi-lo)))));
}
let canvas,ctx;
function crop(video,p,a,b,u,l){
 const vw=video.videoWidth,vh=video.videoHeight;
 if(!vw||!vh||video.readyState<2||![a,b,u,l].every(i=>p[i]&&Number.isFinite(p[i].x)&&Number.isFinite(p[i].y)))return null;
 const ax=p[a].x*vw,ay=p[a].y*vh,bx=p[b].x*vw,by=p[b].y*vh,len=Math.hypot(bx-ax,by-ay);
 if(len<22)return null;
 const ux=(bx-ax)/len,uy=(by-ay)/len,vx=-uy,vy=ux;
 const aperture=Math.abs((p[l].x-p[u].x)*vw*vx+(p[l].y-p[u].y)*vh*vy);
 if(aperture<4||aperture/len<.10||aperture/len>.6)return null;
 const height=len*.5,ox=(ax+bx)/2-ux*len/2-vx*height/2,oy=(ay+by)/2-uy*len/2-vy*height/2;
 for(const i of [0,1])for(const j of [0,1]){
  const x=ox+i*ux*len+j*vx*height,y=oy+i*uy*len+j*vy*height;
  if(x<0||x>=vw||y<0||y>=vh)return null;
 }
 if(!canvas){canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;ctx=canvas.getContext('2d',{willReadFrequently:true});}
 ctx.setTransform(W*ux/len,H*vx/height,W*uy/len,H*vy/height,-W*(ox*ux+oy*uy)/len,-H*(ox*vx+oy*vy)/height);
 try{
  ctx.drawImage(video,0,0,vw,vh);const rgba=ctx.getImageData(0,0,W,H).data;
  return normalize(Array.from({length:N},(_,i)=>.299*rgba[i*4]+.587*rgba[i*4+1]+.114*rgba[i*4+2]));
 }finally{ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,W,H);}
}
function capture(video,p,f){
 if(!p||p.length<478||!f||f.length!==6||!f.every(Number.isFinite))return null;
 try{const a=crop(video,p,33,133,159,145),b=crop(video,p,362,263,386,374);return a&&b?{f:Array.from(f),image:[...a,...b]}:null;}catch(e){return null;}
}
function distances(a,b){
 let pix=0;
 for(let i=0;i<COUNT;i++)pix+=Math.abs(a.image[i]-b.image[i]);
 const image=pix/COUNT/255;
 const iris=Math.sqrt([0,1,2,3].reduce((s,i)=>s+((a.f[i]-b.f[i])/(i%2?.035:.055))**2,0)/4);
 return {image,iris,total:.55*image/.16+.45*iris};
}
function score(sample,templates){
 const ds=templates.map(t=>distances(sample,t)).sort((a,b)=>a.total-b.total).slice(0,3);
 return {total:ds.reduce((s,d)=>s+d.total,0)/ds.length,image:ds.reduce((s,d)=>s+d.image,0)/ds.length};
}
function ranking(groups,sample){return groups.map(g=>({slot:g.slot,...score(sample,g.templates)})).sort((a,b)=>a.total-b.total);}
function predict(model,sample){
 if(!valid(sample)||!model)return null;
 if([4,5].some((i,j)=>Math.abs(sample.f[i]-model.head[j])>model.headTolerance[j]))return null;
 const [a,b]=ranking(model.groups,sample);
 if(!a||!b||a.total>model.limit||a.image>model.imageLimit||b.total-a.total<model.margin)return null;
 return a.slot;
}
function fit(rows){
 if(!Array.isArray(rows)||![3,5].includes(rows.length)||rows.some((r,i)=>r.slot!==i||!Array.isArray(r.samples)||r.samples.length<16||!r.samples.every(valid)))throw Error('Faltan imágenes válidas');
 const groups=rows.map(r=>({slot:r.slot,templates:r.samples.slice(0,MAX)}));
 const checks=rows.flatMap(r=>r.samples.slice(MAX).map(s=>({slot:r.slot,s})));
 const within=[],margins=[],images=[];
 for(const c of checks){
  const ranked=ranking(groups,c.s),own=ranked.find(x=>x.slot===c.slot),other=ranked.find(x=>x.slot!==c.slot);
  if(ranked[0].slot!==c.slot)continue;
  within.push(own.total);images.push(own.image);margins.push(other.total-own.total);
 }
 if(within.length/checks.length<.9||med(margins)<.12)throw Error('Las posiciones se parecen demasiado. Probá dos tarjetas o mejor luz.');
 const all=rows.flatMap(r=>r.samples),head=[4,5].map(i=>med(all.map(s=>s.f[i]))),headTolerance=[4,5].map((i,j)=>Math.min(.075,Math.max(.025,4*med(all.map(s=>Math.abs(s.f[i]-head[j]))))));
 const model={schema:1,groups,head,headTolerance,limit:Math.min(1.8,Math.max(.12,med(within)*2.5+.12)),imageLimit:Math.min(.38,Math.max(.065,med(images)*2.5+.03)),margin:Math.max(.07,Math.min(.35,med(margins)*.35))};
 for(const r of rows){const tests=r.samples.slice(MAX);if(tests.filter(s=>predict(model,s)===r.slot).length/tests.length<.75)throw Error('Una posición no se distingue con fiabilidad. Repetí la calibración.');}
 return model;
}
function unpack(m){
 if(!m||m.schema!==1||!Array.isArray(m.groups)||![3,5].includes(m.groups.length)||m.groups.some((g,i)=>g.slot!==i||!Array.isArray(g.templates)||g.templates.length!==MAX||!g.templates.every(valid)))return null;
 if(!Array.isArray(m.head)||m.head.length!==2||!m.head.every(Number.isFinite)||!Array.isArray(m.headTolerance)||m.headTolerance.length!==2||!m.headTolerance.every(x=>Number.isFinite(x)&&x>=.025&&x<=.075))return null;
 if(![m.limit,m.imageLimit,m.margin].every(Number.isFinite)||m.limit<.12||m.limit>1.8||m.imageLimit<.065||m.imageLimit>.38||m.margin<.07||m.margin>.35)return null;
 return m;
}
class Hold{
 constructor(){this.reset();}
 reset(){this.key=null;this.start=null;this.last=null;this.neutralSince=null;this.ready=false;}
 step(slot,t,enabled){
  if(!enabled){this.reset();return {progress:0,fire:null};}
  if(this.last===null||t<this.last||t-this.last>180){this.key=null;this.start=null;this.neutralSince=null;this.ready=false;}
  this.last=t;
  if(slot===0){if(this.neutralSince===null)this.neutralSince=t;if(t-this.neutralSince>=300)this.ready=true;}
  else this.neutralSince=null;
  if(!this.ready||slot===null||slot===0){this.key=null;this.start=null;return {progress:0,fire:null};}
  if(this.key!==slot){this.key=slot;this.start=t;}
  const progress=Math.min(1,(t-this.start)/1500);
  if(progress>=1){this.reset();return {progress:1,fire:slot};}
  return {progress,fire:null};
 }
}
const api={capture,normalize,fit,predict,unpack,Hold};
if(typeof module!=='undefined')module.exports=api;else root.PhotoGaze=api;
})(globalThis);