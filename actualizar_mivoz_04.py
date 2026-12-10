from pathlib import Path
import sys
w=Path(sys.argv[1])/'android/app/src/main/assets/www'
p=w/'app.js';s=p.read_text()
s=s.replace("model=candidate;status(","model=candidate;armed=true;dwell.reset();status(")
s=s.replace("Calibración inicial lista. Pulsá Mirada para probar con un adulto.","Mirada activa. Fijá la vista en una opción hasta completar el indicador.")
s=s.replace("if(r.fire){send(r.fire,'Mirada experimental');status('Selección experimental. Mirá PAUSA para volver a seleccionar.');}","if(r.fire){send(r.fire,'Mirada experimental');const tile=board.querySelector('[data-key=\"'+r.fire+'\"]');if(tile){tile.classList.add('confirmed');setTimeout(()=>tile.classList.remove('confirmed'),900);}status('Seleccionado: '+last+'. Mirá PAUSA para repetir.');}else if(t-lastSignalUpdate>350){lastSignalUpdate=t;status(!f?'Sin señal ocular':dwell.locked?'Mirá PAUSA para volver a seleccionar':key?'Mirada: '+(key==='rest'?'PAUSA':list().find(i=>i[0]===key)?.[2])+' · '+Math.round(r.progress*100)+'%':'Ojos detectados; objetivo incierto');}")
s=s.replace("if(t-lastGood>250&&armed)","if(t-lastGood>650&&armed)")
s=s.replace("candidate.separation<1.4","candidate.separation<1.4")
s=s.replace("if(cal)return;\n  stop();","if(cal)return;\n  stop();\n  status('Versión instalada: '+document.querySelector('header small').textContent.split('·').pop().trim()+'. Abriendo versiones de GitHub para comparar.');")
p.write_text(s)
p=w/'engine.js';s=p.read_text().replace("t-this.last>250","t-this.last>650")
# Brief uncertain frames do not reset a fixation; no selection is fired on an uncertain frame.
s=s.replace("if(!key||key==='rest'){this.key=null;return {progress:0,fire:null};}","if(!key){if(this.uncertain===undefined)this.uncertain=t;if(t-this.uncertain>180)this.key=null;else if(this.key)this.start+=Math.max(0,t-(this.previousValid??t));this.previousValid=t;return {progress:0,fire:null};}this.uncertain=undefined;this.previousValid=t;if(key==='rest'){this.key=null;return {progress:0,fire:null};}")
s=s.replace("this.release=null;}\n step","this.release=null;this.uncertain=undefined;this.previousValid=undefined;}\n step")
# Preserve conservative rejection; add no forced nearest-target selection.
p.write_text(s)
p=w/'style.css'
with p.open('a') as f:f.write("""
:root{color-scheme:dark;background:#080e1c;color:#f1f7ff;font-family:system-ui,sans-serif}
body{background:radial-gradient(ellipse at 50% 0,#173252 0,#080e1c 65%);height:100dvh}
header{background:#0b1527;border-bottom:1px solid #25435c;padding:10px 14px}header strong{font-size:1.65rem;letter-spacing:-.04em}header small{color:#78d9ed;letter-spacing:.12em}
main{height:calc(100dvh - 72px);min-height:0;padding:8px;gap:7px}
button,select{background:#13233b;color:#eef8ff;border:1px solid #35516b;border-radius:12px}
#status{color:#8de8f3;background:#102137;border-radius:10px;padding:6px 10px;height:3em;min-height:3em}
#panel{position:absolute;top:70px;left:8px;right:8px;z-index:8;background:#14243a;border:1px solid #3a607d;max-height:75dvh;box-shadow:0 12px 40px #000a}
.hint{color:#b9cde0}
#board{flex:1 1 0;min-height:0;gap:10px}
#board .tile{min-height:0;background:linear-gradient(150deg,#233c57,#101e32);border:2px solid #365772;color:#fff;border-radius:22px;box-shadow:inset 0 1px 0 #ffffff15;font-size:clamp(1.25rem,5vw,2rem)}
#board .tile.active{border-color:#3ff1e2;box-shadow:inset 0 0 22px #2be4df30}
#board .tile.confirmed{background:#12624e;border-color:#a1ffe0}
.tile .bar{background:#3ff1e2;height:10px}
.tile.cal-target{outline-color:#ffca6b}
.symbol{font-size:clamp(2rem,10vw,4.5rem)}
.rest{background:#0b1729;border-color:#8aa8c3;width:52px;height:52px}
footer{background:#101e32;border:1px solid #263f58;padding:8px}
#last{color:#e6faff;font-size:1.15rem}
.cal-row{min-height:44px;max-height:44px}
@media(max-height:500px){main{height:calc(100dvh - 54px)}.symbol{font-size:2rem}header{padding:4px 10px}#board .tile{font-size:1.1rem}}
""")
print('Mi Voz 0.4: interfaz y diagnóstico ocular')
