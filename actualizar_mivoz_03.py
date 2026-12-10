from pathlib import Path
import sys, re

root=Path(sys.argv[1])
main=root/'android/app/src/main'
www=main/'assets/www'
def replace(p,old,new):
    s=p.read_text()
    if old not in s: raise RuntimeError(f'No se encontró {old[:80]} en {p}')
    p.write_text(s.replace(old,new,1))

version=sys.argv[2]
code=int(sys.argv[3])
if not re.fullmatch(r'\d+\.\d+(?:\.\d+)?',version) or code<3: raise ValueError('Versión inválida')
html=www/'index.html'
replace(html,'· 0.2','· '+version)
replace(html,'<button id="testVoice">Probar voz</button>','<button id="testVoice">Probar voz</button><button id="updates">Buscar actualizaciones</button>')
replace(html,'<p class="hint">','<p class="hint">Versión '+version+' instalada. Las actualizaciones se descargan desde GitHub con tu cuenta autorizada. Android te pedirá confirmar la instalación.</p><p class="hint">')
js=www/'app.js'
with js.open('a') as f:
    f.write("""
$('updates').onclick=()=>{
  if(cal)return;
  stop();
  if(window.NativeVoice?.openUpdates)window.NativeVoice.openUpdates();
  else status('Abrí la página de versiones de Mi Voz en GitHub.');
};
// Guardar preferencias; la calibración ocular debe repetirse si cambia la posición.
try{
  const p=JSON.parse(localStorage.getItem('mivoz.preferences')||'{}');
  if(['2','4'].includes(p.layout))$('layout').value=p.layout;
  if(['1000','1500','2000','3000'].includes(p.duration))$('duration').value=p.duration;
  const save=()=>{try{localStorage.setItem('mivoz.preferences',JSON.stringify({layout:$('layout').value,duration:$('duration').value}));}catch(_){}};
  $('layout').addEventListener('change',save);
  $('duration').addEventListener('change',save);
  render();refresh();
}catch(_){}
""")
java=main/'java/ar/mivoz/app/MainActivity.java'
replace(java,'            @JavascriptInterface public void speak(String message) {','''            @JavascriptInterface public void openUpdates() {
                runOnUiThread(() -> {
                    try {
                        android.content.Intent intent = new android.content.Intent(android.content.Intent.ACTION_VIEW,
                            Uri.parse("https://github.com/diosemdam-afk/MiVoz/releases/latest"));
                        intent.addCategory(android.content.Intent.CATEGORY_BROWSABLE);
                        startActivity(intent);
                    } catch (android.content.ActivityNotFoundException e) {
                        Toast.makeText(MainActivity.this, "Abrí GitHub en el navegador para buscar actualizaciones.", Toast.LENGTH_LONG).show();
                    }
                });
            }
            @JavascriptInterface public void speak(String message) {''')
gradle=root/'android/app/build.gradle'
s=gradle.read_text()
s=re.sub(r'versionCode\s+\d+',f'versionCode {code}',s)
s=re.sub(r'versionName\s+["\'][^"\']+["\']',f'versionName "{version}"',s)
gradle.write_text(s)
print('Mi Voz',version,'preparada')
