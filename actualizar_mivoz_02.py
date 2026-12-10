from pathlib import Path
import sys

root=Path(sys.argv[1])
main=root/'android/app/src/main'
www=main/'assets/www'

def change(p,old,new):
    s=p.read_text()
    if old not in s: raise RuntimeError(f'No se encontró el texto esperado: {p}: {old[:100]}')
    p.write_text(s.replace(old,new,1))

h=www/'index.html'
change(h,"· 0.1","· 0.2")
change(h,'aria-expanded="true"','aria-expanded="false"')
change(h,'<section id="panel" aria-label="Ajustes del adulto"><div class="controls"><button id="camera">Activar cámara</button><button id="calibrate" disabled>Calibrar mirada</button><button id="arm" disabled>Habilitar mirada</button><button id="stop" disabled>Detener cámara</button></div>','<div class="toolbar"><button id="camera">Cámara</button><button id="calibrate" disabled>Calibrar</button><button id="arm" disabled>Mirada</button><button id="stop" disabled>Detener</button></div><section id="panel" hidden aria-label="Ajustes del adulto"><div class="controls"><button id="closePanel">Cerrar ajustes</button><button id="testVoice">Probar voz</button></div>')
change(h,"script-src 'self' 'wasm-unsafe-eval' https://cdn.jsdelivr.net; connect-src 'self' https://cdn.jsdelivr.net https://storage.googleapis.com","script-src 'self' 'wasm-unsafe-eval' blob:; connect-src 'self' blob:")
change(h,'<button id="repeat">Repetir voz</button>','<button id="repeat">Repetir voz</button><button id="quickVoice">Probar voz</button>')
css=www/'style.css'
with css.open('a') as f:
    f.write("""
/* 0.2: tablero principal sin superposición de cámara */
header{padding:8px 12px;flex-shrink:0}
body{min-height:100dvh}
main{height:auto;min-height:calc(100dvh - 60px);gap:7px;padding:8px}
#status{height:3em;min-height:3em;font-size:.82rem;overflow:auto}
.toolbar{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:5px;flex-shrink:0}
.toolbar button{font-size:.8rem;padding:5px 2px;min-width:0;min-height:44px}
#panel{position:static;max-width:none;margin:0;box-shadow:none;border:1px solid #a7b7c5;flex-shrink:0;max-height:46dvh;overflow:auto}
#panel[hidden]{display:none!important}
.preview{width:112px;max-height:90px;justify-self:start}
#board{min-height:220px;flex:1 0 220px}
#board .tile{min-height:100px}
.cal-row{flex-shrink:0;min-height:49px;max-height:none}
footer{gap:5px;padding:7px}
footer button{font-size:.8rem;padding:6px 8px}
@media(orientation:landscape){main{min-height:calc(100dvh - 50px)}#board{min-height:160px;flex-basis:160px}#board .tile{min-height:75px}.symbol{font-size:2rem}header{padding:4px 10px}#status{height:2.5em;min-height:2.5em}}
""")
js=www/'app.js'
change(js,"if(!cal&&panel.hidden)send(key,'Táctil');","if(!cal)send(key,'Táctil');")
s=js.read_text()
a=s.index('function speak(text)')
b=s.index('function send(',a)
s=s[:a]+"""let voiceAudio=null;
const voiceFiles={'Sí':'yes','No':'no','Quiero agua':'water','Quiero un abrazo':'hug','Quiero jugar':'play','Quiero descansar':'resting','Hola, soy Mi Voz':'test'};
function speak(text){try{
  if(voiceAudio){voiceAudio.pause();voiceAudio=null;}
  const file=voiceFiles[text];
  if(file){
    const audio=new Audio('voice/'+file+'.wav');voiceAudio=audio;
    audio.play().catch(e=>{if(voiceAudio!==audio)return;try{if(window.NativeVoice?.speak){window.NativeVoice.speak(text);status('Voz de Android solicitada. Revisá el volumen multimedia si no se escucha.');return;}}catch(_){}status('No se pudo reproducir la voz: '+e.message);});
    return;
  }
  if(window.NativeVoice?.speak){window.NativeVoice.speak(text);return;}
  status('No hay una voz disponible para este mensaje.');
}catch(e){status('Error de voz: '+e.message);}}
"""+s[b:]
js.write_text(s)
change(js,"$('arm').textContent=armed?'Pausar mirada':'Habilitar mirada'","$('arm').textContent=armed?'Pausar':'Mirada'")
change(js,"await import('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/vision_bundle.mjs')","await import('./vendor/vision_bundle.mjs')")
change(js,"FilesetResolver.forVisionTasks('https://cdn.jsdelivr.net/npm/@mediapipe/tasks-vision@0.10.14/wasm')","FilesetResolver.forVisionTasks(new URL('./vendor/wasm',location.href).href)")
change(js,"modelAssetPath:'https://storage.googleapis.com/mediapipe-models/face_landmarker/face_landmarker/float16/1/face_landmarker.task'","modelAssetPath:new URL('./vendor/face_landmarker.task',location.href).href")
change(js,"status('Calibración inicial lista. Abrí Ajustes y habilitá mirada para probar con un adulto.');","status('Calibración inicial lista. Pulsá Mirada para probar con un adulto.');")
change(js,"$('arm').onclick=()=>{if(!model)return;showPanel(false);armed=true;","$('arm').onclick=()=>{if(!model)return;if(armed){armed=false;dwell.reset();paint(null);status('Mirada pausada. Modo táctil.');refresh();return;}showPanel(false);armed=true;")
change(js,"$('settings').onclick=()=>{if(cal)return;showPanel(panel.hidden);};","$('settings').onclick=()=>{if(cal)return;showPanel(panel.hidden);};$('closePanel').onclick=()=>showPanel(false);$('quickVoice').onclick=$('testVoice').onclick=()=>{status('Prueba de voz. Revisá el volumen multimedia.');speak('Hola, soy Mi Voz');};")
# Give the board a stable viewport during calibration, and detect actual geometry changes.
change(js,"showPanel(false);cal={keys:","showPanel(false);requestAnimationFrame(()=>requestAnimationFrame(()=>{if(!running||cal)return;cal={keys:")
change(js,"guide();refresh();}\nfunction finishSample","guide();refresh();}));}\nfunction finishSample")
# Always show signal in the toolbar status when not calibrating/armed.
change(js,"$('signal').textContent=f?'Ojos detectados':'Sin señal fiable';","$('signal').textContent=f?'Ojos detectados':'Sin señal fiable';if(!cal&&!armed&&running&&t-lastSignalUpdate>800){lastSignalUpdate=t;status(f?'Ojos detectados. Pulsá Calibrar.':'Buscando ojos: mirá la cámara frontal con buena luz.');}")
change(js,"lastGood=0;\nconst dwell","lastGood=0,lastSignalUpdate=0;\nconst dwell")
# MIME explicit: Android's default asset mapping varies between WebView versions.
java=main/'java/ar/mivoz/app/MainActivity.java'
change(java,"if (isLocal(url)) return loader.shouldInterceptRequest(url);",'''if (isLocal(url)) {
                    String p = url.getPath();
                    if (p != null && p.startsWith("/assets/www/") && !p.contains("..")) {
                        String mime = p.endsWith(".mjs") || p.endsWith(".js") ? "application/javascript" :
                            p.endsWith(".wasm") ? "application/wasm" :
                            p.endsWith(".task") ? "application/octet-stream" :
                            p.endsWith(".wav") ? "audio/wav" : null;
                        if (mime != null) {
                            try { return new WebResourceResponse(mime, null, getAssets().open(p.substring("/assets/".length()))); }
                            catch (java.io.IOException e) { return new WebResourceResponse("text/plain", "UTF-8", 404, "Not Found", java.util.Collections.emptyMap(), new java.io.ByteArrayInputStream(new byte[0])); }
                        }
                    }
                    return loader.shouldInterceptRequest(url);
                }''')
# Remove the runtime CDN exception; all resources are bundled.
s=java.read_text()
a=s.index('                String host = url.getHost();')
b=s.index('                return new WebResourceResponse("text/plain"',a)
java.write_text(s[:a]+s[b:])
gradle=root/'android/app/build.gradle'
s=gradle.read_text()
import re
s=re.sub(r'versionCode\s+\d+','versionCode 2',s)
s=re.sub(r'versionName\s+["\'][^"\']+["\']','versionName "0.2"',s)
gradle.write_text(s)
print("Parche Mi Voz 0.2 aplicado")
