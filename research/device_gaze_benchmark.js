(function(root){
'use strict';
const finite=p=>p&&Number.isFinite(p.x)&&Number.isFinite(p.y)&&p.x>=0&&p.x<=1&&p.y>=0&&p.y<=1;
const modes=['mirada','tacto','mouse'];
const round=v=>Number.isFinite(v)?Math.round(v*10)/10:null;
const pct=(xs,q)=>xs.length?[...xs].sort((a,b)=>a-b)[Math.ceil(xs.length*q)-1]:null;
const rms=xs=>xs.length?Math.sqrt(xs.reduce((a,v)=>a+v*v,0)/xs.length):null;
const mean=ps=>({x:ps.reduce((a,p)=>a+p.x,0)/ps.length,y:ps.reduce((a,p)=>a+p.y,0)/ps.length});
function makeTargets(seed){
 let z=seed>>>0,p=null;
 const random=()=>((z=(Math.imul(1664525,z)+1013904223)>>>0)/2**32);
 return Array.from({length:8},(_,i)=>{
  let next;do{next={x:.20+random()*.60,y:.20+random()*.60};}
  while(p&&Math.hypot(next.x-p.x,next.y-p.y)<.23);
  p=next;return {...next,kind:i<6?'fixed':'moving'};
 });
}
class Session{
 constructor({mode,w,h,seed,dwell,Cursor,Dwell,t}){
  if(!modes.includes(mode)||![w,h,seed,t].every(Number.isFinite)||w<110||h<110)throw Error('Área insuficiente.');
  this.mode=mode;this.w=w;this.h=h;this.seed=seed>>>0;this.radius=Math.min(28,w*.115,h*.115);
  this.dwellMs=mode==='mirada'?dwell:null;this.hold=new Dwell();this.cursor=Cursor;
  this.targets=makeTargets(seed);this.index=0;this.begin=t;this.reports=[];
  this.resetTrial();
 }
 resetTrial(){
  this.trial={entry:null,selected:null,wrong:0,repeat:0,n:0,missing:0,unreliable:0,scoredFrames:0,rawErr:[],shownErr:[],pairedRaw:[],pairedShown:[],pos:[],presentMs:0,lossMs:0,last:null,lastValid:false};this.hold.reset();
 }
 target(t){
  const p=this.targets[this.index];if(!p)return null;
  if(p.kind==='fixed')return p;
  const a=t-this.begin;
  return {...p,x:p.x+.10*Math.sin(a/550),y:p.y+.085*Math.sin(a/660)};
 }
 distance(a,b){return Math.hypot((a.x-b.x)*this.w,(a.y-b.y)*this.h);}
 progress(t){
  if(!this.target(t))return false;
  if(t-this.begin<(this.targets[this.index].kind==='fixed'?3850:3350))return false;
  const {rawErr,shownErr,pairedRaw,pairedShown,pos,last,lastValid,...r}=this.trial;
  if(this.mode==='mirada'){
   const tail=last===null?t-this.begin:t-last;
   r.presentMs+=tail;
   r.lossMs+=lastValid?Math.max(0,tail-250):tail;
  }
  const early=pos.filter(p=>p.age<2450),late=pos.filter(p=>p.age>=3050);
  const center=pos.length?mean(pos):null;
  this.reports.push({...r,rawErr,shownErr,pairedRaw,pairedShown,jitter:center?pos.map(p=>this.distance(p,center)):[],drift:early.length&&late.length?this.distance(mean(early),mean(late)):null,
   kind:this.targets[this.index].kind});
  this.index++;this.begin=t;this.resetTrial();return true;
 }
 observe(raw,t,tapped=false){
  const goal=this.target(t);if(!goal||t<this.begin||!Number.isFinite(t))return null;
  const r=this.trial,age=t-this.begin,isGaze=this.mode==='mirada';
  if(r.last!==null&&t<r.last)return null;
  if(!finite(raw))raw=null;
  const result=isGaze?this.cursor.step(raw,t):{point:raw,show:!!raw,reliable:!!raw,ready:!!raw};
  const shown=result.show&&finite(result.point)?result.point:null;
  r.n++;if(!raw)r.missing++;if(!result.reliable)r.unreliable++;
  if(r.last!==null){
   const dt=t-r.last;r.presentMs+=dt;
   r.lossMs+=r.lastValid?Math.max(0,dt-250):dt;
  }
  else if(isGaze){r.presentMs+=t-this.begin;r.lossMs+=Math.max(0,t-this.begin-250);}
  r.last=t;r.lastValid=!!raw;
  const rawError=raw?this.distance(raw,goal):Infinity,filteredError=shown?this.distance(shown,goal):Infinity;
  if(goal.kind==='moving'||age>=1800){
   r.scoredFrames++;
   if(raw)r.rawErr.push(rawError);
   if(shown&&result.reliable){
    r.shownErr.push(filteredError);
    if(raw){r.pairedRaw.push(rawError);r.pairedShown.push(filteredError);}
   }
   if(goal.kind==='fixed'&&shown&&result.reliable&&isGaze)r.pos.push({...shown,age});
  }
  if(goal.kind==='fixed'){
   const inside=filteredError<=this.radius,rawInside=rawError<=this.radius;
   if(inside&&result.reliable&&r.entry===null)r.entry=age;
   // Simulated neighboring zones: phase stays silent, and uses the same guarded
   // Dwell class as the board. These are not actual board message events.
   const cell=p=>Math.floor(4*p.x)+':'+Math.floor(4*p.y);
   let fire=null;
   if(isGaze){
    const key=!result.ready||!result.reliable||!raw||!shown?null:inside&&rawInside?'target':
     !inside&&!rawInside&&filteredError>this.radius*1.4&&rawError>this.radius*1.4&&cell(raw)===cell(shown)?'wrong-'+cell(raw):null;
    fire=this.hold.step(key,t,this.dwellMs).fire;
   }else if(tapped)fire=inside?'target':'wrong';
   if(fire==='target'){if(r.selected===null)r.selected=age;else r.repeat++;}
   else if(fire)r.wrong++;
  }
  return shown;
 }
 report(){
  const rows=this.reports;
  const out={mode:this.mode,seed:this.seed,fieldCssPx:[round(this.w),round(this.h)],targetRadiusCssPx:round(this.radius),dwellMs:this.dwellMs,physicalMm:null};
  const sum=(rr,k)=>rr.reduce((a,x)=>a+x[k],0);
  for(const kind of ['fixed','moving']){
   const rr=rows.filter(x=>x.kind===kind),raw=rr.flatMap(x=>x.rawErr),shown=rr.flatMap(x=>x.shownErr);
   const n=sum(rr,'n'),timed=sum(rr,'presentMs');
   const pairedRaw=rr.flatMap(x=>x.pairedRaw),pairedShown=rr.flatMap(x=>x.pairedShown),scored=sum(rr,'scoredFrames');
   const times=key=>rr.map(x=>x[key]).filter(x=>x!==null);
   out[kind]={trials:rr.length,rawP50CssPx:round(pct(raw,.5)),rawP90CssPx:round(pct(raw,.9)),shownP50CssPx:round(pct(shown,.5)),shownP90CssPx:round(pct(shown,.9)),
    scoredFrames:scored,rawScoredFrames:raw.length,pairedScoredFrames:pairedRaw.length,
    pairedCoveragePct:scored?round(100*pairedRaw.length/scored):null,
    pairedCoverageOfRawPct:raw.length?round(100*pairedRaw.length/raw.length):null,
    rawPairedP90CssPx:round(pct(pairedRaw,.9)),shownPairedP90CssPx:round(pct(pairedShown,.9)),
    fixRmsCssPx:round(rms(rr.flatMap(x=>x.jitter))),driftP50CssPx:round(pct(times('drift'),.5)),samples:n,
    inputLossPct:this.mode==='mirada'&&n?round(100*sum(rr,'missing')/n):null,gapOrInputLossPct:this.mode==='mirada'&&timed?round(100*sum(rr,'lossMs')/timed):null,
    unreliablePct:this.mode==='mirada'&&n?round(100*sum(rr,'unreliable')/n):null,
    hits:kind==='fixed'?times('selected').length:null,entered:kind==='fixed'?times('entry').length:null,entryP50Ms:round(pct(times('entry'),.5)),entryP90Ms:round(pct(times('entry'),.9)),
    activationP50Ms:round(pct(times('selected'),.5)),activationP90Ms:round(pct(times('selected'),.9)),wrongActivations:kind==='fixed'?sum(rr,'wrong'):null,
    extraActivations:kind==='fixed'?sum(rr,'repeat'):null};
  }
  return out;
 }
}
function mount(field,hooks){
 const el=(tag,txt)=>{const e=document.createElement(tag);if(txt)e.textContent=txt;return e;};
 const button=t=>{const e=el('button',t);e.type='button';return e;};
 const panel=el('div');panel.id='gazeBenchPanel';panel.hidden=true;
 const open=button('Medir cursor');open.disabled=true;
 const toggle=button('Cerrar prueba'),exit=button('Salir'),reset=button('Nuevos objetivos'),start=button('Iniciar'),copy=button('Ver métricas JSON');
 const mode=el('select');mode.setAttribute('aria-label','Tipo de control');
 for(const [key,name] of [['mirada','Mirada'],['tacto','Táctil'],['mouse','Mouse']]){
  const o=el('option',name);o.value=key;mode.append(o);
 }
 const status=el('div','Prueba voluntaria para adultos. Sin voz, grabación ni envío.');
 status.setAttribute('role','status');
 const controls=el('div');controls.className='gazeBenchControls';controls.append(mode,start,reset,toggle);
 const output=el('textarea');output.setAttribute('aria-label','Métricas anónimas para copiar');output.readOnly=true;output.hidden=true;
 copy.hidden=true;panel.append(controls,status,copy,output);
 const overlay=el('div');overlay.className='gazeBenchField';overlay.hidden=true;
 const target=el('i'),cursor=el('b'),hint=el('span');hint.className='gazeBenchHint';target.hidden=cursor.hidden=true;exit.className='gazeBenchExit';overlay.append(target,cursor,hint,exit);
 field.append(overlay,panel);document.getElementById('eyeLabValidate').after(open);
 let session=null,active=false,raf=null,seed=0,paired={},lastCfg=null,lastShown=null,geometry=null,touchId=null;
 const random=()=>root.crypto?.getRandomValues?root.crypto.getRandomValues(new Uint32Array(1))[0]:Math.floor(Math.random()*2**32);
 const place=(e,p)=>{e.hidden=!p;if(p){e.style.left=(p.x*100)+'%';e.style.top=(p.y*100)+'%';}};
 function cancel(message){
  if(raf!==null)cancelAnimationFrame(raf);
  raf=null;session=null;lastShown=null;touchId=null;overlay.hidden=true;target.hidden=cursor.hidden=true;start.disabled=false;mode.disabled=false;
  if(message)status.textContent=message;
  panel.hidden=!active;
 }
 function finish(){
  const r=session.report();r.profile=r.mode==='mirada'?lastCfg.profile:null;paired[r.mode]=r;copy.hidden=false;
  cancel('Prueba terminada: '+r.fixed.hits+'/'+r.fixed.trials+' aciertos. Podés repetir con otro control usando los mismos objetivos.');
 }
 function close(){
  const wasActive=active;active=false;cancel();panel.hidden=true;output.hidden=true;if(wasActive)hooks.resume?.();
 }
 function tick(t){
  if(!session)return;
  const b=field.getBoundingClientRect();
  if(document.hidden||Math.max(Math.abs(b.width-geometry.w),Math.abs(b.height-geometry.h),Math.abs(b.left-geometry.left),Math.abs(b.top-geometry.top))>3){
   cancel('Cambió el área de prueba. Iniciá de nuevo.');return;
  }
  if(session.progress(t)){lastShown=null;place(cursor,null);}
  const p=session.target(t);
  if(!p){finish();return;}
  place(target,p);target.className=p.kind;
  if(lastShown&&t-lastShown.t>500){lastShown=null;place(cursor,null);}
  const prompt=p.kind==='moving'?
    session.mode==='tacto'?'Apoyá el dedo y arrastralo siguiendo el punto.':
    session.mode==='mouse'?'Seguí el punto sin hacer clic.':'Seguí el punto con la mirada.':
    session.mode==='mirada'?'Mirá el punto.':session.mode==='tacto'?'Tocá el punto.':'Hacé clic en el punto.';
  const label=(session.index+1)+'/8 · '+prompt;
  if(hint.textContent!==label)hint.textContent=label;
  raf=requestAnimationFrame(tick);
 }
 open.onclick=()=>{
  if(active||!hooks.allowed())return;
  if(!seed)seed=random()||1;
  active=true;panel.hidden=false;hooks.pause?.();
  
 };
 toggle.onclick=close;
 exit.onclick=()=>cancel('Prueba detenida. No se guardó la sesión incompleta.');
 exit.addEventListener('pointerdown',e=>e.stopPropagation());
 reset.onclick=()=>{
  cancel('Objetivos nuevos. Usá esta misma serie con cada tipo de control.');
  seed=random()||1;paired={};copy.hidden=true;output.hidden=true;
 };
 start.onclick=()=>{
  if(!active||!hooks.allowed())return;
  const b=field.getBoundingClientRect();geometry={w:b.width,h:b.height,left:b.left,top:b.top};
  lastCfg=hooks.config();
  if(Object.values(paired).some(r=>Math.abs(r.fieldCssPx[0]-b.width)>3||Math.abs(r.fieldCssPx[1]-b.height)>3)){
   status.textContent='El área cambió. Volvé al tamaño anterior o elegí Nuevos objetivos.';return;
  }
  try{
   session=new Session({mode:mode.value,w:b.width,h:b.height,seed,dwell:lastCfg.dwell,Cursor:new root.GazeStability.Cursor(lastCfg.profile),Dwell:root.GazeStability.Dwell,t:performance.now()});
  }catch(e){status.textContent=e.message;return;}
  target.style.width=target.style.height=(session.radius*2)+'px';panel.hidden=true;overlay.hidden=false;
  start.disabled=mode.disabled=true;output.hidden=true;raf=requestAnimationFrame(tick);
 };
 copy.onclick=()=>{
  output.value=JSON.stringify({schema:2,source:'real-device',reports:Object.values(paired)},null,2);
  output.hidden=false;output.focus();output.select();
 };
 const pointer=(e,press)=>{
  if(!session||session.mode==='mirada'||(session.mode==='tacto'?e.pointerType!=='touch':e.pointerType!=='mouse')||e.isPrimary===false)return;
  if(e.target===exit)return;
  if(press&&e.button!==0)return;
  if(session.mode==='tacto'){
   if(press){
    if(touchId!==null&&touchId!==e.pointerId)return;
    touchId=e.pointerId;e.preventDefault();overlay.setPointerCapture?.(e.pointerId);
   }else if(touchId===null||touchId!==e.pointerId)return;
  }else if(press)e.preventDefault();
  const b=overlay.getBoundingClientRect();
  const t=performance.now(),p={x:(e.clientX-b.left)/b.width,y:(e.clientY-b.top)/b.height};
  place(cursor,session.observe(p,t,press));
 };
 overlay.addEventListener('pointerdown',e=>pointer(e,true));overlay.addEventListener('pointermove',e=>pointer(e,false));
 for(const evt of ['pointerup','pointercancel','pointerleave','lostpointercapture'])overlay.addEventListener(evt,e=>{
  if(session?.mode==='tacto'&&touchId!==null&&e.pointerId===touchId){
   touchId=null;place(cursor,null);
  }else if(session?.mode==='mouse'&&evt==='pointerleave')place(cursor,null);
 });
 document.addEventListener('visibilitychange',()=>{if(document.hidden&&session)cancel('Prueba pausada. Iniciá de nuevo cuando estés listo.');});
 return {
  setEnabled:on=>{open.disabled=!on;},
  active:()=>active,close,
  frame(raw,t){if(session?.mode!=='mirada')return;const p=session.observe(raw,t);if(p)lastShown={t};else lastShown=null;place(cursor,p);}
 };
}
const api={makeTargets,Session,mount};
if(typeof module!=='undefined')module.exports=api;else root.GazeDeviceBenchmark=api;
})(globalThis);
