import postgres from 'postgres';
import {readFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import {reserveTransfer} from '../backend/transfer-budget.mjs';
const manifest=JSON.parse(await readFile('evidence/public-reconstruction.json','utf8'));
const telemetry=JSON.parse(await readFile(process.env.EA_CAPACITY_FILE || 'evidence/capacity.json','utf8'));
reserveTransfer(telemetry.supabase,manifest.sourceBytes);
const url=process.env.EA_PUBLIC_INTEL_READER_URL;
if(!url) throw Error('Reader secret not configured');
const parsed=new URL(url), user=decodeURIComponent(parsed.username);
if(!((parsed.hostname==='db.zutdlkprgxjehwcnivjc.supabase.co'&&user==='ea_snapshot_reader')||(parsed.hostname.endsWith('.pooler.supabase.com')&&user==='ea_snapshot_reader.zutdlkprgxjehwcnivjc'))) throw Error('Wrong project or identity');
const sql=postgres(url,{ssl:'verify-full',max:1,prepare:false,connect_timeout:5,idle_timeout:5});
try {
 const rows=await sql`select id,payload,created_at,updated_at from ea_public_intel.eastern_axis_v2_records where collection='public_analysis_snapshots' and id=any(${manifest.records.map(r=>r.id)})`;
 if(rows.length!==manifest.records.length) throw Error('Incomplete reconstruction');
 for(const expected of manifest.records) {
  const row=rows.find(r=>r.id===expected.id);
  if(!row || createHash('sha256').update(row.payload.sourceText).digest('hex')!==expected.sha256 || new Date(row.created_at).toISOString()!==new Date(expected.observedAt).toISOString() || new Date(row.updated_at).toISOString()!==new Date(expected.observedAt).toISOString()) throw Error('Reconciliation mismatch');
 }
 console.log(JSON.stringify({provider:'supabase',project:'zutdlkprgxjehwcnivjc',verifiedRows:rows.length,sourceBytes:manifest.sourceBytes,scope:manifest.scope}));
} finally {await sql.end({timeout:5});}
