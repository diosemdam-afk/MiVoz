from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]); main=root/'android/app/src/main';w=main/'assets/www'
shutil.copyfile('neural_gaze.js',w/'neural_gaze.js')
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<script src="optical_gaze.js"></script>','<script src="optical_gaze.js"></script><script src="vendor/ort/ort.wasm.min.js"></script><script src="neural_gaze.js"></script>')
rep('<option value="optical">Óptico + adaptación local (experimental)</option>','<option value="optical">Óptico + adaptación local (experimental)</option><option value="neural">MobileGaze ONNX · solo prueba visual</option>')
rep('<button id="boardRestore">Recuperar calibración</button>','''<button id="importGazeModel">Importar modelo ONNX autorizado</button><small id="neuralReadout">MobileGaze: no hay pesos cargados. Solo investigación visual, sin voz. El APK no incluye pesos de terceros.</small><button id="boardRestore">Recuperar calibración</button>''')
p.write_text(s)
p=w/'app.js';s=p.read_text()
rep('function process(f,t,p,count){\n if(!EyeLab.isOpen()',"""function process(f,t,p,count){
 if(!EyeLab.isOpen()&&(boardTraining?.engine||boardEye?.engine||currentEyeEngine())==='neural'){
  if(!NeuralGaze.ready()){hideCursor();return;}
  if(!f||!p){NeuralGaze.cancel();processCore(null,t,p,count);return;}
  const training=boardTraining,session=boardEye;
  NeuralGaze.frame(video,p,f,t,(features,stamp,ms)=>{
   if(!running||EyeLab.isOpen()||currentEyeEngine()!=='neural'||training!==boardTraining||session!==boardEye)return;
   $('neuralReadout').textContent='MobileGaze · '+Math.round(ms)+' ms · '+(features?'estimación angular':'señal insuficiente o lenta');
   processCore(performance.now()-stamp<=250?features:null,stamp,p,count);
  });
  return;
 }
 processCore(f,t,p,count);
}
function processCore(f,t,p,count){
 if(!EyeLab.isOpen()""")
rep("function currentEyeEngine(){return $('eyeEngine').value==='optical'?'optical':'iris';}","function currentEyeEngine(){const v=$('eyeEngine').value;return v==='optical'||v==='neural'?v:'iris';}")
rep("function calibrationKey(engine=currentEyeEngine()){return BOARD_CAL_KEY+(engine==='optical'?'.optical':'');}","function calibrationKey(engine=currentEyeEngine()){return BOARD_CAL_KEY+(engine==='optical'?'.optical':engine==='neural'?'.neural.'+(NeuralGaze.id()||'unloaded'):'');}")
rep("$('eyeEngine').value=engine==='optical'?'optical':'iris';","$('eyeEngine').value=engine==='optical'||engine==='neural'?engine:'iris';")
rep("function startBoardTraining(){\n if(!running||EyeLab.isOpen())return;","function startBoardTraining(){\n if(!running||EyeLab.isOpen())return;\n if(currentEyeEngine()==='neural'&&!NeuralGaze.ready()){status('Importá primero el modelo ONNX en Ajustes.');return;}")
rep("const trained=(c.engine==='optical'?EyeLabEngine.trainAdaptive:EyeLabEngine.train)","const trained=(c.engine!=='iris'?EyeLabEngine.trainAdaptive:EyeLabEngine.train)")
rep("session.engine==='optical'?'óptico':'clásico'","session.engine==='neural'?'ONNX visual':session.engine==='optical'?'óptico':'clásico'")
rep("next==='optical'?'óptico experimental':'clásico'","next==='neural'?'ONNX visual':next==='optical'?'óptico experimental':'clásico'")
rep("if($('blinkPages').checked&&armed&&panel.hidden&&!cal){","if(boardEye.engine!=='neural'&&$('blinkPages').checked&&armed&&panel.hidden&&!cal){")
rep("const geo=cardGeometry(),enabled=armed&&panel.hidden;","const geo=cardGeometry(),enabled=armed&&panel.hidden&&session.engine!=='neural';")
rep("$('arm').onclick=()=>{if(!model)return;","$('arm').onclick=()=>{if(boardEye?.engine==='neural'){status('ONNX es una prueba visual; la voz ocular está deshabilitada.');return;}if(!model)return;")
rep("function invalidate(msg){","function invalidate(msg){\n NeuralGaze.cancel();")
rep("try{setEyeEngine(localStorage.getItem('mivoz.eye-engine.v1'));}catch(e){}","try{const lastEngine=localStorage.getItem('mivoz.eye-engine.v1');setEyeEngine(lastEngine==='neural'?'iris':lastEngine);}catch(e){}")
rep("calibrationState=saved?'Calibración disponible · pulsá Mirada para habilitar voz.':'Calibración activa en memoria · no se pudo guardar. Pulsá Mirada.';","calibrationState=session.engine==='neural'?'Calibración ONNX disponible · solo cursor, sin voz.':saved?'Calibración disponible · pulsá Mirada para habilitar voz.':'Calibración activa en memoria · no se pudo guardar. Pulsá Mirada.';")
rep("status('Calibración recuperada. Pulsá Mirada y mirá PAUSA para verificar.');","status(session.engine==='neural'?'Calibración ONNX recuperada · solo cursor.':'Calibración recuperada. Pulsá Mirada y mirá PAUSA para verificar.');")
rep("+trained.cv.toFixed(1)+' px. Pulsá Mirada.');","+trained.cv.toFixed(1)+' px. '+(session.engine==='neural'?'Solo cursor, sin voz.':'Pulsá Mirada.'));")

