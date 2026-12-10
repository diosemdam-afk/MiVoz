from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]);w=root/'android/app/src/main/assets/www'
shutil.copyfile('eye_game.js',w/'eye_game.js')
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<div id="eyeLabField">','<div class="eyeGameControls"><select id="eyeGameLevel" aria-label="Dificultad del juego" disabled><option value="1">Circuito libre</option><option value="2">Con obstáculos</option></select><button id="eyeGameStart" disabled>Jugar</button></div><div id="eyeLabField"><div id="eyeGameLayer" hidden><div id="eyeGameScore" hidden></div><div id="eyeGameObstacle" hidden></div><div id="eyeGameGoal" hidden>★</div><div id="eyeGameCar" aria-label="Auto">🚙</div><div id="eyeGameInfo" hidden></div></div>')
rep('<script src="eye_lab_ui.js"></script>','<script src="eye_game.js"></script><script src="eye_lab_ui.js"></script>')
p.write_text(s)
with (w/'style.css').open('a') as f:f.write("""
.eyeGameControls{display:grid;grid-template-columns:1.3fr 1fr;gap:5px;flex-shrink:0}
.eyeGameControls button,.eyeGameControls select{font-size:.78rem;min-height:36px;padding:3px 8px}
#eyeGameStart{border-color:#3abcb0;color:#8affde}
#eyeGameLayer{position:absolute;inset:0;pointer-events:none;z-index:1;background:#101d2a}
#eyeGameLayer[hidden],#eyeGameGoal[hidden],#eyeGameObstacle[hidden]{display:none!important}
#eyeGameScore,#eyeGameInfo{position:absolute;left:5px;right:5px;padding:4px;border-radius:5px;text-align:center;color:#a6fbe6;background:#0a1827d9;font-size:.68rem;line-height:1.25;z-index:3}
#eyeGameScore{top:5px}#eyeGameInfo{bottom:5px}
#eyeGameCar,#eyeGameGoal{position:absolute;transform:translate(-50%,-50%);display:grid;place-items:center}
#eyeGameCar{font-size:clamp(21px,7vw,35px);width:8%;height:7%;filter:drop-shadow(0 0 5px #66cfff);z-index:2}
#eyeGameGoal{width:15%;aspect-ratio:1;border:2px solid #63eab2;border-radius:50%;color:#ffd46c;font-size:clamp(20px,6vw,30px);background:conic-gradient(#42e8b06b var(--hold,0%),#15374a 0);box-shadow:0 0 12px #42e8b03b}
#eyeGameObstacle{position:absolute;left:42%;top:39%;width:16%;height:22%;border:2px solid #ffb869;border-radius:7px;background:repeating-linear-gradient(135deg,#663e32 0 8px,#bd8a4d 8px 16px)}
#eyeLabPointer{z-index:4}
""")
test=root/'tests/eye_game.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const G=require('../android/app/src/main/assets/www/eye_game.js');
let s=G.create(),t=0;
for(const p of G.goals){for(let i=0;i<100&&!s.done;i++){const before=s.index;G.update(s,p,t+=50);if(s.index!==before)break;}}
assert.equal(s.index,6);assert(s.done);
let q=G.create();q.car={...G.goals[0]};G.update(q,G.goals[0],0);for(let i=1;i<=10;i++)G.update(q,G.goals[0],i*50);assert(q.hold>0);G.update(q,null,550);assert.equal(q.hold,0);assert(q.paused);G.update(q,G.goals[0],2000);assert.equal(q.hold,0);assert.equal(q.index,0);
let b=G.create(2);b.car={x:.3,y:.5};for(let i=0;i<30;i++)G.update(b,{x:.8,y:.5},i*50);assert.equal(b.hits,1);assert(b.car.x<.42);
console.log('OK: seis destinos, pausa por pérdida de señal, fijación continua y obstáculo');
""")
print('Mi Voz 0.11: juego de precisión ocular dentro de Eye Lab')
