'use strict';
// Issue #1: deterministic benchmark and numeric replay. Node.js >= 18.
function benchmark(E,G,P,args) {
  const W=400,H=800,dt=1000/30, dwell=1500;
  const mean=a=>a.length?a.reduce((s,x)=>s+x,0)/a.length:null;
  const q=(a,p)=>a.length?[...a].sort((x,y)=>x-y)[Math.max(0,Math.ceil(a.length*p)-1)]:null;
  const round=x=>x===null?null:Math.round(x*1000)/1000;
  const err=(p,t,w,h)=>Math.hypot((p.x-t.x)*w,(p.y-t.y)*h);
  const pt=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y);
  const inside=p=>pt(p)&&p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1;
  function rng(seed){let s=seed>>>0;return ()=>{s=(Math.imul(1664525,s)+1013904223)>>>0;return s/4294967296;};}
  function metrics(trials,w,h) {
    if(!trials.length||!(w>0&&h>0))throw Error('Invalid geometry or empty trials');
    const errors=[],tracking=[],rms=[],drift=[],acquisition=[],selection=[];
    let totalMs=0,lostMs=0,unreadyMs=0,falseFire=0,correct=0,requested=0,restMs=0,restFalse=0,acquired=0,fixations=0;
    for(const tr of trials){
      if(!['fixation','tracking','selection','rest'].includes(tr.kind)||!tr.frames?.length)throw Error('Invalid trial');
      const f=tr.frames;
      if(f.some((s,i)=>!Number.isFinite(s.t)||s.t<0||(i&&s.t<=f[i-1].t)||typeof s.valid!=='boolean'||s.valid&&s.point!=null&&!pt(s.point)))throw Error('Invalid frame');
      const start=tr.start_ms??f[0].t,end=tr.end_ms??(f.at(-1).t+dt);
      if(!(start<=f[0].t&&end>f.at(-1).t))throw Error('Invalid trial time bounds');
      let first=null,hitStart=null,hitAt=null,prev=null;
      const settled=[];
      totalMs+=end-start; if(tr.kind==='rest')restMs+=end-start;
      lostMs+=f[0].t-start;
      for(let i=0;i<f.length;i++){
        const s=f[i],duration=(f[i+1]?.t??end)-s.t;
        const covered=Math.min(duration,100);
        lostMs+=duration-covered+(s.valid?0:covered);
        unreadyMs+=s.valid&&s.ready===false?covered:0;
        const usable=s.valid&&pt(s.point)&&pt(s.target);
        if(tr.kind==='tracking'&&usable)tracking.push(err(s.point,s.target,w,h));
        if(tr.kind==='fixation'){
          if(usable&&s.t-start>=1800){errors.push(err(s.point,s.target,w,h));settled.push(s);}
          if(usable&&err(s.point,s.target,w,h)<=.035*Math.hypot(w,h)&&(prev===null||s.t-prev<=100)){
            if(hitStart===null)hitStart=s.t;
            if(hitAt===null&&s.t-hitStart>=200)hitAt=hitStart-start;
          }else hitStart=null;
        }
        if(s.fire!==null&&s.fire!==undefined){
          if(tr.kind==='selection'&&s.fire===tr.expected&&first===null&&tr.expected!=null){first=s.t-start;}
          else{falseFire++;if(tr.kind==='rest')restFalse++;}
        }
        prev=s.t;
      }
      if(tr.kind==='fixation'){
        fixations++;if(hitAt!==null){acquired++;acquisition.push(hitAt);}
        if(settled.length>=4){
          const c=a=>({x:mean(a.map(s=>s.point.x)),y:mean(a.map(s=>s.point.y))});
          const center=c(settled);rms.push(Math.sqrt(mean(settled.map(s=>err(s.point,center,w,h)**2))));
          const n=Math.floor(settled.length/2);drift.push(err(c(settled.slice(0,n)),c(settled.slice(n)),w,h));
        }
      }
      if(tr.kind==='selection'){
        if(tr.expected==null)throw Error('Missing expected selection');
        requested++;if(first!==null){correct++;selection.push(first);}
      }
    }
    return Object.fromEntries(Object.entries({median_css_px:q(errors,.5),p90_css_px:q(errors,.9),p90_diagonal_pct:errors.length?100*q(errors,.9)/Math.hypot(w,h):null,fixation_rms_css_px:mean(rms),drift_css_px:mean(drift),tracking_p90_css_px:q(tracking,.9),acquisition_p90_ms:q(acquisition,.9),acquired,fixations,selection_median_ms:q(selection,.5),selection_p90_ms:q(selection,.9),correct,requested,hit_pct:requested?100*correct/requested:null,false_activations:falseFire,rest_false_activations:restFalse,rest_false_per_min:restMs?restFalse*60000/restMs:null,loss_pct:100*lostMs/totalMs,valid_but_unready_pct:100*unreadyMs/totalMs,valid_error_samples:errors.length}).map(([k,v])=>[k,round(v)]));
  }
  function simulate(seed) {
    const r=rng(seed),noise=a=>(r()+r()+r()+r()-2)*a;
    const features=(p,shift=0)=>[.30+.22*p.x+noise(.006)+shift,.34+.16*p.y+noise(.006),.33+.21*p.x+noise(.006)+shift,.36+.15*p.y+noise(.006),.5,.5];
    const calibration=[.15,.5,.85].flatMap(y=>[.15,.5,.85].map(x=>({p:{x,y},samples:Array.from({length:24},()=>features({x,y}))})));
    const model=E.train(calibration,W,H).model;
    const model2=E.trainAdaptive(calibration,W,H).model;
    const targets=Array.from({length:24},()=>({x:.12+.76*r(),y:.12+.76*r()}));
    const cards=[{x:.25,y:.25},{x:.75,y:.25},{x:.25,y:.75},{x:.75,y:.75}];
    const scripts=[];
    function trial(kind,target,n,expected=null){
      const frames=[];
      for(let i=0;i<n;i++){
        const t=i*dt;
        const p=typeof target==='function'?target(i/n):target;
        const loss=i%113>=108,spike=i%79===40,shift=i/n*.008;
        const f=loss?null:features(p,shift);
        if(spike&&f){f[0]+=.18;f[2]+=.18;}
        frames.push({t,target:p,f});
      }
      scripts.push({kind,expected,frames});
    }
    for(const p of targets)trial('fixation',p,120);
    trial('tracking',u=>({x:.5+.30*Math.sin(u*4*Math.PI),y:.5+.25*Math.cos(u*4*Math.PI)}),300);
    for(let j=0;j<24;j++){const k=j%4;trial('rest',{x:.5,y:.5},36);trial('selection',cards[k],180,String(k+1));}
    trial('rest',{x:.5,y:.5},1800);
    const results={};
    function run(name,m,profile){
      const c=profile?new G.Cursor(profile):null,d=new G.Dwell();let offset=0;
      const trials=scripts.map(tr=>{
        const frames=tr.frames.map(s=>{
          const p=s.f?E.predict(m,s.f):null,t=s.t+offset;
          const v=c?c.step(inside(p)?p:null,t):{point:p,reliable:inside(p),ready:inside(p)};
          const key=v.reliable&&v.ready?cards.findIndex(z=>Math.abs(z.x-v.point.x)<.17&&Math.abs(z.y-v.point.y)<.17):-1;
          const fire=d.step(key>=0?String(key+1):v.reliable&&v.ready?'rest':null,t,dwell,true).fire;
          return {t:s.t,target:s.target,point:v.point,valid:!!v.reliable,ready:!!v.ready,fire};
        });
        offset+=tr.frames.length*dt;
        return {...tr,frames};
      });
      results[name]=metrics(trials,W,H);
    }
    run('raw_linear',model,null);
    for(const profile of Object.keys(G.profiles))run('linear_'+profile,model,profile);
    run('adaptive_comfort',model2,'comfort');
    const photoSample=(slot,ambiguous=false)=>({f:[.3+slot*.075,.35,.33+slot*.075,.35,.5,.5],image:Array.from({length:576},(_,i)=>Math.max(0,Math.min(255,Math.round(30+slot*47+noise(9)+(i%11)*2+(ambiguous?15:0)))))});
    const photo=P.fit(Array.from({length:5},(_,slot)=>({slot,samples:Array.from({length:18},()=>photoSample(slot))})));
    const hold=new P.Hold();let offset=0;
    const photoTrials=scripts.filter(tr=>tr.kind==='selection'||tr.kind==='rest').map(tr=>{
      const frames=tr.frames.map((s,i)=>{
        const slot=tr.kind==='rest'?0:Number(tr.expected);
        const pred=P.predict(photo,i%113>=108?null:photoSample(slot));
        const fire=hold.step(pred,s.t+offset,true).fire;
        return {t:s.t,target:s.target,point:null,valid:pred!==null,ready:pred!==null,fire:fire===null?null:String(fire)};
      });offset+=tr.frames.length*dt;return {...tr,frames};
    });
    results.photo_direct=metrics(photoTrials,W,H);
    return {schema:1,source:'synthetic_not_camera',seed,geometry:{width_css:W,height_css:H},dwell_ms:dwell,results};
  }
  if(args[0]==='--self-test'){
    const f=(t,x,valid=true,fire=null)=>({t,target:{x:.5,y:.5},point:{x,y:.5},valid,fire});
    const m=metrics([{kind:'fixation',start_ms:0,end_ms:2400,frames:Array.from({length:24},(_,i)=>f(i*100,.6))},{kind:'selection',expected:'A',start_ms:0,end_ms:300,frames:[f(0,.5),f(100,.5,true,'A'),f(200,.5,true,'A')]},{kind:'rest',start_ms:0,end_ms:200,frames:[f(0,.5,false),f(100,.5,true,'B')]}],100,100);
    if(m.p90_css_px!==10||m.fixation_rms_css_px!==0||m.correct!==1||m.false_activations!==2||m.rest_false_activations!==1||m.loss_pct<=0)throw Error('Metric self-test failed: '+JSON.stringify(m));
    const a=simulate(1729),b=simulate(1729);
    if(JSON.stringify(a)!==JSON.stringify(b)||!a.results.photo_direct.requested||!a.results.linear_comfort.valid_error_samples)throw Error('Simulation failed');
    return {self_test:'PASS',report:a};
  }
  if(args[0]==='--replay'){
    const d=args[1];
    if(!d||!['camera','mouse','touch'].includes(d.source)||!d.geometry||!Array.isArray(d.trials)||!d.version||!d.session)throw Error('Replay requires source, version, anonymous session, geometry, trials');
    const w=d.geometry.width_css,h=d.geometry.height_css;
    const m=metrics(d.trials,w,h);
    if(d.geometry.width_mm>0&&d.geometry.height_mm>0){
      const mm=metrics(d.trials,d.geometry.width_mm,d.geometry.height_mm);
      for(const [k,v] of Object.entries(mm))if(k.endsWith('_css_px'))m[k.replace('_css_px','_mm')]=v;
    }
    return {schema:1,source:d.source,version:d.version,session:d.session,geometry:d.geometry,results:m};
  }
  const seed=args[0]==='--seed'?Number(args[1]):1729;
  if(!Number.isInteger(seed))throw Error('Invalid seed');
  return simulate(seed);
}
const fs=require('node:fs');
const args=process.argv.slice(2);
if(args[0]==='--replay')args[1]=JSON.parse(fs.readFileSync(args[1],'utf8'));
console.log(JSON.stringify(benchmark(require('../eye_lab_engine.js'),require('../gaze_stability.js'),require('../photo_gaze.js'),args),null,2));
