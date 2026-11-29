import postgres from 'npm:postgres@3.4.7';
import { createHandler } from './handler.mjs';
let sql: ReturnType<typeof postgres> | undefined;
const fallbackCommit='d67ed973f13fe16b899d78765cc9394cf2590cd6';
const fallback:Record<string,{sha256:string,observedAt:string}>={
 'financial-markets':{sha256:'f1bb0253e6f136dc314b9f95e149cd15660d3ccb84d35f8def69a876d9d89bb0',observedAt:'2026-11-28T21:01:11Z'},
 'physical-early-warning':{sha256:'f8c4fee590f9844c82e79057ae60acd5be31c0b29a019b176304cc2c81e2bd73',observedAt:'2026-11-28T20:32:09Z'},
 'product-inventory-context':{sha256:'feb676f1be9293e6676c4ccf95124cc4e4ed5aabfe71194bfab87abe02936f4d',observedAt:'2026-11-29T07:09:47Z'}
};
const readPrimary=async (artifact: string) => {
 const url = Deno.env.get('EA_PUBLIC_INTEL_READER_URL');
 if (!url) throw new Error('Reader secret unavailable');
 const parsed = new URL(url);
 const user = decodeURIComponent(parsed.username);
 if (!((parsed.hostname === 'db.wsykmzqhxqrbhezyqcur.supabase.co' && user === 'ea_snapshot_reader') ||
  (parsed.hostname.endsWith('.pooler.supabase.com') && user === 'ea_snapshot_reader.wsykmzqhxqrbhezyqcur'))) throw new Error('Wrong project or identity');
 sql ||= postgres(url,{ssl:'verify-full',max:1,prepare:false,connect_timeout:5,idle_timeout:10});
 const rows = await sql`SELECT payload FROM ea_public_intel.eastern_axis_v2_records WHERE collection='public_analysis_snapshots' AND payload->>'artifact'=${artifact} ORDER BY created_at DESC,id DESC LIMIT 1`;
 return rows[0];
};
const readFallback=async(artifact:string)=>{
 const identity=fallback[artifact]; if(!identity)return null;
 const response=await fetch(`https://raw.githubusercontent.com/jbmeadows26/Power-Atlas/${fallbackCommit}/eastern-axis/public/analysis/${artifact}.json`,{signal:AbortSignal.timeout(5000)});
 const declared=Number(response.headers.get('content-length')||0);
 if(!response.ok||(declared&&declared>200000))throw new Error('Fallback unavailable');
 const sourceText=await response.text(); if(new TextEncoder().encode(sourceText).byteLength>200000)throw new Error('Fallback oversized');
 return {payload:{artifact,sourceText,sourceCommit:fallbackCommit,...identity}};
};
Deno.serve(createHandler(readPrimary,readFallback));
