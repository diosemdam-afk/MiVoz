"""Install the silent benchmark only in the side-by-side research APK."""
from pathlib import Path
import re
import shutil
import sys

root = Path(sys.argv[1])
web = root / 'android/app/src/main/assets/www'
repo = Path(__file__).resolve().parent
shutil.copyfile(repo / 'device_gaze_benchmark.js', web / 'device_gaze_benchmark.js')
shutil.copyfile(repo / 'device_gaze_benchmark.css', web / 'device_gaze_benchmark.css')

def update(p, edits):
    s = p.read_text(encoding='utf-8')
    for old, new in edits:
        if s.count(old) != 1:
            raise RuntimeError(f'{p}: expected exactly one {old}')
        s = s.replace(old, new, 1)
    p.write_text(s, encoding='utf-8')

update(web / 'index.html', [
    ('</head>', '<link rel="stylesheet" href="device_gaze_benchmark.css"></head>'),
    ('<script src="eye_lab_ui.js"></script>',
     '<script src="device_gaze_benchmark.js"></script><script src="eye_lab_ui.js"></script>'),
])
engine = web / 'eye_lab_ui.js'
update(engine, [
    ("const stableCursor=new GazeStability.Cursor('comfort');",
     "const stableCursor=new GazeStability.Cursor('comfort');\nlet benchmark=null;"),
    ("const reset=()=>{NeuroMotion.stop();",
     "const reset=()=>{benchmark?.close();benchmark?.setEnabled(false);NeuroMotion.stop();"),
    ("function setup(next,t){NeuroMotion.stop();",
     "function setup(next,t){benchmark?.close();benchmark?.setEnabled(false);NeuroMotion.stop();"),
    ("$('eyeLabStart').disabled=false;\n}\nfunction frame",
     "$('eyeLabStart').disabled=false;benchmark?.setEnabled(stage==='track'&&!!model);\n}\nfunction frame"),
    (" let p=valid&&model?E.predict(model,f):null;",
     " let p=valid&&model?E.predict(model,f):null;\n if(benchmark?.active()){benchmark.frame(valid&&!headMoved?p:null,t);return;}"),
    ("function init(onOpen,onClose,onApply){",
     """function init(onOpen,onClose,onApply){
 benchmark=GazeDeviceBenchmark.mount($('eyeLabField'),{
  allowed:()=>opened&&stage==='track'&&!!model,
  config:()=>({profile:stableCursor.profile,dwell:Number($('duration').value)||1500}),
  pause(){
   EyeGame.stop();NeuroMotion.stop();
   $('eyeGameStart').textContent='Jugar';$('neuroMotionStart').textContent='NeuroMotion';
   $('eyeLabPointer').hidden=true;$('eyeLabTarget').hidden=true;
   for(const id of ['eyeStabilityProfile','eyeLabStart','eyeLabValidate','eyeLabApply','eyeGameStart','eyeGameLevel','neuroMotionStart'])$(id).disabled=true;
  },
  resume(){
   stableCursor.reset();
   if(opened&&stage==='track'&&model){
    for(const id of ['eyeStabilityProfile','eyeLabStart','eyeLabValidate','eyeLabApply','eyeGameStart','eyeGameLevel','neuroMotionStart'])$(id).disabled=false;
   }
  }
 });"""),
])
# Build a separately installable app, with no production signing or updater.
g = root / 'android/app/build.gradle'
s = g.read_text(encoding='utf-8')
s, n = re.subn(r'(applicationId\s+[\'"])([^\'"]+)([\'"])', r'\g<1>\g<2>.research\g<3>', s)
if n != 1:
    raise RuntimeError('Expected exactly one Android application identifier')
g.write_text(s, encoding='utf-8')
manifest = root / 'android/app/src/main/AndroidManifest.xml'
s, n = re.subn(r'android:label="[^"]+"', 'android:label="Mi Voz Laboratorio"', manifest.read_text(encoding='utf-8'), count=1)
if n != 1:
    raise RuntimeError('Expected an explicit app label')
old = 'android:name=".MainActivity"'
if s.count(old) != 1:
    raise RuntimeError('Expected MainActivity declaration')
manifest.write_text(s.replace(old, 'android:name="ar.mivoz.app.MainActivity"'), encoding='utf-8')
j = root / 'android/app/src/main/java/ar/mivoz/app/MainActivity.java'
s = j.read_text(encoding='utf-8')
a = s.index('            @JavascriptInterface public void openUpdates() {')
b = s.index('            @JavascriptInterface public void speak(', a)
j.write_text(s[:a] + s[b:], encoding='utf-8')
update(web / 'index.html', [('<button id="updates">Buscar actualizaciones</button>',
                              '<button id="updates" hidden disabled>Actualizaciones desactivadas</button>')])
