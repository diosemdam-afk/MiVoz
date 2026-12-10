from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]);w=root/'android/app/src/main/assets/www'
shutil.copyfile('neuro_motion.js',w/'neuro_motion.js')
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<script src="eye_lab_ui.js"></script>','<script src="neuro_motion.js"></script><script src="eye_lab_ui.js"></script>')
rep('<button id="eyeGameStart" disabled>Jugar</button>','<button id="eyeGameStart" disabled>Jugar</button><button id="neuroMotionStart" disabled>NeuroMotion</button>')
rep('<div id="eyeLabField">','''<div id="eyeLabField"><div id="neuroMotionLayer" hidden aria-label="Simulador visual NeuroMotion">
<div class="nmLabel">NEUROMOTION · SOLO SIMULACIÓN</div>
<div class="nmStage"><div class="nmShoulders"></div><div class="nmNeck"></div><div id="neuroMotionAvatar" data-pose="center"><div class="nmHair"></div><div class="nmFace"><div class="nmEye"><i></i></div><div class="nmEye"><i></i></div><div class="nmNose"></div><div class="nmMouth"></div></div></div></div>
<div id="neuroMotionStatus" role="status">Sin señal estable</div></div>''')
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
.eyeGameControls{grid-template-columns:repeat(3,minmax(0,1fr))}
#neuroMotionStart{font-size:.7rem;color:#a3efe8;border-color:#4a9798}
#neuroMotionLayer{position:absolute;inset:0;z-index:1;pointer-events:none;background:radial-gradient(ellipse at center,#1b3a4b,#0b1827 70%);overflow:hidden}
#neuroMotionLayer[hidden]{display:none!important}
.nmLabel,#neuroMotionStatus{position:absolute;left:8px;right:8px;text-align:center;color:#a8eee1;font-size:.7rem;padding:8px;background:#0d2231cc;border-radius:8px}
.nmLabel{top:8px}#neuroMotionStatus{bottom:8px}
.nmStage{position:absolute;left:50%;top:50%;width:180px;height:200px;transform:translate(-50%,-50%);perspective:460px}
.nmShoulders{position:absolute;bottom:0;width:180px;height:62px;border-radius:60px 60px 12px 12px;background:linear-gradient(100deg,#247886,#44a9a7,#185264)}
.nmNeck{position:absolute;left:72px;top:105px;width:36px;height:55px;background:#b58f70;border-radius:9px}
#neuroMotionAvatar{position:absolute;top:12px;left:34px;width:112px;height:140px;transform-origin:50% 90%;transition:transform .24s ease-out,opacity .18s;--ry:0deg;--rx:0deg;transform:rotateY(var(--ry)) rotateX(var(--rx))}
#neuroMotionAvatar[data-pose^=left]{--ry:-28deg}
#neuroMotionAvatar[data-pose^=right]{--ry:28deg}
#neuroMotionAvatar[data-pose$=up]{--rx:17deg}
#neuroMotionAvatar[data-pose$=down]{--rx:-17deg}
#neuroMotionAvatar.noSignal{opacity:.55}
.nmFace{position:absolute;inset:7px 4px 0;background:radial-gradient(ellipse at 35% 30%,#f1d5b4,#bd9473);border-radius:48% 48% 43% 43%;display:flex;justify-content:center;gap:20px;padding-top:49px}
.nmHair{position:absolute;inset:0 1px auto;height:35px;background:#314653;border-radius:60% 60% 25% 25%;z-index:2}
.nmEye{width:25px;height:13px;border-radius:50%;background:#fff;display:grid;place-items:center;box-shadow:0 1px 2px #845f4c}
.nmEye i{display:block;width:10px;height:10px;border-radius:50%;background:#314a59;transition:transform .2s}
#neuroMotionAvatar[data-pose^=left] .nmEye i{transform:translateX(-4px)}
#neuroMotionAvatar[data-pose^=right] .nmEye i{transform:translateX(4px)}
.nmNose{position:absolute;top:69px;left:47px;width:10px;height:16px;border-right:2px solid #a47760;border-bottom:2px solid #a47760;border-radius:0 0 5px 5px}
.nmMouth{position:absolute;top:97px;width:29px;height:10px;border-bottom:3px solid #985c57;border-radius:50%}
""")
test=root/'tests/neuro_motion.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const {direction}=require('../android/app/src/main/assets/www/neuro_motion.js');
assert.equal(direction({x:.5,y:.5}),'center');
assert.equal(direction({x:.2,y:.5}),'left');
assert.equal(direction({x:.8,y:.2}),'right-up');
assert.equal(direction({x:.2,y:.8}),'left-down');
assert.equal(direction({x:.5,y:.8}),'down');
assert.equal(direction(null),null);
assert.equal(direction({x:NaN,y:.5}),null);
assert.equal(direction({x:1.2,y:.5}),null);
console.log('OK: avatar virtual, direcciones y ausencia de señal');
""")
print('Mi Voz 0.13: NeuroMotion exclusivamente visual')
