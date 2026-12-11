from pathlib import Path
import sys

root = Path(sys.argv[1])
preview = '--preview' in sys.argv[2:]
web = root / 'android/app/src/main/assets/www'

def edit(path, pairs):
    s = path.read_text(encoding='utf-8')
    for old, new in pairs:
        if s.count(old) != 1:
            raise RuntimeError(f'{path}: expected exactly one {old}')
        s = s.replace(old, new, 1)
    path.write_text(s, encoding='utf-8')

edit(web/'index.html', [
    ('<option value="comfort">Confort (recomendado)</option>',
     '<option value="fine" selected>Suave (movimientos chicos)</option><option value="comfort">Confort anterior</option>'),
    ('<button id="boardRestore">Recuperar calibración</button>',
     '<label>Sensibilidad del puntero <select id="boardSensitivity"><option value="fine" selected>Suave (movimientos chicos)</option><option value="comfort">Confort anterior</option><option value="balanced">Equilibrado</option><option value="fast">Rápido</option></select></label><button id="boardRestore">Recuperar calibración</button>'),
])
edit(web/'app.js', [
    ("""const preview=pos&&Number.isFinite(pos.x)&&Number.isFinite(pos.y)?{x:Math.max(0,Math.min(1,pos.x)),y:Math.max(0,Math.min(1,pos.y))}:null;
 const result=boardStable.step(preview,t);""",
     """// Hold the last reliable position briefly; never move it using a lost/out-of-range signal.
 const result=boardStable.step(signal?pos:null,t);"""),
    ('boardStable=new GazeStability.Cursor(session.stabilityProfile);',
     """const profile=Object.hasOwn(GazeStability.profiles,session.stabilityProfile)?session.stabilityProfile:'fine';
 $('boardSensitivity').value=profile;
 boardStable=new GazeStability.Cursor(profile,session.model.mesh?.noise);
 boardEye.stabilityProfile=profile;"""),
    ("stabilityProfile:$('eyeStabilityProfile').value};",
     "stabilityProfile:$('boardSensitivity').value};"),
])
with (web/'app.js').open('a',encoding='utf-8') as f:
    f.write("""
$('boardSensitivity').onchange=()=>{
 if(!boardEye||!boardStable)return;
 boardEye.stabilityProfile=$('boardSensitivity').value;
 boardStable.configure(boardEye.stabilityProfile,boardEye.model.mesh?.noise);
 boardHold.reset();blinkNav.reset();armed=false;paint(null);hideCursor();refresh();
 const saved=saveBoardCalibration(boardEye);
 status((saved?'Sensibilidad guardada.':'Sensibilidad activa, sin guardar.')+' Pulsá Mirada para habilitar la voz.');
};
""")
if preview:
    edit(root/'android/app/build.gradle', [("applicationId 'ar.mivoz.app'", "applicationId 'ar.mivoz.app.preview17'")])
    edit(root/'android/app/src/main/AndroidManifest.xml', [
        ('android:label="Mi Voz"', 'android:label="Mi Voz 0.17 Prueba"'),
        ('android:name=".MainActivity"', 'android:name="ar.mivoz.app.MainActivity"'),
    ])
    edit(web/'index.html', [
        ('<strong>Mi Voz</strong>', '<strong>Mi Voz 0.17 · Prueba</strong>'),
        ('<button id="updates">Buscar actualizaciones</button>', '<button id="updates" hidden disabled>Actualizaciones desactivadas</button>'),
    ])
    with (web/'app.js').open('a',encoding='utf-8') as f:
        f.write("\n$('updates').onclick=null;\n")
import shutil
shutil.copyfile(Path(__file__).with_name('gaze_017.test.cjs'),root/'tests/gaze_017.test.cjs')
print('Mi Voz 0.17: malla de corrección y sensibilidad de movimientos chicos')
