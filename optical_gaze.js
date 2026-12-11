(function(root){
'use strict';
// Experimental optical estimator. No image data leaves this canvas or is persisted.
// This is not a pretrained MGazeNet/MobileGaze model.
const clamp=(x,a,b)=>Math.max(a,Math.min(b,x));
function centroid(gray,w,h){
 if(!gray||gray.length!==w*h||w<8||h<4)return null;
 const cells=[];
 for(let y=1;y<h-1;y++)for(let x=1;x<w-1;x++){
  const nx=(x+.5)/w,ny=(y+.5)/h;
  if(((nx-.5)/.47)**2+((ny-.5)/.43)**2>1)continue;
  cells.push({x:nx,y:ny,v:gray[y*w+x]});
 }
 const sorted=cells.map(c=>c.v).sort((a,b)=>a-b);
 const lo=sorted[Math.floor(sorted.length*.05)],hi=sorted[Math.floor(sorted.length*.70)];
 if(hi-lo<12)return null;
 let x=0,y=0,sum=0;
 for(const c of cells){const weight=clamp((hi-c.v)/(hi-lo),0,1)**3;sum+=weight;x+=c.x*weight;y+=c.y*weight;}
 if(sum<2)return null;
 return {x:x/sum,y:y/sum,contrast:hi-lo};
}
let canvas,ctx;
function readEye(video,p,a,b,upper,lower){
 const w=video.videoWidth,h=video.videoHeight;
 if(!w||!h||!p[a]||!p[b]||!p[upper]||!p[lower])return null;
 const A={x:p[a].x*w,y:p[a].y*h},B={x:p[b].x*w,y:p[b].y*h};
 const dx=B.x-A.x,dy=B.y-A.y,len=Math.hypot(dx,dy);
 if(len<22)return null;
 const ux=dx/len,uy=dy/len,vx=-uy,vy=ux;
 const aperture=Math.abs((p[lower].x-p[upper].x)*w*vx+(p[lower].y-p[upper].y)*h*vy);
 if(aperture<5||aperture/len<.10||aperture/len>.6)return null;
 const W=40,H=20,height=aperture*1.08;
 const mid={x:(A.x+B.x)/2,y:(A.y+B.y)/2};
 const origin={x:mid.x-ux*len/2-vx*height/2,y:mid.y-uy*len/2-vy*height/2};
 if(!canvas){canvas=document.createElement('canvas');canvas.width=W;canvas.height=H;ctx=canvas.getContext('2d',{willReadFrequently:true});}
 ctx.setTransform(W*ux/len,H*vx/height,W*uy/len,H*vy/height,-W*(origin.x*ux+origin.y*uy)/len,-H*(origin.x*vx+origin.y*vy)/height);
 let rgba;
 try{ctx.drawImage(video,0,0,w,h);rgba=ctx.getImageData(0,0,W,H).data;}
 finally{ctx.setTransform(1,0,0,1,0,0);ctx.clearRect(0,0,W,H);}
 const gray=new Float32Array(W*H);
 for(let i=0;i<gray.length;i++)gray[i]=.299*rgba[4*i]+.587*rgba[4*i+1]+.114*rgba[4*i+2];
 const q=centroid(gray,W,H);
 if(!q)return null;
 return {x:q.x,y:(q.y-.5)*height/len};
}
function features(video,p,f){
 if(!f||!p||p.length<478)return null;
 try{
  const a=readEye(video,p,33,133,159,145),b=readEye(video,p,362,263,386,374);
  if(!a||!b)return null;
  return [f[0]+.35*clamp(a.x-f[0],-.12,.12),f[1]+.35*clamp(a.y-f[1],-.08,.08),f[2]+.35*clamp(b.x-f[2],-.12,.12),f[3]+.35*clamp(b.y-f[3],-.08,.08),f[4],f[5]];
 }catch(e){return null;}
}
const api={centroid,features};if(typeof module!=='undefined')module.exports=api;else root.OpticalGaze=api;
})(globalThis);