s+="""
$('importGazeModel').onclick=()=>{
 if(!window.NativeVoice?.chooseGazeModel){status('Importación disponible solo en Android.');return;}
 if(NeuralGaze.busy()){status('Esperá que termine la inferencia.');return;}
 window.NativeVoice.chooseGazeModel();
};
globalThis.NeuralGazeImported=async size=>{
 if(size<=0){$('neuralReadout').textContent=size===0?'Importación cancelada':'No se pudo leer el modelo';return;}
 $('neuralReadout').textContent='Verificando modelo ONNX…';
 invalidate();setEyeEngine('neural');
 try{
  const bytes=new Uint8Array(size);
  for(let offset=0;offset<size;offset+=65536){
   const part=atob(window.NativeVoice.readGazeModelPart(offset,Math.min(65536,size-offset)));
   if(part.length!==Math.min(65536,size-offset))throw Error('Lectura incompleta');
   for(let i=0;i<part.length;i++)bytes[offset+i]=part.charCodeAt(i);
  }
  window.NativeVoice.clearGazeModel();
  await NeuralGaze.load(bytes);
  $('neuralReadout').textContent='Modelo compatible cargado · prueba visual sin voz. Activá cámara y calibrá 9 puntos.';
  status('ONNX cargado. Activá cámara y calibrá.');
 }catch(e){$('neuralReadout').textContent='Error ONNX: '+e.message;setEyeEngine('iris');status('ONNX no disponible. Motor clásico seleccionado.');}
 finally{window.NativeVoice.clearGazeModel();}
};
"""
p.write_text(s)
p=main/'java/ar/mivoz/app/MainActivity.java';s=p.read_text()
rep('    private PermissionRequest pending;','''    private PermissionRequest pending;
    private static final int GAZE_MODEL_CODE = 31;
    private volatile byte[] gazeModelBytes;''')
rep('            @JavascriptInterface public void speak(String message) {','''            @JavascriptInterface public void chooseGazeModel() {
                runOnUiThread(() -> {
                    gazeModelBytes = null;
                    try {
                        android.content.Intent intent = new android.content.Intent(android.content.Intent.ACTION_OPEN_DOCUMENT);
                        intent.addCategory(android.content.Intent.CATEGORY_OPENABLE);
                        intent.setType("*/*");
                        startActivityForResult(intent, GAZE_MODEL_CODE);
                    } catch (Exception e) {
                        if (web != null) web.evaluateJavascript("window.NeuralGazeImported(-1)", null);
                    }
                });
            }
            @JavascriptInterface public String readGazeModelPart(int offset, int length) {
                byte[] data = gazeModelBytes;
                if (data == null || offset < 0 || length < 1 || length > 65536 || offset > data.length - length) return "";
                return android.util.Base64.encodeToString(data, offset, length, android.util.Base64.NO_WRAP);
            }
            @JavascriptInterface public void clearGazeModel() { gazeModelBytes = null; }
            @JavascriptInterface public void speak(String message) {''')
rep('    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {','''    @Override protected void onActivityResult(int requestCode, int resultCode, android.content.Intent data) {
        super.onActivityResult(requestCode, resultCode, data);
        if (requestCode != GAZE_MODEL_CODE) return;
        if (resultCode != RESULT_OK || data == null || data.getData() == null) {
            if (web != null) web.evaluateJavascript("window.NeuralGazeImported(0)", null);
            return;
        }
        final Uri uri = data.getData();
        new Thread(() -> {
            int length = -1;
            try (java.io.InputStream input = getContentResolver().openInputStream(uri);
                 java.io.ByteArrayOutputStream output = new java.io.ByteArrayOutputStream()) {
                if (input == null) throw new java.io.IOException("No stream");
                byte[] buffer = new byte[65536];
                int n;
                while ((n = input.read(buffer)) != -1) {
                    if (output.size() + n > 24 * 1024 * 1024) throw new java.io.IOException("Model too large");
                    output.write(buffer, 0, n);
                }
                gazeModelBytes = output.toByteArray();
                length = gazeModelBytes.length;
            } catch (Exception e) { gazeModelBytes = null; }
            final int size = length;
            runOnUiThread(() -> {
                if (web != null && !isDestroyed()) web.evaluateJavascript("window.NeuralGazeImported(" + size + ")", null);
                else gazeModelBytes = null;
            });
        }).start();
    }
    @Override public void onRequestPermissionsResult(int code, String[] permissions, int[] results) {''')
rep('    @Override protected void onDestroy() {','    @Override protected void onDestroy() {\n        gazeModelBytes = null;')
p.write_text(s)
(root/'tests/neural_gaze.test.cjs').write_text("""
const assert=require('node:assert/strict');
const A=require('../android/app/src/main/assets/www/neural_gaze.js');
const logits=i=>{const v=new Float32Array(90).fill(-100);v[i]=100;return v;};
assert(Math.abs(A.angle(logits(45)))<1e-8);
assert(Math.abs(A.angle(logits(50))-20*Math.PI/180)<1e-8);
assert.equal(A.angle([1]),null);
assert.equal(A.decode({yaw:{data:logits(45)},pitch:{data:[1]}}),null);
assert(!A.ready());
console.log('OK: contrato angular MobileGaze, rechazo de salidas inválidas, sin pesos precargados');
""")
print('Mi Voz 0.17: importación ONNX local, investigación visual sin emisión de voz')
