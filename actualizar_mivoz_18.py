from pathlib import Path
import sys, shutil
root=Path(sys.argv[1]); main=root/'android/app/src/main'; w=main/'assets/www'
shutil.copyfile('conversation_mode.js',w/'conversation_mode.js')
p=w/'index.html';s=p.read_text()
def rep(a,b):
 global s
 assert a in s,a
 s=s.replace(a,b,1)
rep('<script src="communication_pages.js"></script>','<script src="communication_pages.js"></script><script src="conversation_mode.js"></script>')
rep('<nav id="communicationNav"', '''<div id="conversationBar"><button id="conversationOpen">💬 Conversar</button><div id="conversationQuestion" aria-live="polite">Comunicación habitual</div><button id="conversationExit" hidden>Salir</button></div><nav id="communicationNav"''')
rep('<button id="closePanel">Cerrar ajustes</button>','''<button id="closePanel">Cerrar ajustes</button><fieldset id="conversationSettings"><legend>Conversación asistida · adulto</legend><p>La pregunta revisada se envía al servidor de IA. Solo la frase confirmada se envía al servicio de voz. El reconocimiento de Android puede usar Internet. No introduzcas nombres ni datos sensibles de la niña.</p><label>Servidor HTTPS <input id="convUrl" type="url" placeholder="https://servidor.example" autocomplete="off"></label><label>Token de acceso <input id="convToken" type="password" autocomplete="off"></label><label>Pregunta <textarea id="convInput" maxlength="500" rows="2" placeholder="¿Qué te gustaría hacer?"></textarea></label><button id="convDictate">🎙 Dictar pregunta</button><button id="convGenerate">Generar opciones (enviar texto)</button><small id="convInfo" role="status">Requiere servidor configurado y tablero de cuatro opciones. Los datos de acceso quedan en esta sesión.</small></fieldset>''')
p.write_text(s)
p=w/'app.js';s=p.read_text()
# Do not inject generated text as markup.
rep('b.innerHTML='+chr(96)+'<span class="symbol" aria-hidden="true">'+chr(36)+'{emoji}</span><span>'+chr(36)+'{label}</span><span class="bar"></span>'+chr(96)+';', 'b.innerHTML=\'<span class="symbol" aria-hidden="true"></span><span></span><span class="bar"></span>\';b.children[0].textContent=emoji;b.children[1].textContent=label;')
rep('function list(){const pages=currentPages();','function list(){const dynamic=conversation?.list();if(dynamic)return dynamic;const pages=currentPages();')
rep('function changePage(index,fromBlink=false){','function changePage(index,fromBlink=false){\n if(conversation?.list())return;')
rep('function send(key,origin){if(boardTraining)return;','function send(key,origin){if(boardTraining)return;if(conversation?.list()){selectConversation(key);return;}conversationSpeechEpoch=(conversationSpeechEpoch||0)+1;')
rep("function refresh(){","function refresh(){if(conversation?.list()){updateConversationNav();}")
rep("if(boardEye.engine!=='neural'&&$('blinkPages').checked", "if(!conversation?.list()&&boardEye.engine!=='neural'&&$('blinkPages').checked")
# Avoid session geometry changes while confirmation is active, and disarm on leaving settings.
rep("function startBoardTraining(){","function startBoardTraining(){\n if(conversation?.list())closeConversation();")
# Stop stale online speech whenever ordinary speech is requested.
rep("function speak(text){try{","function speak(text){try{\n conversationSpeechEpoch=(conversationSpeechEpoch||0)+1;")
# The original script invokes render and refresh before the appended setup; var is intentionally hoisted.
s+="""
var conversation=new MiVozConversation.Conversation(),conversationSpeechEpoch=0,conversationRequestEpoch=0;
var convPending=new Map(),convRequestId=0,convBlob=null;
globalThis.MiVozConversationResult=(id,raw)=>{
 const pending=convPending.get(id);if(!pending)return;
 convPending.delete(id);clearTimeout(pending.timer);
 try{const result=JSON.parse(raw);if(result.error)throw Error(result.error);pending.resolve(result);}
 catch(e){pending.reject(e);}
};
globalThis.MiVozQuestionDictated=text=>{if(typeof text==='string'&&text.length<501)$('convInput').value=text;$('convInfo').textContent=text?'Revisá el texto antes de enviarlo. Si se apagó la cámara, activala al volver al tablero.':'No se recibió dictado. Podés escribir la pregunta.';};
function convRequest(path,body){
 return new Promise((resolve,reject)=>{
  const url=$('convUrl').value.trim().replace(/\\/$/,''),token=$('convToken').value;
  if(!/^https:\\/\\//i.test(url)||token.length<32||!window.NativeVoice?.conversationRequest){reject(Error('Configurá servidor HTTPS y token.'));return;}
  const id=++convRequestId;
  const timer=setTimeout(()=>{convPending.delete(id);reject(Error('Tiempo de espera agotado'));},30000);
  convPending.set(id,{resolve,reject,timer});
  try{window.NativeVoice.conversationRequest(id,url,token,path,JSON.stringify(body));}
  catch(e){clearTimeout(timer);convPending.delete(id);reject(e);}
 });
}
function updateConversationNav(){
 const active=!!conversation?.list();
 $('conversationExit').hidden=!active;
 for(const id of ['pagePrev','pageNext','pageSelect'])$(id).disabled=active||!!cal||!!boardTraining;
 $('conversationQuestion').textContent=active?(conversation.phase==='confirm'?'Confirmá: '+conversation.chosen:conversation.question):'Comunicación habitual';
}
function resetConversationSelection(){
 dwell.reset();if(boardHold)boardHold.reset();if(boardStable)boardStable.reset();
 paint(null);hideCursor();smoothed=null;pageAwaitNeutral=!!boardEye;
}
function redrawConversation(){
 resetConversationSelection();render();refresh();updateConversationNav();
}
function closeConversation(){
 conversationRequestEpoch++;conversationSpeechEpoch++;
 conversation.close();redrawConversation();
}
async function naturalSpeak(text){
 const epoch=++conversationSpeechEpoch;
 if(voiceAudio){voiceAudio.pause();voiceAudio=null;}
 if(convBlob){URL.revokeObjectURL(convBlob);convBlob=null;}
 try{
  const result=await convRequest('/v1/speech',{text});
  if(epoch!==conversationSpeechEpoch||last!==text||document.hidden)return;
  if(typeof result.audio!=='string'||result.audio.length>1000000)throw Error('Audio inválido');
  const str=atob(result.audio),bytes=new Uint8Array(str.length);
  for(let i=0;i<str.length;i++)bytes[i]=str.charCodeAt(i);
  if(voiceAudio){voiceAudio.pause();voiceAudio=null;}
  if(convBlob)URL.revokeObjectURL(convBlob);
  convBlob=URL.createObjectURL(new Blob([bytes],{type:'audio/mpeg'}));
  const audio=new Audio(convBlob);voiceAudio=audio;
  audio.onended=()=>{if(voiceAudio===audio){URL.revokeObjectURL(convBlob);convBlob=null;voiceAudio=null;}};
  await audio.play();
 }catch(e){
  if(epoch===conversationSpeechEpoch&&last===text&&!document.hidden){
   status('Voz en línea no disponible · usando voz local.');speak(text);
  }
 }
}
function selectConversation(key){
 const result=conversation.select(key);
 if(result.action==='none')return;
 if(result.action==='speak'){
  armed=false;redrawConversation();
  last=result.text;$('last').textContent=last;status('Mensaje confirmado');naturalSpeak(last);return;
 }
 if(result.action==='other'||result.action==='close'){closeConversation();status('Volviste al tablero habitual.');return;}
 redrawConversation();
 status(result.action==='confirm'?'Confirmá la frase elegida. Mirá PAUSA antes de elegir.':'Elegí otra opción. Mirá PAUSA.');
}
$('conversationOpen').onclick=()=>{
 if(boardTraining||cal||EyeLab.isOpen())return;
 closeConversation();showPanel(true);
 $('conversationSettings').scrollIntoView({block:'nearest'});
};
$('conversationExit').onclick=()=>{closeConversation();status('Comunicación habitual.');};
$('closePanel').addEventListener('click',()=>{conversationRequestEpoch++;});
$('stop').addEventListener('click',()=>{conversationRequestEpoch++;conversationSpeechEpoch++;if(voiceAudio){voiceAudio.pause();voiceAudio=null;}if(convBlob){URL.revokeObjectURL(convBlob);convBlob=null;}if(conversation.list())closeConversation();});
$('convDictate').onclick=()=>{
 if(!window.NativeVoice?.dictateConversation){$('convInfo').textContent='Escribí la pregunta.';return;}
 armed=false;resetConversationSelection();refresh();
 window.NativeVoice.dictateConversation();
};
$('convGenerate').onclick=async()=>{
 if(boardTraining||cal||EyeLab.isOpen())return;
 if($('layout').value!=='4'){$('convInfo').textContent='Elegí cuatro opciones y recalibrá antes de usar el modo conversación.';return;}
 const question=MiVozConversation.clean($('convInput').value,500);
 if(!question){$('convInfo').textContent='Escribí o dictá una pregunta válida.';return;}
 const epoch=++conversationRequestEpoch;
 $('convGenerate').disabled=true;$('convInfo').textContent='Generando alternativas…';
 armed=false;resetConversationSelection();refresh();
 try{
  const data=await convRequest('/v1/options',{question});
  if(epoch!==conversationRequestEpoch||document.hidden||panel.hidden||$('layout').value!=='4')return;
  if(!conversation.begin(question,data))throw Error('Opciones no válidas');
  $('convInput').value='';showPanel(false);redrawConversation();
  $('convInfo').textContent='Opciones listas.';
  status('Elegí una respuesta. Para usar la mirada, pulsá Mirada.');
 }catch(e){$('convInfo').textContent='No disponible: '+e.message+'. El tablero local sigue disponible.';}
 finally{$('convGenerate').disabled=false;}
};
$('quickHelp').addEventListener('click',()=>{conversationSpeechEpoch++;if(conversation.list())closeConversation();});
$('layout').addEventListener('change',()=>{if(conversation.list())closeConversation();});
$('clear').addEventListener('click',()=>{conversationSpeechEpoch++;});
document.addEventListener('visibilitychange',()=>{if(document.hidden){conversationRequestEpoch++;conversationSpeechEpoch++;if(voiceAudio){voiceAudio.pause();voiceAudio=null;}if(convBlob){URL.revokeObjectURL(convBlob);convBlob=null;}if(conversation.list())closeConversation();}});
updateConversationNav();
"""
p.write_text(s)
p=w/'style.css'
with p.open('a') as f:f.write("""
#conversationBar{display:flex;align-items:center;gap:6px;flex-shrink:0;height:38px;min-height:38px}
#conversationBar button{font-size:.75rem;padding:4px 6px;min-height:32px}
#conversationQuestion{flex:1;min-width:0;font-size:.72rem;line-height:1.15;overflow:auto;max-height:36px;color:#b9e8e4}
#conversationExit[hidden]{display:none!important}
#conversationSettings{padding:8px;border:1px solid #567d91;border-radius:8px;min-width:0;display:grid;gap:7px}
#conversationSettings label{display:grid;gap:3px;font-size:.8rem}
#conversationSettings input,#conversationSettings textarea{width:100%;box-sizing:border-box;color:#e6f9ff;background:#16283d;border:1px solid #547a90;border-radius:5px;padding:6px;font-size:1rem}
#conversationSettings p,#conversationSettings small{font-size:.75rem;color:#bdd6de}
#board .tile[data-key^=conv_] span:nth-child(2){font-size:clamp(.9rem,3.4vw,1.35rem);white-space:normal}
""")
# Native HTTPS bridge bypasses WebView network restrictions without exposing provider keys.
p=main/'java/ar/mivoz/app/MainActivity.java';s=p.read_text()
rep('    private static final int GAZE_MODEL_CODE = 31;','    private static final int GAZE_MODEL_CODE = 31;\n    private static final int CONVERSATION_DICTATE_CODE = 32;\n    private final java.util.concurrent.atomic.AtomicBoolean conversationBusy = new java.util.concurrent.atomic.AtomicBoolean(false);')
rep('            @JavascriptInterface public void speak(String message) {','''            @JavascriptInterface public void dictateConversation() {
                runOnUiThread(() -> {
                    try {
                        android.content.Intent intent = new android.content.Intent(android.speech.RecognizerIntent.ACTION_RECOGNIZE_SPEECH);
                        intent.putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE_MODEL, android.speech.RecognizerIntent.LANGUAGE_MODEL_FREE_FORM);
                        intent.putExtra(android.speech.RecognizerIntent.EXTRA_LANGUAGE, "es-AR");
                        intent.putExtra(android.speech.RecognizerIntent.EXTRA_MAX_RESULTS, 1);
                        intent.putExtra(android.speech.RecognizerIntent.EXTRA_PROMPT, "Dictá una pregunta");
                        startActivityForResult(intent, CONVERSATION_DICTATE_CODE);
                    } catch (Exception e) { if (web != null) web.evaluateJavascript("window.MiVozQuestionDictated('')", null); }
                });
            }
            @JavascriptInterface public void conversationRequest(int id, String base, String token, String path, String body) {
                if (id < 1 || base == null || base.length() > 240 || token == null || token.length() < 32 || token.length() > 200 ||
                    body == null || body.length() > 2048 || !("/v1/options".equals(path) || "/v1/speech".equals(path))) {
                    deliverConversation(id, "{\\"error\\":\\"Configuración inválida\\"}"); return;
                }
                if (!conversationBusy.compareAndSet(false, true)) { deliverConversation(id, "{\\"error\\":\\"Solicitud en curso\\"}"); return; }
                new Thread(() -> {
                    javax.net.ssl.HttpsURLConnection conn = null;
                    String result = "{\\"error\\":\\"Servidor no disponible\\"}";
                    try {
                        java.net.URI uri = new java.net.URI(base);
                        if (!"https".equalsIgnoreCase(uri.getScheme()) || uri.getHost() == null || uri.getUserInfo() != null ||
                            uri.getQuery() != null || uri.getFragment() != null ||
                            !(uri.getPath().isEmpty() || "/".equals(uri.getPath()))) throw new java.io.IOException("Invalid server");
                        java.net.URL url = new java.net.URL("https", uri.getHost(), uri.getPort(), path);
                        conn = (javax.net.ssl.HttpsURLConnection) url.openConnection();
                        conn.setInstanceFollowRedirects(false);
                        conn.setConnectTimeout(8000); conn.setReadTimeout(24000);
                        conn.setRequestMethod("POST"); conn.setDoOutput(true);
                        conn.setRequestProperty("Authorization", "Bearer " + token);
                        conn.setRequestProperty("Content-Type", "application/json; charset=utf-8");
                        byte[] payload = body.getBytes(java.nio.charset.StandardCharsets.UTF_8);
                        conn.setFixedLengthStreamingMode(payload.length);
                        try (java.io.OutputStream out = conn.getOutputStream()) { out.write(payload); }
                        if (conn.getResponseCode() != 200) throw new java.io.IOException("Request failed");
                        try (java.io.InputStream in = conn.getInputStream(); java.io.ByteArrayOutputStream out = new java.io.ByteArrayOutputStream()) {
                            byte[] buffer = new byte[8192]; int n;
                            while ((n = in.read(buffer)) != -1) {
                                if (out.size() + n > 1000000) throw new java.io.IOException("Response too large");
                                out.write(buffer,0,n);
                            }
                            result = new String(out.toByteArray(), java.nio.charset.StandardCharsets.UTF_8);
                        }
                    } catch (Exception e) { /* Never log credentials, text or audio. */ }
                    finally { if (conn != null) conn.disconnect(); conversationBusy.set(false); }
                    deliverConversation(id,result);
                }).start();
            }
            @JavascriptInterface public void speak(String message) {''')
