(function(root){
'use strict';
const clean=(v,max)=>typeof v==='string'&&v.trim().length>0&&v.trim().length<=max&&!/[\x00-\x1f]/.test(v)?v.trim():null;
const colors=['#dceeff','#ffe0eb','#fff0c2','#e1ddff'];
function normalize(data){
 if(!Array.isArray(data?.options)||data.options.length!==2)return null;
 const values=data.options.map(x=>clean(x,80));
 if(values.some(x=>!x)||values[0].toLocaleLowerCase()===values[1].toLocaleLowerCase())return null;
 return values;
}
function tiles(values){return [
 ['conv_a','💬',values[0],values[0],colors[0]],
 ['conv_b','💬',values[1],values[1],colors[1]],
 ['conv_decline','✋','No quiero responder','No quiero responder.',colors[2]],
 ['conv_other','↩️','Otra respuesta','',colors[3]]
];}
function confirmTiles(text){return [
 ['conv_say','✅','Decir: '+text,text,colors[0]],
 ['conv_change','↩️','Elegir otra','',colors[1]],
 ['conv_cancel','🛑','No decir','',colors[2]],
 ['conv_exit','🏠','Volver al tablero','',colors[3]]
];}
class Conversation{
 constructor(){this.close();}
 close(){this.phase='idle';this.question='';this.options=[];this.chosen=null;}
 begin(question,data){
  const q=clean(question,500),opts=normalize(data);
  if(!q||!opts)return false;
  this.question=q;this.options=tiles(opts);this.phase='choose';this.chosen=null;return true;
 }
 list(){return this.phase==='choose'?this.options:this.phase==='confirm'?confirmTiles(this.chosen):null;}
 select(key){
  if(this.phase==='choose'){
   if(key==='conv_other'){this.close();return {action:'other'};}
   const item=this.options.find(i=>i[0]===key);
   if(!item)return {action:'none'};
   this.chosen=item[3];this.phase='confirm';return {action:'confirm'};
  }
  if(this.phase==='confirm'){
   if(key==='conv_change'){this.phase='choose';this.chosen=null;return {action:'choose'};}
   if(key==='conv_say'){const text=this.chosen;this.close();return {action:'speak',text};}
   if(key==='conv_cancel'||key==='conv_exit'){this.close();return {action:'close'};}
  }
  return {action:'none'};
 }
}
const api={Conversation,normalize,clean};
if(typeof module!=='undefined')module.exports=api;else root.MiVozConversation=api;
})(globalThis);