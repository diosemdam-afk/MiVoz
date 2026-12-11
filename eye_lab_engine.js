(function(root){
'use strict';
const mean=a=>a.reduce((s,v)=>s+v,0)/a.length;
const med=a=>{const b=[...a].sort((x,y)=>x-y),m=b.length>>1;return b.length%2?b[m]:(b[m-1]+b[m])/2};
const finite=f=>Array.isArray(f)&&f.length===6&&f.every(Number.isFinite);
const variants=[
 {name:'Ambos iris',v:f=>f.slice(0,4),ridge:.08},
 {name:'Promedio binocular',v:f=>[(f[0]+f[2])/2,(f[1]+f[3])/2],ridge:.03},
 {name:'Iris A',v:f=>f.slice(0,2),ridge:.03},
 {name:'Iris B',v:f=>f.slice(2,4),ridge:.03}
];
function solve(a,b){
 a=a.map((r,i)=>[...r,b[i]]);const n=b.length;
 for(let i=0;i<n;i++){let p=i;for(let j=i+1;j<n;j++)if(Math.abs(a[j][i])>Math.abs(a[p][i]))p=j;
 if(Math.abs(a[p][i])<1e-10)throw Error('Matriz singular');
 [a[i],a[p]]=[a[p],a[i]];const d=a[i][i];a[i]=a[i].map(v=>v/d);
 for(let j=0;j<n;j++)if(j!==i){const k=a[j][i];a[j]=a[j].map((v,h)=>v-k*a[i][h]);}}
 return a.map(r=>r[n]);
}
function fit(rows,variant){
 const data=rows.map(r=>({p:r.p,vs:r.samples.filter(finite).map(variant.v)}));
 if(data.some(r=>r.vs.length<10))throw Error('Muestras insuficientes');
 const centers=data.map(r=>r.vs[0].map((_,i)=>med(r.vs.map(f=>f[i]))));
 const center=centers[0].map((_,i)=>mean(centers.map(f=>f[i])));
 const scale=center.map((c,i)=>Math.max(.006,Math.sqrt(mean(centers.map(f=>(f[i]-c)**2)))));
 const features=f=>[1,...f.map((v,i)=>(v-center[i])/scale[i])];
 const z=centers.map(features),n=z[0].length;
 const a=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>z.reduce((s,r)=>s+r[i]*r[j],0)+(i===j&&i>0?variant.ridge:0)));
 const weights=key=>solve(a,Array.from({length:n},(_,i)=>z.reduce((s,r,j)=>s+r[i]*data[j].p[key],0)));
 return {name:variant.name,variant,center,scale,wx:weights('x'),wy:weights('y')};
}

const rbfVector=(f)=>f.slice(0,4);
function rbfFeatures(m,f){
 const z=rbfVector(f).map((v,i)=>(v-m.center[i])/m.scale[i]);
 return [1,...z,...m.prototypes.map(q=>Math.exp(-q.reduce((s,v,i)=>s+(v-z[i])**2,0)/(2*m.width*m.width)))];
}
function fitRbf(rows,width){
 const points=rows.map(r=>({p:r.p,v:[0,1,2,3].map(i=>med(r.samples.filter(finite).map(f=>f[i])))}));
 const center=[0,1,2,3].map(i=>mean(points.map(r=>r.v[i])));
 const scale=center.map((c,i)=>Math.max(.006,Math.sqrt(mean(points.map(r=>(r.v[i]-c)**2)))));
 const model={name:'Red RBF local',center,scale,width,prototypes:points.map(r=>r.v.map((v,i)=>(v-center[i])/scale[i]))};
 const z=points.map(r=>rbfFeatures(model,[...r.v,0,0])),n=z[0].length;
 const a=Array.from({length:n},(_,i)=>Array.from({length:n},(_,j)=>z.reduce((s,r)=>s+r[i]*r[j],0)+(i===j&&i>0?(i<=4?.12:.45):0)));
 const weights=key=>solve(a,Array.from({length:n},(_,i)=>z.reduce((s,r,j)=>s+r[i]*points[j].p[key],0)));
 return {...model,wx:weights('x'),wy:weights('y')};
}
function trainAdaptive(rows,w,h){
 const baseline=train(rows,w,h);
 const candidates=[baseline,...[.65,1.2,2].map(width=>{
  const errs=rows.map((r,i)=>{
   const m=fitRbf(rows.filter((_,j)=>j!==i),width);
   return med(r.samples.filter(finite).map(f=>error(predict(m,f),r.p,w,h)));
  });
  return {model:fitRbf(rows,width),cv:mean(errs)};
 })].sort((a,b)=>a.cv-b.cv);
 // Prefer the simpler baseline unless improvement is material on held-out targets.
 const chosen=candidates[0].cv<baseline.cv*.9?candidates[0]:baseline;
 return {...chosen,baselineCv:baseline.cv,candidates:candidates.map(x=>({name:x.model.name,cv:x.cv}))};
}

