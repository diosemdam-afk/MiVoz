from pathlib import Path
import sys, shutil
root=Path(sys.argv[1])
w=root/'android/app/src/main/assets/www'
for name in ['eye_lab_engine.js','eye_lab_ui.js']:
    shutil.copyfile(name,w/name)
h=w/'index.html';s=h.read_text()
def rep(a,b):
    global s
    assert a in s,a
    s=s.replace(a,b,1)
rep('<button id="settings" aria-expanded="false">Ajustes</button>','<div class="headerActions"><button id="eyeLabOpen">Eye Lab</button><button id="settings" aria-expanded="false">Ajustes</button></div>')
rep('<script type="module" src="app.js"></script>', '''<section id="eyeLab" hidden aria-label="Laboratorio de seguimiento ocular">
<div class="eyeLabHead"><div><strong>Eye Tracking Lab</strong><small>MI VOZ · PRUEBA SIN AUDIO</small></div><button id="eyeLabClose">Salir</button></div>
<div id="eyeLabInfo" role="status">Preparando cámara…</div>
<div class="eyeLabButtons"><button id="eyeLabStart">Calibrar 9 puntos</button><button id="eyeLabValidate" disabled>Medir precisión</button><button id="eyeLabCenter">Centrar</button></div>
<div id="eyeLabField"><div class="eyeLabCross"></div><div id="eyeLabTarget" hidden></div><div id="eyeLabPointer" hidden></div></div>
<div class="eyeLabReadout"><div id="eyeLabSignal">Esperando cámara</div><div id="eyeLabXY">X — · Y —</div><div id="eyeLabMetrics">Sin calibración</div><div id="eyeLabReport" hidden></div></div>
</section><script src="eye_lab_engine.js"></script><script src="eye_lab_ui.js"></script><script type="module" src="app.js"></script>''')
h.write_text(s)
p=w/'app.js';s=p.read_text()
rep('function process(f,t,p,count){','function process(f,t,p,count){\n if(EyeLab.isOpen()){EyeLab.frame(f,t);return;}')
# Keep lab isolated from the existing communication path.
s+="""
EyeLab.init(()=>{
 if(cal)endCalibration();
 armed=false;dwell.reset();paint(null);hideCursor();showPanel(false);
 document.body.classList.remove('diagnostic');$('diagnose').setAttribute('aria-pressed','false');$('visionLab').setAttribute('aria-hidden','true');
 if(!running&&!busy)start();
 refresh();
},()=>{stop();});
"""
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
.headerActions{display:flex;gap:5px;align-items:center}
.headerActions button{font-size:.82rem;padding:6px 9px}
#eyeLab{position:fixed;inset:0;z-index:100;background:#091322;color:#edf9ff;display:flex;flex-direction:column;gap:8px;padding:10px;overflow:hidden;height:100dvh}
#eyeLab[hidden]{display:none}
.eyeLabHead{display:flex;align-items:center;justify-content:space-between;flex-shrink:0}
.eyeLabHead strong{font-size:1.25rem;display:block;color:#69efe2}
.eyeLabHead small{font-size:.65rem;letter-spacing:.12em;color:#a9c7d6;display:block}
#eyeLabInfo{height:3.5em;flex-shrink:0;font-size:.8rem;overflow:auto;background:#132439;border-radius:9px;padding:7px;line-height:1.3}
.eyeLabButtons{display:grid;grid-template-columns:1.25fr 1.25fr .75fr;gap:5px;flex-shrink:0}
.eyeLabButtons button{font-size:.73rem;padding:4px}
#eyeLabField{position:relative;flex:1;min-height:100px;overflow:hidden;border:1px solid #3b5b73;border-radius:12px;background-color:#101e32;background-image:linear-gradient(#2a415555 1px,transparent 1px),linear-gradient(90deg,#2a415555 1px,transparent 1px);background-size:10% 10%}
.eyeLabCross{position:absolute;left:50%;top:50%;width:14px;height:14px;border:1px solid #55738a;border-radius:50%;transform:translate(-50%,-50%)}
#eyeLabTarget,#eyeLabPointer{position:absolute;transform:translate(-50%,-50%);pointer-events:none;border-radius:50%;z-index:2}
#eyeLabTarget{width:23px;height:23px;background:#42e8b0;box-shadow:0 0 0 7px #42e8b02e,0 0 18px #42e8b080}
#eyeLabTarget.capturing{background:#fff;border:4px solid #42e8b0}
#eyeLabPointer{width:31px;height:31px;border:3px solid #5cffee;box-shadow:0 0 12px #5cffee80}
#eyeLabPointer::after{content:'';position:absolute;left:50%;top:50%;width:5px;height:5px;transform:translate(-50%,-50%);background:white;border-radius:50%}
#eyeLabPointer.uncalibrated{border-color:#ffb75c;box-shadow:0 0 12px #ffb75c80}
.eyeLabReadout{flex-shrink:0;background:#132439;border:1px solid #35516a;border-radius:10px;padding:7px;font-size:.73rem;line-height:1.35;height:110px;overflow:auto}
#eyeLabSignal{color:#76e4ca}#eyeLabXY{color:#abcbe2}#eyeLabMetrics{font-weight:700;color:white}
#eyeLabReport{color:#ffc682;margin-top:3px}
""")
test=root/'tests/eye_lab.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const E=require('../android/app/src/main/assets/www/eye_lab_engine.js');
const sample=(x,y)=>Array.from({length:24},(_,i)=>[.5+.12*(x-.5)+(i%3-1)*.0006,.03+.08*(y-.5)+(i%5-2)*.0003,.5+.10*(x-.5),.04+.075*(y-.5),.02,.3]);
const rows=[.15,.5,.85].flatMap(y=>[.15,.5,.85].map(x=>({p:{x,y},samples:sample(x,y)})));
const t=E.train(rows,440,700);
const validation=[{x:.32,y:.28},{x:.72,y:.37},{x:.25,y:.73},{x:.68,y:.76},{x:.52,y:.19}].map(p=>({p,predictions:sample(p.x,p.y).map(f=>E.predict(t.model,f))}));
const report=E.summarize(validation,440,700);assert(report.mean<10);assert.equal(report.targets.length,5);
assert.equal(E.predict(t.model,null),null);
assert.throws(()=>E.train(rows.slice(0,8),440,700));
assert.equal(E.summarize([],440,700),null);
console.log('OK: 9 puntos de ajuste, 5 independientes, error en pixeles CSS y rechazo de señal ausente');
""")
print('Mi Voz 0.9: laboratorio independiente sin audio')
