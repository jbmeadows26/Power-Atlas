import { readFile, writeFile } from 'node:fs/promises';
import { createHash } from 'node:crypto';
import { execFileSync } from 'node:child_process';
import { ARTIFACTS } from '../backend/public-collections.mjs';
const commit = execFileSync('git',['rev-parse','HEAD'],{encoding:'utf8'}).trim();
const records = [];
let bytes = 0;
for (const artifact of ARTIFACTS) {
  const sourcePath = `eastern-axis/public/analysis/${artifact}.json`;
  const sourceText = execFileSync('git',['show',`${commit}:${sourcePath}`],{encoding:'utf8'});
  bytes += Buffer.byteLength(sourceText);
  if (bytes > 200000) throw new Error('Reconstruction exceeds 200000 byte source budget');
  const document = JSON.parse(sourceText);
  if (!document.checkedAt || !Number.isFinite(Date.parse(document.checkedAt)) || !Array.isArray(document.sources)) throw new Error('Missing provenance');
  const sha256 = createHash('sha256').update(sourceText).digest('hex');
  records.push({ id: `${artifact}:${sha256}`, artifact, sha256, sourceCommit:commit, sourcePath, observedAt:document.checkedAt, sourceText });
}
const quote = s => "'" + s.replaceAll("'", "''") + "'";
const values = records.map(r=>`('public_analysis_snapshots',${quote(r.id)},${quote(JSON.stringify(r))}::jsonb,${quote(r.observedAt)}::timestamptz,${quote(r.observedAt)}::timestamptz)`);
const sql = `BEGIN; SET LOCAL statement_timeout='10s'; SET LOCAL lock_timeout='2s';\nINSERT INTO ea_public_intel.eastern_axis_v2_records(collection,id,payload,created_at,updated_at) VALUES\n${values.join(',\n')}\nON CONFLICT DO NOTHING;\nCOMMIT;`;
await writeFile('/tmp/ea-reconstruction.sql',sql);
await writeFile('evidence/public-reconstruction.json',JSON.stringify({sourceCommit:commit,sourceBytes:bytes,scope:'three current public artifact replicas; no Neon history migration',records:records.map(({sourceText,...r})=>({...r,bytes:Buffer.byteLength(sourceText),sourceUrls:[...new Set(sourceText.match(/https?:[^"\s]+/g)||[])]}))},null,2)+'\n');
console.log(JSON.stringify({records:records.length,sourceBytes:bytes,sqlBytes:Buffer.byteLength(sql)}));
