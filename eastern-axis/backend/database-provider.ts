import { neon } from '@neondatabase/serverless';
import postgres from 'postgres';
import { routeCollection } from './provider-routing.mjs';
import { PUBLIC_COLLECTIONS } from './public-collections.mjs';
import { APPROVED_SCHEMA, assertDatabaseUrl, PUBLIC_PROVIDER_POLICY } from './public-provider-policy.mjs';
let target: ReturnType<typeof postgres> | undefined;
export function databaseProvider(collection: string, operation: 'read' | 'write') {
  const configured = JSON.parse(process.env.EA_COLLECTION_ROUTES || '{}');
  if (Object.hasOwn(configured, 'public_analysis_snapshots')) throw new Error('Canonical public workload ownership cannot be overridden');
  const provider = routeCollection(collection, operation, { ...configured, ...PUBLIC_PROVIDER_POLICY.workloads }, PUBLIC_COLLECTIONS);
  if (provider === 'neon') {
    const url = process.env.EA_DATABASE_URL;
    if (!url) throw new Error('Neon connection is not configured');
    return { provider, query: (sql: string, args: any[] = []) => neon(url).query(sql, args) };
  }
  const url = process.env.EA_PUBLIC_INTEL_DATABASE_URL;
  if (!url) throw new Error('Public intelligence connection is not configured');
  assertDatabaseUrl(url, operation === 'read' ? 'ea_snapshot_reader' : 'ea_snapshot_writer');
  target ||= postgres(url, { ssl: 'verify-full', max: 1, prepare: false, connect_timeout: 10, idle_timeout: 20 });
  return { provider, query: (sql: string, args: any[] = []) => target!.unsafe(sql.replaceAll('eastern_axis_v2_records', `${APPROVED_SCHEMA}.eastern_axis_v2_records`), args) };
}
