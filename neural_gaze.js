(function(root){
'use strict';
// MobileGaze / Gaze360 90-bin ONNX contract from upstream onnx_inference.py.
// Weights are NOT bundled. Import only a model the adult has permission to use.
const SIZE=448,N=SIZE*SIZE;
function angle(logits){
 if(!logits||logits.length!==90||!Array.from(logits).every(Number.isFinite))return null;
 const max=Math.max(...logits);let sum=0,weighted=0;
 for(let i=0;i<90;i++){const v=Math.exp(logits[i]-max);sum+=v;weighted+=i*v;}
 return (weighted/sum*4-180)*Math.PI/180;
}
function decode(out){
 const yaw=angle(out?.yaw?.data),pitch=angle(out?.pitch?.data);
 return yaw===null||pitch===null?null:{yaw,pitch};
}
let session=null,id=null,busy=false,epoch=0,canvas,ctx;
async function load(bytes){
 if(busy)throw Error('Esperá a que termine la inferencia.');
 if(!root.ort)throw Error('ONNX Runtime no disponible.');
 if(!(bytes instanceof Uint8Array)||bytes.length<1024||bytes.length>24*1024*1024)throw Error('Archivo ONNX no válido.');
 const hash=Array.from(new Uint8Array(await crypto.subtle.digest('SHA-256',bytes))).map(x=>x.toString(16).padStart(2,'0')).join('');
 root.ort.env.wasm.numThreads=1;
 root.ort.env.wasm.proxy=false;
 root.ort.env.wasm.wasmPaths=new URL('./vendor/ort/',location.href).href;
 const next=await root.ort.InferenceSession.create(bytes,{executionProviders:['wasm']});
 try{
  if(next.inputNames.length!==1||next.inputNames[0]!=='input'||next.outputNames.length!==2||!next.outputNames.includes('yaw')||!next.outputNames.includes('pitch'))throw Error('Modelo incompatible: se requiere entrada input y salidas yaw/pitch.');
  const input=new root.ort.Tensor('float32',new Float32Array(3*N),[1,3,SIZE,SIZE]);
  const out=await next.run({input});
  if(!decode(out))throw Error('Salida ONNX incompatible: se esperan 90 logits por eje.');
 }catch(e){await next.release();throw e;}
 if(session)await session.release();
 session=next;id=hash;epoch++;return id;
}
function tensor(video,p){
 const w=video.videoWidth,h=video.videoHeight;
 if(!w||!h||!p||p.length<468)return null;
 const face=p.slice(0,468).filter(q=>Number.isFinite(q.x)&&Number.isFinite(q.y));
 if(face.length!==468)return null;
 const x1=Math.min(...face.map(q=>q.x))*w,x2=Math.max(...face.map(q=>q.x))*w,y1=Math.min(...face.map(q=>q.y))*h,y2=Math.max(...face.map(q=>q.y))*h;
 const side=Math.max(x2-x1,y2-y1)*1.12;
 if(side<80||side>Math.min(w,h)*1.2)return null;
 const left=(x1+x2-side)/2,top=(y1+y2-side)/2;
 if(left<0||top<0||left+side>w||top+side>h)return null;
 if(!canvas){canvas=document.createElement('canvas');canvas.width=SIZE;canvas.height=SIZE;ctx=canvas.getContext('2d',{willReadFrequently:true});}
 let data;
 try{ctx.drawImage(video,left,top,side,side,0,0,SIZE,SIZE);data=ctx.getImageData(0,0,SIZE,SIZE).data;}
 finally{ctx.clearRect(0,0,SIZE,SIZE);}
 const arr=new Float32Array(3*N),mean=[.485,.456,.406],sd=[.229,.224,.225];
 for(let i=0;i<N;i++)for(let c=0;c<3;c++)arr[c*N+i]=(data[4*i+c]/255-mean[c])/sd[c];
 return new root.ort.Tensor('float32',arr,[1,3,SIZE,SIZE]);
}
function cancel(){epoch++;}
async function frame(video,p,f,t,done){
 if(!session||busy)return;
 if(!f||!p){cancel();done(null,t,0);return;}
 const generation=epoch;
 busy=true;
 const start=performance.now();let q=null;
 try{
  const input=tensor(video,p);
  if(input)q=decode(await session.run({input}));
 }catch(e){q=null;}
 finally{busy=false;}
 if(generation!==epoch)return;
 const ms=performance.now()-start;
 done(q&&ms<500?[q.yaw,q.pitch,q.yaw,q.pitch,f[4],f[5]]:null,t,ms);
}
const api={angle,decode,load,frame,cancel,ready:()=>!!session,id:()=>id,busy:()=>busy};
if(typeof module!=='undefined')module.exports=api;else root.NeuralGaze=api;
})(globalThis);