rep('    @Override protected void onActivityResult(int requestCode, int resultCode, android.content.Intent data) {','''    private void deliverConversation(int id, String result) {
        runOnUiThread(() -> {
            if (web != null && !isDestroyed()) web.evaluateJavascript("window.MiVozConversationResult(" + id + "," + org.json.JSONObject.quote(result) + ")", null);
        });
    }
    @Override protected void onActivityResult(int requestCode, int resultCode, android.content.Intent data) {''')
rep('        if (requestCode != GAZE_MODEL_CODE) return;','''        if (requestCode == CONVERSATION_DICTATE_CODE) {
            String text = "";
            if (resultCode == RESULT_OK && data != null) {
                java.util.ArrayList<String> matches = data.getStringArrayListExtra(android.speech.RecognizerIntent.EXTRA_RESULTS);
                if (matches != null && !matches.isEmpty() && matches.get(0).length() <= 500) text = matches.get(0);
            }
            if (web != null) web.evaluateJavascript("window.MiVozQuestionDictated(" + org.json.JSONObject.quote(text) + ")", null);
            return;
        }
        if (requestCode != GAZE_MODEL_CODE) return;''')
p.write_text(s)
(root/'tests/conversation_mode.test.cjs').write_text("""
const assert=require('node:assert/strict');
const {Conversation,normalize}=require('../android/app/src/main/assets/www/conversation_mode.js');
const c=new Conversation();
assert(c.begin('¿Qué te gustaría?',{options:['Música','Un cuento']}));
assert.equal(c.select('conv_say').action,'none');
assert.equal(c.select('conv_a').action,'confirm');
assert.equal(c.select('conv_change').action,'choose');
assert.equal(c.select('conv_b').action,'confirm');
assert.deepEqual(c.select('conv_say'),{action:'speak',text:'Un cuento'});
assert.equal(c.select('conv_say').action,'none');
assert(c.begin('¿Sí?',{options:['Sí','No']}));
assert.equal(c.select('conv_decline').action,'confirm');
assert.equal(c.select('conv_cancel').action,'close');
assert.equal(normalize({options:['Sí','Sí']}),null);
assert.equal(normalize({options:['','No']}),null);
assert.equal(normalize({options:['a'.repeat(81),'No']}),null);
assert(c.begin('Pregunta',{options:['<img src=x>','No']}));
assert.equal(c.list()[0][2],'<img src=x>'); // rendered as textContent, not HTML
console.log('OK: confirmación explícita y opciones no confiables como texto');
""")
print('Mi Voz 0.18: conversación asistida con puente HTTPS y dictado opcional')
