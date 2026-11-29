import { neon } from '@neondatabase/serverless';
import postgres from 'postgres';
import { routeCollection } from './provider-routing.mjs';
// Expand only after public-source and dependency review.
const PUBLIC_COLLECTIONS: string[] = [];
let target: ReturnType<typeof postgres> | undefined;
export function databaseProvider(collection: string, operation: 'read' | 'write') {
  const provider = routeCollection(collection, operation, JSON.parse(process.env.EA_COLLECTION_ROUTES || '{}'), PUBLIC_COLLECTIONS);
  if (provider === 'neon') {
    const url = process.env.EA_DATABASE_URL;
    if (!url) throw new Error('Neon connection is not configured');
    return { provider, query: (sql: string, args: any[] = []) => neon(url).query(sql, args) };
  }
  const url = process.env.EA_PUBLIC_INTEL_DATABASE_URL;
  if (!url) throw new Error('Public intelligence connection is not configured');
  const parsed = new URL(url);
  if (parsed.hostname !== 'db.zutdlkprgxjehwcnivjc.supabase.co') throw new Error('Unexpected public intelligence project');
  target ||= postgres(url, { ssl: 'require', max: 1, prepare: false, connect_timeout: 10, idle_timeout: 20 });
  return { provider, query: (sql: string, args: any[] = []) => target!.unsafe(sql.replaceAll('eastern_axis_v2_records', 'ea_public_intel.eastern_axis_v2_records'), args) };
}
