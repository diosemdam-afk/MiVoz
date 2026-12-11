from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]); w=root/'android/app/src/main/assets/www'
shutil.copyfile('optical_gaze.js',w/'optical_gaze.js')
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<script src="eye_lab_engine.js"></script>','<script src="eye_lab_engine.js"></script><script src="optical_gaze.js"></script>')
rep('<button id="boardRestore">Recuperar calibración</button>','''<label>Motor ocular <select id="eyeEngine"><option value="iris">MediaPipe · clásico</option><option value="optical">Óptico + adaptación local (experimental)</option></select></label><small>Motor óptico: analiza píxeles de ambos ojos y compara regresión con una red radial entrenada localmente. Requiere calibración propia. Eye Lab conserva el motor clásico.</small><button id="boardRestore">Recuperar calibración</button>''')
p.write_text(s)
p=w/'app.js';s=p.read_text()
rep('function process(f,t,p,count){\n if(boardTraining)',"""function process(f,t,p,count){
 if(!EyeLab.isOpen()&&(boardTraining?.engine||boardEye?.engine||currentEyeEngine())==='optical'){
  f=OpticalGaze.features(video,p,f);
 }
 if(boardTraining)""")
rep("const BOARD_CAL_KEY='mivoz.board-calibration.v1';","""const BOARD_CAL_KEY='mivoz.board-calibration.v1';
function currentEyeEngine(){return $('eyeEngine').value==='optical'?'optical':'iris';}
function calibrationKey(engine=currentEyeEngine()){return BOARD_CAL_KEY+(engine==='optical'?'.optical':'');}
function setEyeEngine(engine){
 $('eyeEngine').value=engine==='optical'?'optical':'iris';
 try{localStorage.setItem('mivoz.eye-engine.v1',currentEyeEngine());}catch(e){}
}""")
rep("const data={schema:1,model:EyeLabEngine.pack(session.model)","const data={schema:1,engine:session.engine||'iris',model:EyeLabEngine.pack(session.model)")
rep('localStorage.setItem(BOARD_CAL_KEY,JSON.stringify(data))','localStorage.setItem(calibrationKey(data.engine),JSON.stringify(data))')
rep('const d=JSON.parse(localStorage.getItem(BOARD_CAL_KEY));','const d=JSON.parse(localStorage.getItem(calibrationKey()));')
rep("if(!d||d.schema!==1||!compatibleViewport(d))return null;","if(!d||d.schema!==1||(d.engine||'iris')!==currentEyeEngine()||!compatibleViewport(d))return null;")
rep('return {...d,model};','return {...d,engine:d.engine||"iris",model};')
rep('boardEye={...session,board:rectData(board.getBoundingClientRect())};','boardEye={...session,engine:session.engine||"iris",board:rectData(board.getBoundingClientRect())};setEyeEngine(boardEye.engine);')
rep("boardTraining={source:r,viewport:","boardTraining={engine:currentEyeEngine(),source:r,viewport:")
rep("const trained=EyeLabEngine.train(c.rows,c.source.width,c.source.height);","const trained=(c.engine==='optical'?EyeLabEngine.trainAdaptive:EyeLabEngine.train)(c.rows,c.source.width,c.source.height);")
rep("const session={model:trained.model,headRef:","const session={engine:c.engine,model:trained.model,headRef:")
rep("cancelBoardTraining();installBoardCalibration(session,true);","cancelBoardTraining();installBoardCalibration(session,true);status('Motor '+(session.engine==='optical'?'óptico':'clásico')+' · '+session.model.name+' · error interno '+trained.cv.toFixed(1)+' px. Pulsá Mirada.');")
rep("localStorage.removeItem(BOARD_CAL_KEY)","localStorage.removeItem(calibrationKey())")
rep("['Eye Lab · '+session.model.name,","[(session.engine==='optical'?'Óptico + adaptación local':'MediaPipe')+' · '+session.model.name,")
s+="""
try{setEyeEngine(localStorage.getItem('mivoz.eye-engine.v1'));}catch(e){}
$('eyeEngine').onchange=()=>{
 const next=currentEyeEngine();
 setEyeEngine(next);invalidate('Motor cambiado. Calibrá o recuperá el perfil de este motor.');
 if(running&&restoreBoardCalibration())return;
 status('Motor '+(next==='optical'?'óptico experimental':'clásico')+' · Pulsá Calibrar.');
};
"""
p.write_text(s)
test=root/'tests/optical_gaze.test.cjs'
test.write_text("""
const assert=require('node:assert/strict');
const O=require('../android/app/src/main/assets/www/optical_gaze.js');
const E=require('../android/app/src/main/assets/www/eye_lab_engine.js');
const w=40,h=20,patch=(cx,cy)=>Array.from({length:w*h},(_,i)=>Math.hypot(i%w-cx,Math.floor(i/w)-cy)<4?25:180);
const a=O.centroid(patch(13,10),w,h),b=O.centroid(patch(27,10),w,h);
assert(b.x-a.x>.2);
assert.equal(O.centroid(new Array(w*h).fill(100),w,h),null);
assert.equal(O.features({},null,null),null);
const sample=(x,y)=>Array.from({length:24},(_,i)=>[.5+.12*(x-.5)+(i%3-1)*.0006,.03+.08*(y-.5),.5+.10*(x-.5),.04+.075*(y-.5),.02,.3]);
const rows=[.12,.5,.88].flatMap(y=>[.12,.5,.88].map(x=>({p:{x,y},samples:sample(x,y)})));
const fit=E.trainAdaptive(rows,400,600),f=sample(.7,.4)[0];
const pred=E.predict(fit.model,f);
assert(Math.hypot(pred.x-.7,pred.y-.4)<.08);
assert(fit.cv<=fit.baselineCv+1e-9);
assert.deepEqual(E.predict(E.unpack(JSON.parse(JSON.stringify(E.pack(fit.model)))),f),pred);
assert.equal(E.unpack({name:'Red RBF local'}),null);
const rbf={name:'Red RBF local',center:[0,0,0,0],scale:[1,1,1,1],width:1.2,prototypes:Array.from({length:9},()=>[0,0,0,0]),wx:[.4,...Array(13).fill(0)],wy:[.6,...Array(13).fill(0)]};
assert.deepEqual(E.predict(E.unpack(E.pack(rbf)),f),{x:.4,y:.6});
console.log('OK: movimiento de pupila simulado, bajo contraste rechazado, comparación de modelos y persistencia');
""")
print('Mi Voz 0.17: motor óptico experimental con aprendizaje local; sin pesos externos')
