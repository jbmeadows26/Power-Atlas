import {entries} from "./model-catalog.mjs";
import {API,eligible} from "./engine.mjs";
const $=id=>document.getElementById(id);
const text=(tag,value,cls)=>{const e=document.createElement(tag);e.textContent=String(value??"Unknown");if(cls)e.className=cls;return e;};
const types={consumer:"Consumer / hosted interface",api:"Developer API or coding tier",weights:"Downloadable weights",runtime:"Runtime / tool"};
const statuses={"external-interface":"Open provider interface","local-runner-required":"Local runtime required","external-runtime":"External runtime","existing-text-adapter":"Text adapter implemented; live access unverified","adapter-pending":"Adapter pending"};
let live=[],liveAt=null,liveStatus="not-retrieved";
function render(){
 const search=$("filter").value.toLowerCase().trim(),access=$("access").value,modality=$("modality").value;
 const matched=entries.filter(x=>(!access||x.access===access)&&(!modality||x.modality===modality)&&JSON.stringify(x).toLowerCase().includes(search));
 $("count").textContent=matched.length+" of "+entries.length+" curated entries";
 $("library").replaceChildren();
 for(const row of matched){
  const a=document.createElement("article"), link=text("a","Provider / model discovery");
  link.href=row.source;link.target="_blank";link.rel="noopener noreferrer";
  a.append(text("h3",row.name),text("p",row.developer+" · "+types[row.access]+" · "+row.modality,"note"),text("p",row.variants),text("p",statuses[row.execution],"note"),text("p",row.notes),text("p",row.verification,"note"),link);
  $("library").append(a);
 }
}
for(const m of [...new Set(entries.map(x=>x.modality))].sort()){const o=text("option",m);o.value=m;$("modality").append(o);}
for(const id of ["filter","access","modality"])$(id).addEventListener(id==="filter"?"input":"change",render);
const zero=x=>(typeof x==="string"&&x.trim()!==""||typeof x==="number")&&Number.isFinite(Number(x))&&Number(x)===0;
$("refresh").addEventListener("click",async()=>{
 $("refresh").disabled=true;$("live-status").textContent="Checking current advertised prices…";
 const ctl=new AbortController(),timer=setTimeout(()=>ctl.abort(),20000);
 try{
  const response=await fetch(API+"/models",{credentials:"omit",redirect:"error",referrerPolicy:"no-referrer",cache:"no-store",signal:ctl.signal});
  if(!response.ok)throw Error("HTTP "+response.status);
  const reader=response.body.getReader(),chunks=[];let n=0;
  try{while(true){const {done,value}=await reader.read();if(done)break;n+=value.length;if(n>2_000_000)throw Error("Catalog size limit");chunks.push(value);}}finally{await reader.cancel().catch(()=>{});}
  const bytes=new Uint8Array(n);let at=0;for(const chunk of chunks){bytes.set(chunk,at);at+=chunk.length;}
  const raw=JSON.parse(new TextDecoder().decode(bytes));
  if(!Array.isArray(raw.data))throw Error("Invalid catalog");
  live=raw.data.filter(r=>typeof r.id==="string"&&r.id.endsWith(":free")&&r.pricing&&zero(r.pricing.prompt)&&zero(r.pricing.completion)&&Object.values(r.pricing).every(v=>v==null||zero(v))).map(r=>({id:r.id,name:r.name||r.id,context:r.context_length??null,input:r.architecture?.input_modalities??[],output:r.architecture?.output_modalities??[],pricing:r.pricing,textCandidate:eligible(r)}));
  liveAt=new Date().toISOString();liveStatus="retrieved";
  $("live-status").textContent=live.length+" advertised free entries; "+live.filter(x=>x.textCandidate).length+" text-compatible candidates. No inference tested. "+liveAt;
  $("live").replaceChildren();
  for(const m of live){const item=document.createElement("article");item.append(text("h3",m.name),text("p",m.id+" · "+m.input.join(", ")+" → "+m.output.join(", "),"note"),text("p",m.textCandidate?"Selectable via fresh discovery in Fact Check":"Catalog only — modality adapter pending"),text("p","Context: "+(m.context??"Unknown"),"note"));$("live").append(item);}
 }catch{live=[];liveAt=null;liveStatus="unavailable";$("live").replaceChildren();$("live-status").textContent="Live catalog unavailable; no cached model is treated as active.";}
 finally{clearTimeout(timer);$("refresh").disabled=false;}
});
$("download").addEventListener("click",()=>{const a=document.createElement("a");const url=URL.createObjectURL(new Blob([JSON.stringify({schema:"ea.model-catalog.v1",curated:entries,liveStatus,liveAt,live},null,2)],{type:"application/json"}));a.href=url;a.download="free-model-gateway-catalog.json";a.click();setTimeout(()=>URL.revokeObjectURL(url),1000);});
render();
