import {readFile, writeFile} from 'node:fs/promises';
import {createHash} from 'node:crypto';
import postgres from 'postgres';
import {ARTIFACTS} from '../backend/public-collections.mjs';
import {assertDatabaseUrl, APPROVED_PROJECT} from '../backend/public-provider-policy.mjs';
import {reserveTransfer} from '../backend/transfer-budget.mjs';

const url=process.env.EA_PUBLIC_INTEL_WRITER_URL;
const telemetryPath=process.argv[2];
const receiptPath=process.argv[3] || 'audit-output/supabase-sync-receipt.json';
if(!url || !telemetryPath) throw new Error('Writer URL and organization telemetry are required');
assertDatabaseUrl(url,'ea_snapshot_writer');
const telemetry=JSON.parse(await readFile(telemetryPath,'utf8'));
const records=[]; let sourceBytes=0;
for(const artifact of ARTIFACTS){
 const sourcePath=new URL(`../public/analysis/${artifact}.json`,import.meta.url);
 const sourceText=await readFile(sourcePath,'utf8'); sourceBytes+=Buffer.byteLength(sourceText);
 const document=JSON.parse(sourceText); const observedAt=document.checkedAt;
 if(!Array.isArray(document.sources)||!Number.isFinite(Date.parse(observedAt))) throw new Error('Artifact provenance is incomplete');
 const sha256=createHash('sha256').update(sourceText).digest('hex');
 records.push({id:`${artifact}:${sha256}`,artifact,sha256,sourceCommit:process.env.GITHUB_SHA || 'local-uncommitted',sourcePath:`eastern-axis/public/analysis/${artifact}.json`,observedAt,sourceText});
}
if(!/^[0-9a-f]{40}$/.test(records[0].sourceCommit)) throw new Error('Exact source commit is required');
const reservation=reserveTransfer(telemetry,sourceBytes);
const sql=postgres(url,{ssl:'verify-full',max:1,prepare:false,connect_timeout:10,idle_timeout:10});
try{
 await sql.begin(async tx=>{
  for(const record of records) await tx`
   insert into ea_public_intel.eastern_axis_v2_records (collection,id,payload,created_at,updated_at)
   values ('public_analysis_snapshots',${record.id},${tx.json(record)},${record.observedAt},${record.observedAt})
   on conflict do nothing`;
 });
 const ids=records.map(x=>x.id);
 const rows=await sql`select id,payload from ea_public_intel.eastern_axis_v2_records where collection='public_analysis_snapshots' and id in ${sql(ids)}`;
 if(rows.length!==records.length) throw new Error('Reconciliation count mismatch');
 for(const row of rows){const expected=records.find(x=>x.id===row.id);if(!expected||row.payload.sha256!==expected.sha256||row.payload.sourceCommit!==expected.sourceCommit)throw new Error('Reconciliation identity mismatch');}
 await writeFile(receiptPath,JSON.stringify({schema:'eastern-axis.supabase-sync.v1',project:APPROVED_PROJECT,sourceCommit:records[0].sourceCommit,records:records.length,sourceBytes,reservedTransferBytes:reservation.transferBytes,reconciled:true,cutover:false},null,2)+'\n');
} finally {await sql.end({timeout:2});}
