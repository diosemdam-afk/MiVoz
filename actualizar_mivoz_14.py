from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]);w=root/'android/app/src/main/assets/www'
shutil.copyfile('communication_pages.js',w/'communication_pages.js')
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<script src="engine.js"></script>','<script src="communication_pages.js"></script><script src="engine.js"></script>')
rep('<section id="board"','''<nav id="communicationNav" aria-label="Categorías de comunicación"><button id="pagePrev" aria-label="Página anterior">‹</button><select id="pageSelect" aria-label="Categoría"></select><button id="pageNext" aria-label="Página siguiente">›</button><button id="quickHelp" aria-label="Pedir ayuda">🆘</button></nav><section id="board"''')
rep('<button id="closePanel">Cerrar ajustes</button>','''<button id="closePanel">Cerrar ajustes</button><label class="blinkSetting"><input type="checkbox" id="blinkPages"> Cambiar tarjetas con cierre intencional de ambos ojos (0,7–1,8 s y reapertura)</label><small>Opcional. Activar después de comprobar la capacidad de realizar el gesto, con supervisión. Requiere Eye Lab y volver a PAUSA después del cambio.</small>''')
p.write_text(s)
p=w/'app.js';s=p.read_text()
a=s.index('const sets=');b=s.index('\n',a)
s=s[:a]+"""const blinkNav=new MiVozPages.Blink();
let communicationPage=0,pageAwaitNeutral=false;
const currentPages=()=>MiVozPages.pages($('layout').value);
function updatePageNav(){
 const pages=currentPages(),select=$('pageSelect');
 if(select.options.length!==pages.length){select.replaceChildren();pages.forEach((p,i)=>{const opt=document.createElement('option');opt.value=String(i);opt.textContent=(i+1)+'/'+pages.length+' · '+p.name;select.append(opt);});}
 select.value=String(communicationPage);
}
function changePage(index,fromBlink=false){
 if(cal||EyeLab.isOpen())return;
 const pages=currentPages();
 const next=((Number(index)%pages.length)+pages.length)%pages.length;
 if(!Number.isInteger(next)||next===communicationPage)return;
 communicationPage=next;
 if(boardEye){boardStable.reset();boardHold.reset();pageAwaitNeutral=true;dwell.reset();paint(null);hideCursor();smoothed=null;}
 else if(model){invalidate('Página cambiada. Para conservar la calibración entre páginas usá Eye Lab.');}
 render();refresh();
 status(pages[next].name+(fromBlink?' · Mirá PAUSA antes de elegir.':boardEye?' · Mirá PAUSA antes de elegir.':''));
}
"""+s[b:]
rep("function list(){return sets[$('layout').value];}","function list(){const pages=currentPages();return pages[communicationPage]?.items||pages[0].items;}")
rep('function render(){board.replaceChildren();','function render(){updatePageNav();board.replaceChildren();')
rep('const voiceFiles={','const voiceFiles={...Object.fromEntries(Object.entries(MiVozPages.phrases).map(([key,phrase])=>[phrase,key])),')
rep('function invalidate(msg){','function invalidate(msg){\n blinkNav.reset();pageAwaitNeutral=false;')
rep("function refresh(){$('camera')","function refresh(){$('pagePrev').disabled=!!cal;$('pageNext').disabled=!!cal;$('pageSelect').disabled=!!cal;$('quickHelp').disabled=!!cal;$('camera')")
rep("if(EyeLab.isOpen()){EyeLab.frame(f,t);return;}\n if(boardEye){processBoardEye(f,t);return;}","""if(EyeLab.isOpen()){blinkNav.reset();EyeLab.frame(f,t);return;}
 if(boardEye){
  if($('blinkPages').checked&&armed&&panel.hidden&&!cal){
   const eyes=count===1?MiVozPages.ear(p,video.videoWidth,video.videoHeight):null;
   const gesture=blinkNav.step(eyes,t,true);
   if(gesture.fire){changePage(communicationPage+1,true);return;}
   if(gesture.block){boardHold.step(null,t,Number($('duration').value)||1500,false);boardStable.step(null,t);hideCursor();paint(null);return;}
  }else blinkNav.reset();
  processBoardEye(f,t);return;
 }
 blinkNav.reset();""")
rep(" const ms=Number($('duration').value)||1500;\n const r=boardHold.step(key,t,ms,enabled);",""" if(pageAwaitNeutral){
  if(key==='rest')pageAwaitNeutral=false;
  else{boardHold.step(null,t,Number($('duration').value)||1500,false);paint(null);status('Nueva página · mirá PAUSA para habilitar las opciones.');return;}
 }
 const ms=Number($('duration').value)||1500;
 const r=boardHold.step(key,t,ms,enabled);""")
rep("$('layout').onchange=()=>{render();","$('layout').onchange=()=>{communicationPage=0;render();")
# Adult can always request help manually, without replacing the current page or the gaze calibration.
s+="""
$('pagePrev').onclick=()=>changePage(communicationPage-1);
$('pageNext').onclick=()=>changePage(communicationPage+1);
$('pageSelect').onchange=()=>changePage(Number($('pageSelect').value));
$('quickHelp').onclick=()=>{if(cal||EyeLab.isOpen())return;armed=false;dwell.reset();if(boardHold)boardHold.reset();paint(null);refresh();last=MiVozPages.phrases.help;$('last').textContent=last;status('Táctil: Ayuda');speak(last);};
$('blinkPages').onchange=()=>{blinkNav.reset();if(boardHold)boardHold.reset();paint(null);};
"""
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
#communicationNav{display:grid;grid-template-columns:36px minmax(0,1fr) 36px 42px;gap:5px;align-items:center;flex-shrink:0;height:42px}
#communicationNav button,#communicationNav select{min-width:0;width:100%;min-height:36px;max-height:38px;padding:3px 4px;font-size:.8rem}
#communicationNav button{font-size:1.4rem}
#quickHelp{border-color:#e99580!important}
.blinkSetting{display:flex;align-items:center;gap:7px;font-size:.82rem}
.blinkSetting input{width:22px;height:22px;flex-shrink:0}
#board .tile{overflow:hidden;font-size:clamp(.9rem,4.1vw,1.55rem);overflow-wrap:anywhere;text-align:center}
#board .tile .symbol{flex-shrink:0}
""")
test=root/'tests/communication_pages.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const A=require('../android/app/src/main/assets/www/communication_pages.js');
assert.equal(A.pages(4).length,15);assert.equal(A.pages(2).length,30);
assert.deepEqual(A.pages(2)[0].items.map(i=>i[0]),['yes','no']);
assert.equal(Object.keys(A.phrases).length,60);
for(const p of A.pages(4))assert.equal(p.items.length,4);
function simulate(duration,missing=false,oneEye=false){
 const b=new A.Blink();let n=0;
 for(let t=0;t<=1000;t+=50)b.step([.28,.3],t);
 for(let t=1050;t<1050+duration;t+=50)n+=+b.step(missing&&t===1350?null:oneEye?[.05,.3]:[.05,.05],t).fire;
 for(let t=1050+duration;t<1050+duration+700;t+=50)n+=+b.step([.28,.3],t).fire;
 return n;
}
assert.equal(simulate(150),0);assert.equal(simulate(900),1);assert.equal(simulate(2300),0);
assert.equal(simulate(900,true),0);assert.equal(simulate(900,false,true),0);
assert.equal(A.ear(null,640,480),null);
console.log('OK: 60 mensajes, 15/30 páginas, parpadeo normal ignorado y cierre intencional único');
""")
print('Mi Voz 0.14: vocabulario ampliado y navegación ocular opcional')
