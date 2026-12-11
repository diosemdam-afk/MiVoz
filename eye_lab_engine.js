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

function predictLinear(m,f){
 if(!m||!finite(f))return null;
 const z=[1,...m.variant.v(f).map((v,i)=>(v-m.center[i])/m.scale[i])];
 const dot=w=>w.reduce((s,v,i)=>s+v*z[i],0);
 return {x:dot(m.wx),y:dot(m.wy)};
}
// Invert a piecewise bilinear residual in continuous display coordinates (not snap-to-grid).
const meshBound=.42, deltaMax=.08;
const norm=(p,q)=>Math.hypot(p.x-q.x,p.y-q.y);
function meshGain(xs,ys,nodes){
 let dx=0,dy=0,max=0;
 for(let i=0;i<9;i++){
  const x=i%3,y=i/3|0,p=nodes[i];
  if(x<2)dx=Math.max(dx,norm(p,nodes[i+1])/(xs[x+1]-xs[x]));
  if(y<2)dy=Math.max(dy,norm(p,nodes[i+3])/(ys[y+1]-ys[y]));
  max=Math.max(max,Math.hypot(p.x,p.y));
 }
 return Math.min(1,meshBound/Math.hypot(dx,dy),deltaMax/max);
}
function meshOK(m){
 const axis=a=>Array.isArray(a)&&a.length===3&&a.every((v,i)=>Number.isFinite(v)&&v>=0&&v<=1&&(!i||v-a[i-1]>=.15));
 return !!m&&axis(m.xs)&&axis(m.ys)&&Array.isArray(m.nodes)&&m.nodes.length===9&&
 m.nodes.every(p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y))&&meshGain(m.xs,m.ys,m.nodes)>=.999999&&
 Number.isFinite(m.noise)&&m.noise>=.0015&&m.noise<=.011;
}
function trainMesh(m,rows){
 const xs=[...new Set(rows.map(r=>r.p.x))].sort((a,b)=>a-b);
 const ys=[...new Set(rows.map(r=>r.p.y))].sort((a,b)=>a-b);
 if(xs.length!==3||ys.length!==3||xs[1]-xs[0]<.15||xs[2]-xs[1]<.15||ys[1]-ys[0]<.15||ys[2]-ys[1]<.15)return null;
 const nodes=[],noise=[];
 for(const y of ys)for(const x of xs){
  const row=rows.filter(r=>r.p.x===x&&r.p.y===y);
  if(row.length!==1)return null;
  const samples=row[0].samples.filter(finite).map(f=>predictLinear(m,f));
  const p={x:med(samples.map(v=>v.x)),y:med(samples.map(v=>v.y))};
  const residual={x:x-p.x,y:y-p.y};
  if(!Number.isFinite(residual.x)||!Number.isFinite(residual.y)||Math.hypot(residual.x,residual.y)>.20)return null;
  nodes.push(residual);
  noise.push(...samples.map(v=>norm(v,p)));
 }
 noise.sort((a,b)=>a-b);
 const gain=meshGain(xs,ys,nodes);
 const out={xs,ys,nodes:nodes.map(p=>({x:p.x*gain,y:p.y*gain})),noise:Math.max(.0015,Math.min(.011,noise[Math.ceil(noise.length*.75)-1]))};
 return meshOK(out)?out:null;
}
function predict(m,f){
 const raw=predictLinear(m,f),mesh=m?.mesh;
 if(!raw||!mesh)return raw;
 const {xs,ys,nodes}=mesh;
 const axis=(q,a)=>{const j=q<a[1]?0:1;return [j,Math.max(0,Math.min(1,(q-a[j])/(a[j+1]-a[j])))];};
 let p=raw;
 for(let k=0;k<8;k++){
  const [x,u]=axis(p.x,xs),[y,v]=axis(p.y,ys),i=y*3+x;
  const interp=h=>(1-v)*((1-u)*nodes[i][h]+u*nodes[i+1][h])+v*((1-u)*nodes[i+3][h]+u*nodes[i+4][h]);
  const next={x:raw.x+interp('x'),y:raw.y+interp('y')};
  if(norm(p,next)<.00002)return next;
  p=next;
 }
 return p;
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
 const best=candidates[0];
 const mesh=trainMesh(best.model,rows);
 if(mesh)best.model.mesh=mesh;
 return best;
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
 const variant=variants.find(v=>v.name===m?.name);
 if(!variant)throw Error('Modelo ocular desconocido');
 return {name:variant.name,center:[...m.center],scale:[...m.scale],wx:[...m.wx],wy:[...m.wy],...(meshOK(m.mesh)?{mesh:m.mesh}:{})};
}
function unpack(data){
 const variant=variants.find(v=>v.name===data?.name);
 if(!variant)return null;
 const n=variant.v([0,0,0,0,0,0]).length;
 const arr=(a,l)=>Array.isArray(a)&&a.length===l&&a.every(Number.isFinite);
 if(!arr(data.center,n)||!arr(data.scale,n)||!arr(data.wx,n+1)||!arr(data.wy,n+1)||data.scale.some(x=>x<=0))return null;
 const {mesh,...base}=data;
 return {...base,variant,...(meshOK(mesh)?{mesh}:{})};
}

const api={train,predict,predictLinear,error,summarize,finite,toBoard,cardAt,headReference,headChanged,pack,unpack};if(typeof module!=='undefined')module.exports=api;else root.EyeLabEngine=api;
})(globalThis);