function predict(m,f){
 if(!m||!finite(f))return null;
 const z=m.name==='Red RBF local'?rbfFeatures(m,f):[1,...m.variant.v(f).map((v,i)=>(v-m.center[i])/m.scale[i])];
 const dot=w=>w.reduce((s,v,i)=>s+v*z[i],0);
 return {x:dot(m.wx),y:dot(m.wy)};
}
function error(p,q,w,h){return Math.hypot((p.x-q.x)*w,(p.y-q.y)*h);}
function train(rows,w,h){
 if(rows.length!==9)throw Error('Se requieren nueve puntos');
 const centers=rows.map(r=>[0,1,2,3].map(i=>med(r.samples.filter(finite).map(f=>f[i]))));
 const span=i=>Math.max(...centers.map(f=>f[i]))-Math.min(...centers.map(f=>f[i]));
 if(Math.max(span(0),span(2))<.008||Math.max(span(1),span(3))<.006)throw Error('No se distinguió el movimiento de los iris en ambos ejes. Mantené la cabeza quieta y mirá los puntos.');
 // Select on leave-one-target-out error, then refit on all 9. Independent validation is separate.
 const candidates=variants.map(v=>{
  const errs=rows.map((r,i)=>{const m=fit(rows.filter((_,j)=>j!==i),v);
   return med(r.samples.filter(finite).map(f=>error(predict(m,f),r.p,w,h)));});
  return {model:fit(rows,v),cv:mean(errs)};
 }).sort((a,b)=>a.cv-b.cv);
 return candidates[0];
}
function summarize(rows,w,h){
 const errors=rows.flatMap(r=>r.predictions.map(p=>error(p,r.p,w,h))).sort((a,b)=>a-b);
 if(!errors.length)return null;
 const diag=Math.hypot(w,h);
 return {mean:mean(errors),median:med(errors),p90:errors[Math.ceil(errors.length*.9)-1],max:errors[errors.length-1],normalized:mean(errors)/diag*100,
 targets:rows.map(r=>({x:r.p.x,y:r.p.y,median:med(r.predictions.map(p=>error(p,r.p,w,h))),n:r.predictions.length}))};
}

function toBoard(p,source,board){
 if(!p||![p.x,p.y,source.left,source.top,source.width,source.height,board.left,board.top,board.width,board.height].every(Number.isFinite)||source.width<=0||source.height<=0||board.width<=0||board.height<=0)return null;
 const x=(source.left+p.x*source.width-board.left)/board.width,y=(source.top+p.y*source.height-board.top)/board.height;
 return {x,y,valid:p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1&&x>=0&&x<=1&&y>=0&&y<=1};
}
function cardAt(p,rects,neutral){
 if(!p?.valid)return null;
 if(neutral&&Math.hypot((p.x-neutral.x)/neutral.rx,(p.y-neutral.y)/neutral.ry)<=1)return 'rest';
 for(const r of rects){const mx=(r.right-r.left)*.025,my=(r.bottom-r.top)*.025;
 if(p.x>=r.left+mx&&p.x<=r.right-mx&&p.y>=r.top+my&&p.y<=r.bottom-my)return r.key;}
 return null;
}
function headReference(rows){
 const f=rows.flatMap(r=>r.samples.filter(finite));
 const center=[4,5].map(i=>med(f.map(v=>v[i])));
 const tolerance=center.map((v,i)=>Math.max(.035,4*med(f.map(a=>Math.abs(a[4+i]-v)))));
 return {center,tolerance};
}
function headChanged(ref,f){return !ref||!finite(f)||ref.center.some((v,i)=>Math.abs(f[i+4]-v)>ref.tolerance[i]);}


function pack(m){
 if(m?.name==='Red RBF local')return JSON.parse(JSON.stringify(m));
 const variant=variants.find(v=>v.name===m?.name);
 if(!variant)throw Error('Modelo ocular desconocido');
 return {name:variant.name,center:[...m.center],scale:[...m.scale],wx:[...m.wx],wy:[...m.wy]};
}
function unpack(data){
 if(data?.name==='Red RBF local'){
  const arr=(a,n)=>Array.isArray(a)&&a.length===n&&a.every(Number.isFinite);
  if(!arr(data.center,4)||!arr(data.scale,4)||data.scale.some(v=>v<=0)||![.65,1.2,2].includes(data.width)||!Array.isArray(data.prototypes)||data.prototypes.length!==9||!data.prototypes.every(a=>arr(a,4))||!arr(data.wx,14)||!arr(data.wy,14))return null;
  return data;
 }
 const variant=variants.find(v=>v.name===data?.name);
 if(!variant)return null;
 const n=variant.v([0,0,0,0,0,0]).length;
 const arr=(a,l)=>Array.isArray(a)&&a.length===l&&a.every(Number.isFinite);
 if(!arr(data.center,n)||!arr(data.scale,n)||!arr(data.wx,n+1)||!arr(data.wy,n+1)||data.scale.some(x=>x<=0))return null;
 return {...data,variant};
}

const api={train,trainAdaptive,predict,error,summarize,finite,toBoard,cardAt,headReference,headChanged,pack,unpack};if(typeof module!=='undefined')module.exports=api;else root.EyeLabEngine=api;
})(globalThis);