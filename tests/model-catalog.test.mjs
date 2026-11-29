import test from "node:test";
import assert from "node:assert/strict";
import {entries} from "../site/fact-check/model-catalog.mjs";
test("all curated access categories and named modality groups exist",()=>{
 assert.ok(entries.length>=80);
 for(const type of ["consumer","api","weights","runtime"])assert.ok(entries.some(x=>x.access===type));
 for(const term of ["DeepSeek","Qwen","GLM","Kimi","Llama","Gemma","gpt-oss","Mistral","Phi","Hunyuan","MiniMax","Step","MiMo","Nemotron","Granite","Command A","Ling","Inkling","Liquid AI","Yi","StarCoder2","FLUX","Stable Diffusion","Wan","LTX","Kandinsky","Whisper","Chatterbox","ACE-Step","TRELLIS","Hunyuan3D","Ollama","ComfyUI","Forge Neo"]){
  assert.ok(entries.some(x=>x.name.includes(term)),term);
 }
 for(const x of entries){assert.match(x.source,/^https:\/\//);assert.match(x.verification,/not fully verified/);assert.ok(!x.name.includes("Cloudflare"));}
 assert.ok(entries.filter(x=>x.execution==="existing-text-adapter").every(x=>x.name==="OpenRouter"));
});
test("catalog preserves access distinction and does not auto-enable weights or consumer plans",()=>{
 assert.ok(entries.filter(x=>x.access==="consumer").every(x=>x.execution==="external-interface"));
 assert.ok(entries.filter(x=>x.access==="weights").every(x=>x.execution==="local-runner-required"));
 assert.ok(entries.some(x=>x.modality==="3D"));
});
