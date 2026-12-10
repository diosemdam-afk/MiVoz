(function(root){
'use strict';
const colors=['#dceeff','#ffe0eb','#fff0c2','#e1ddff'];
const raw=[
 ['Inicio',[['water','💧','Agua','Quiero agua'],['hug','❤️','Abrazo','Quiero un abrazo'],['play','🧸','Jugar','Quiero jugar'],['resting','🌙','Descansar','Quiero descansar']]],
 ['Comunicación',[['yes','✅','Sí','Sí'],['no','✋','No','No'],['stopplease','🛑','Pará','Por favor, pará'],['help','🆘','Ayuda','Necesito ayuda']]],
 ['Baño',[['toilet','🚽','Baño','Necesito ir al baño'],['pee','💧','Pis','Necesito hacer pis'],['poo','🧻','Caca','Necesito hacer caca'],['change','👕','Cambiarme','Necesito que me cambien']]],
 ['Higiene',[['hands','🧼','Manos','Quiero lavarme las manos'],['teeth','🪥','Dientes','Quiero lavarme los dientes'],['shower','🚿','Bañarme','Quiero bañarme'],['clean','🧻','Limpiarme','Necesito que me limpien']]],
 ['Comer y beber',[['hungry','🍽️','Hambre','Tengo hambre'],['thirst','🥤','Sed','Tengo sed'],['morefood','➕','Más','Quiero un poco más'],['enough','✋','Suficiente','No quiero más']]],
 ['Seguridad',[['unsafe','⚠️','No estoy bien','No me siento segura'],['come','🙋','Vení','Por favor, vení'],['donttouch','✋','No me toques','No quiero que me toques'],['scared','😟','Miedo','Tengo miedo']]],
 ['Salud',[['pain','🤕','Dolor','Me duele algo'],['breath','🫁','Respirar','Me cuesta respirar'],['nausea','🤢','Náuseas','Tengo ganas de vomitar'],['dizzy','😵','Mareo','Estoy mareada']]],
 ['Dónde me duele',[['headpain','🤕','Cabeza','Me duele la cabeza'],['bellypain','🫄','Panza','Me duele la panza'],['mouthpain','👄','Boca','Me duele la boca'],['bodypain','🦵','Cuerpo','Me duele el cuerpo']]],
 ['Comodidad',[['cold','🥶','Frío','Tengo frío'],['hot','🥵','Calor','Tengo calor'],['position','🪑','Posición','Quiero cambiar de posición'],['sleep','😴','Sueño','Tengo sueño']]],
 ['Sensaciones',[['noise','🔇','Ruido','Me molesta el ruido'],['light','💡','Luz','Me molesta la luz'],['itch','🖐️','Picazón','Tengo picazón'],['uncomfortable','😣','Molestia','Estoy incómoda']]],
 ['Personas',[['mom','👩','Mamá','Quiero estar con mamá'],['dad','👨','Papá','Quiero estar con papá'],['family','🏠','Familia','Quiero estar con mi familia'],['alone','🌿','Espacio','Quiero un poco de espacio']]],
 ['Emociones',[['happy','😊','Feliz','Estoy feliz'],['sad','😢','Triste','Estoy triste'],['angry','😠','Enojada','Estoy enojada'],['love','❤️','Te quiero','Te quiero mucho']]],
 ['Actividades',[['music','🎵','Música','Quiero escuchar música'],['story','📖','Cuento','Quiero escuchar un cuento'],['outside','🌳','Salir','Quiero salir'],['video','📺','Video','Quiero mirar un video']]],
 ['Entretenimiento · Música',[['song','🎶','Canción','Quiero escuchar una canción'],['another_song','⏭️','Otra canción','Quiero escuchar otra canción'],['sing','🎤','Cantar','Quiero que cantemos'],['dance','💃','Bailar','Quiero bailar']]],
 ['Entretenimiento · Video',[['cartoons','📺','Dibujitos','Quiero mirar dibujitos'],['movie','🎬','Película','Quiero mirar una película'],['another_video','⏭️','Otro video','Quiero mirar otro video'],['pause_video','⏸️','Pausar','Quiero pausar el video']]],
 ['Entretenimiento · Aire libre',[['park','🌳','Parque','Quiero ir al parque'],['walk','🚶','Pasear','Quiero salir a pasear'],['garden','🌷','Jardín','Quiero estar en el jardín'],['animals','🐶','Animales','Quiero ver animales']]],
 ['Entretenimiento · Juegos',[['toys','🧸','Juguetes','Quiero jugar con mis juguetes'],['paint','🎨','Pintar','Quiero pintar'],['bubbles','🫧','Burbujas','Quiero jugar con burbujas'],['book','📚','Libro','Quiero mirar un libro']]],
 ['Preferencias',[['again','🔁','Otra vez','Quiero hacerlo otra vez'],['different','🔄','Otra cosa','Quiero otra cosa'],['like','👍','Me gusta','Me gusta'],['dislike','👎','No me gusta','No me gusta']]],
 ['Decisiones',[['wait','⏳','Esperá','Necesito más tiempo'],['unknown','❓','No sé','No sé'],['notunderstood','💬','No entendí','No entendí'],['mistake','↩️','Me equivoqué','Me equivoqué, quiero elegir de nuevo']]]
];
const catalog=raw.map(([name,items])=>({name,items:items.map((a,i)=>[...a,colors[i]])}));
function pages(size){size=Number(size)===2?2:4;const ordered=size===2?[catalog[1],catalog[0],...catalog.slice(2)]:catalog;return ordered.flatMap(c=>Array.from({length:c.items.length/size},(_,i)=>({name:c.name+(size===2?' '+(i+1)+'/2':''),items:c.items.slice(i*size,(i+1)*size)})));}
const phrases=Object.fromEntries(catalog.flatMap(c=>c.items.map(i=>[i[0],i[3]])));
function ear(p,w,h){
 if(!p||p.length<388||!w||!h)return null;
 const d=(a,b)=>Math.hypot((p[a].x-p[b].x)*w,(p[a].y-p[b].y)*h);
 const ratio=(a,b,c,e,f,g)=>{const width=d(a,b);return width>3?(d(c,e)+d(f,g))/(2*width):NaN;};
 const a=ratio(33,133,160,144,158,153),b=ratio(362,263,385,380,387,373);
 return Number.isFinite(a)&&Number.isFinite(b)?[a,b]:null;
}
class Blink{
 constructor(){this.reset();}
 reset(){this.samples=[];this.base=null;this.openSince=null;this.closedAt=null;this.last=null;this.cool=-Infinity;this.reopening=null;this.qualified=false;this.midSince=null;}
 step(eyes,t,enabled=true){
  if(!enabled||!eyes||eyes.length!==2||!eyes.every(Number.isFinite)||!Number.isFinite(t)){
   this.reset();return {fire:false,block:true,ready:false};
  }
  if(this.last!==null&&(t-this.last>180||t<this.last)){this.reset();}
  this.last=t;
  if(!this.base){
   if(eyes.every(v=>v>=.14&&v<=.55))this.samples.push(eyes);
   else this.samples=[];
   if(this.samples.length>=12){
    this.base=[0,1].map(i=>this.samples.map(e=>e[i]).sort((a,b)=>a-b)[Math.floor(this.samples.length/2)]);
    this.openSince=t;
   }
   return {fire:false,block:true,ready:!!this.base};
  }
  const closed=eyes.every((v,i)=>v<this.base[i]*.52);
  const open=eyes.every((v,i)=>v>this.base[i]*.78);
  if(closed){
   this.midSince=null;
   if(this.closedAt===null){this.qualified=this.openSince!==null&&t-this.openSince>=300&&t>=this.cool;this.closedAt=t;}
   this.openSince=null;this.reopening=null;
   if(t-this.closedAt>1800)this.qualified=false;
   return {fire:false,block:true,ready:true};
  }
  if(!open){if(this.midSince===null)this.midSince=t;if(t-this.midSince>200){this.qualified=false;this.openSince=null;this.closedAt=null;this.reopening=null;}return {fire:false,block:true,ready:true};}
  this.midSince=null;
  if(this.closedAt!==null){
   const elapsed=t-this.closedAt;this.qualified=this.qualified&&elapsed>=700&&elapsed<=1800;
   this.closedAt=null;this.reopening=t;this.openSince=t;
  }
  if(this.openSince===null)this.openSince=t;
  if(this.reopening!==null){
   if(t-this.reopening<200)return {fire:false,block:true,ready:true};
   this.reopening=null;
   if(this.qualified){this.qualified=false;this.cool=t+1800;return {fire:true,block:true,ready:true};}
   this.qualified=false;
  }
  return {fire:false,block:t<this.cool,ready:true};
 }
}
const api={catalog,pages,phrases,ear,Blink};if(typeof module!=='undefined')module.exports=api;else root.MiVozPages=api;
})(globalThis);