from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]); w=root/'android/app/src/main/assets/www'
shutil.copyfile('gaze_assist.js',w/'gaze_assist.js')
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<script src="conversation_mode.js"></script>','<script src="conversation_mode.js"></script><script src="gaze_assist.js"></script>')
rep('<div id="conversationQuestion" aria-live="polite">','''<div id="assistStrip" hidden><canvas id="assistEyes" width="192" height="60" aria-label="Vista espejo de ambos ojos"></canvas><div class="assistReadout"><div id="assistSignal" data-tone="none">Sin cámara</div><div id="assistPercent">Fijación —</div><div class="assistTrack"><div id="assistProgress"></div></div></div></div><div id="conversationQuestion" aria-live="polite">''')
rep('<button id="closePanel">Cerrar ajustes</button>','''<button id="closePanel">Cerrar ajustes</button><label for="gazeAssistMode">Asistencia visual de mirada</label><select id="gazeAssistMode"><option value="off">Desactivada · tarjetas normales</option><option value="mini">Vista en vivo de los ojos</option><option value="background">Ojos en vivo detrás de tarjetas</option></select><small>Opcional. La imagen se refleja como un espejo; las marcas muestran los iris detectados. No cambia la selección ni la calibración. Para entrenar sin voz ocular, mantené Mirada en pausa. No se graban ni envían imágenes.</small>''')
p.write_text(s)
p=w/'app.js';s=p.read_text()
rep('board.append(rest);}', 'board.append(rest);GazeAssist.mount(board);}')
rep('function paint(key,progress=0){','function paint(key,progress=0,reliable=true){GazeAssist.selection(key,progress,reliable);')
rep(' paint(r.key,r.progress);',' paint(r.key,r.progress,enabled&&signal&&result.ready&&!r.paused);')
rep('function stop(){','function stop(){GazeAssist.clear();')
rep('function showPanel(open){','function showPanel(open){if(open)GazeAssist.clear("Asistencia en pausa");')
rep('function loop(t){\n if(!running)return;','function loop(t){\n if(!running)return;\n GazeAssist.tick(t);')
rep('  if(f)lastGood=t;\n  process(f,t,p,count);','''  if(f)lastGood=t;
  GazeAssist.frame(video,p,t,{
   running,visible:panel.hidden&&!EyeLab.isOpen()&&!boardTraining&&!cal&&!conversation?.list(),
   valid:!!f,calibrated:!!model,headChanged:!!(boardEye&&f&&EyeLabEngine.headChanged(boardEye.headRef,f)),
   armed:armed&&boardEye?.engine!=='neural'
  });
  process(f,t,p,count);''')
rep("const active=!!conversation?.list();","const active=!!conversation?.list();\n $('conversationBar').classList.toggle('conversation-active',active);\n if(active)GazeAssist.clear('Conversación');")
s+="""
try{const saved=localStorage.getItem('mivoz.gaze-assist');if(['mini','background'].includes(saved))$('gazeAssistMode').value=saved;}catch(e){}
GazeAssist.configure($('gazeAssistMode').value);
$('gazeAssistMode').onchange=()=>{
 GazeAssist.configure($('gazeAssistMode').value);
 try{localStorage.setItem('mivoz.gaze-assist',$('gazeAssistMode').value);}catch(e){}
};
"""
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
#assistStrip{flex:1;min-width:0;height:36px;display:flex;align-items:center;gap:5px;overflow:hidden}
#assistStrip[hidden],#conversationBar.conversation-active #assistStrip{display:none!important}
body[data-gaze-assist=mini] #conversationBar:not(.conversation-active) #conversationQuestion,body[data-gaze-assist=background] #conversationBar:not(.conversation-active) #conversationQuestion{display:none}
#assistEyes{width:clamp(65px,32vw,150px);height:36px;object-fit:contain;background:#101e2d;border:1px solid #58788d;border-radius:5px;flex-shrink:0}
.assistReadout{min-width:0;flex:1;display:flex;flex-direction:column;gap:1px;line-height:1.05;font-size:.63rem;color:#e8f7f5}
#assistSignal{max-height:20px;overflow:hidden}
#assistSignal[data-tone=ok]{color:#84edc1}
#assistSignal[data-tone=warn]{color:#ffce85}
#assistSignal[data-tone=none]{color:#a9c0ce}
.assistTrack{height:3px;min-height:3px;background:#40536a;border-radius:4px;overflow:hidden}
#assistProgress{height:100%;width:0;background:#64e9cb}
#assistBackground{position:absolute;inset:0;width:100%;height:100%;object-fit:contain;z-index:0;opacity:.36;pointer-events:none;display:none}
body[data-gaze-assist=background].assist-live-bg #assistBackground{display:block}
body[data-gaze-assist=background].assist-live-bg #board .tile{background:linear-gradient(150deg,#233c5790,#101e3270);z-index:1}
body[data-gaze-assist=background].assist-live-bg #board .tile.active{border-color:#70f5da;box-shadow:inset 0 0 0 2px #70f5da,inset 0 0 18px #2be4df45}
body[data-gaze-assist=background].assist-live-bg #board .tile.confirmed{background:#12624ecc}
body[data-gaze-assist=background].assist-live-bg #board .tile span:not(.bar){text-shadow:0 1px 4px #000,0 0 6px #000}
#gazeAssistMode{width:100%;font-size:.8rem}
""")
(root/'tests/gaze_assist.test.cjs').write_text("""
const assert=require('node:assert/strict');
const A=require('../android/app/src/main/assets/www/gaze_assist.js');
const p=Array.from({length:478},()=>({x:.5,y:.5}));
for(const i of [33,133,159,145,468])p[i]={x:.36,y:.44};
for(const i of [362,263,386,374,473])p[i]={x:.64,y:.46};
const c=A.eyeCrop(p,640,480);
assert(c.x<.36*640&&c.x+c.w>.64*640);
assert(c.y>=0&&c.y+c.h<=480);
assert.equal(A.eyeCrop(null,640,480),null);
assert.equal(A.eyeCrop(p,0,480),null);
const bad=p.slice();bad[468]={x:NaN,y:0};
assert.equal(A.eyeCrop(bad,640,480),null);
const base={running:true,visible:true,detected:true,valid:true,calibrated:true,headChanged:false,armed:false};
assert.equal(A.signalState(base).tone,'ok');
assert.match(A.signalState(base).text,/sin voz/);
assert.equal(A.signalState({...base,headChanged:true,armed:true}).tone,'warn');
assert.equal(A.signalState({...base,valid:false}).tone,'warn');
assert.equal(A.signalState({...base,running:false}).tone,'none');
assert.equal(A.signalState({...base,visible:false}).tone,'none');
console.log('OK: recorte de ambos ojos, límites de imagen, postura y señal incierta');
""")
print('Mi Voz 0.19: asistencia visual opcional, sin servicios de pago')
