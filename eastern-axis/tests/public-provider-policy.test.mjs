import {test} from 'node:test';
import assert from 'node:assert/strict';
import {APPROVED_PROJECT, APPROVED_ORGANIZATION, APPROVED_REGION, assertSupabaseIdentity, assertDatabaseUrl, PUBLIC_PROVIDER_POLICY} from '../backend/public-provider-policy.mjs';

test('canonical approved target and excluded target are explicit',()=>{
 assert.equal(APPROVED_PROJECT,'wsykmzqhxqrbhezyqcur');
 assert.equal(APPROVED_ORGANIZATION,'vdmqvwlemndhhkajdffz');
 assert.equal(APPROVED_REGION,'us-east-1');
 assert.ok(PUBLIC_PROVIDER_POLICY.excludedProjects.includes('zutdlkprgxjehwcnivjc'));
 assertSupabaseIdentity({id:APPROVED_PROJECT,organization_id:APPROVED_ORGANIZATION,region:APPROVED_REGION});
 assert.throws(()=>assertSupabaseIdentity({id:APPROVED_PROJECT,organization_id:'wrong',region:APPROVED_REGION}));
});

test('database URLs require approved project and least-privilege role',()=>{
 assertDatabaseUrl(`postgresql://ea_snapshot_reader@db.${APPROVED_PROJECT}.supabase.co/postgres`,'ea_snapshot_reader');
 assertDatabaseUrl(`postgresql://ea_snapshot_writer.${APPROVED_PROJECT}@aws-0-us-east-1.pooler.supabase.com/postgres`,'ea_snapshot_writer');
 assert.throws(()=>assertDatabaseUrl('postgresql://postgres@db.zutdlkprgxjehwcnivjc.supabase.co/postgres','ea_snapshot_reader'));
 assert.throws(()=>assertDatabaseUrl(`postgresql://postgres@db.${APPROVED_PROJECT}.supabase.co/postgres`,'ea_snapshot_reader'));
});
