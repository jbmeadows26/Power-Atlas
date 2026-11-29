import {test} from 'node:test';
import assert from 'node:assert/strict';
import {createHash} from 'node:crypto';
import {createHandler} from '../supabase/functions/public-analysis/handler.mjs';
const sourceText='{"checkedAt":"2026-11-28T00:00:00Z","metrics":[]}';
const payload={sourceText,sha256:createHash('sha256').update(sourceText).digest('hex'),artifact:'financial-markets',observedAt:'2026-11-28T00:00:00Z'};
const req=()=>new Request('https://example.test/analysis/financial-markets.json');
test('preserves original body and reports provider, timestamp and subset',async()=>{
 const r=await createHandler(async()=>({payload}))(req());
 assert.equal(r.status,200);assert.equal(await r.text(),sourceText);assert.equal(r.headers.get('x-ea-provider'),'supabase');assert.equal(r.headers.get('x-ea-observed-at'),payload.observedAt);
});
test('outage, missing data and corrupted content fail closed without retry',async()=>{
 for(const fn of [async()=>{throw Error('secret');},async()=>null,async()=>({payload:{...payload,sourceText:'{}'}})]) {
 let calls=0;const r=await createHandler(async()=>{calls++;return fn();})(req()); assert.equal(r.status,503);assert.equal(calls,1);assert.ok(!(await r.text()).includes('secret'));
 }
});
test('rejects unknown routes and writes before database access',async()=>{
 let calls=0;const handle=createHandler(async()=>{calls++;});
 assert.equal((await handle(new Request('https://example.test/analysis/private.json'))).status,404);
 assert.equal((await handle(new Request(req(),{method:'POST'}))).status,405);assert.equal(calls,0);
});
test('controlled artifact fallback requires commit identity and acceptable vintage',async()=>{
 const dated={payload:{...payload,sourceCommit:'a'.repeat(40)}};
 const now=()=>Date.parse('2026-11-29T00:00:00Z');
 const ok=await createHandler(async()=>null,async()=>dated,now)(req());
 assert.equal(ok.status,200);assert.equal(ok.headers.get('x-ea-source'),'verified-git-artifact');assert.equal(ok.headers.get('x-ea-freshness'),'dated-fallback');
 const stale=await createHandler(async()=>null,async()=>({payload:{...dated.payload,observedAt:'2026-10-01T00:00:00Z'}}),now)(req());
 assert.equal(stale.status,503);
 const unpinned=await createHandler(async()=>null,async()=>({payload}),now)(req());
 assert.equal(unpinned.status,503);
});
