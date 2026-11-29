import postgres from 'npm:postgres@3.4.7';
import { createHandler } from './handler.mjs';
let sql: ReturnType<typeof postgres> | undefined;
Deno.serve(createHandler(async (artifact: string) => {
 const url = Deno.env.get('EA_PUBLIC_INTEL_READER_URL');
 if (!url) throw new Error('Reader secret unavailable');
 const parsed = new URL(url);
 const user = decodeURIComponent(parsed.username);
 if (!((parsed.hostname === 'db.zutdlkprgxjehwcnivjc.supabase.co' && user === 'ea_snapshot_reader') ||
  (parsed.hostname.endsWith('.pooler.supabase.com') && user === 'ea_snapshot_reader.zutdlkprgxjehwcnivjc'))) throw new Error('Wrong project or identity');
 sql ||= postgres(url,{ssl:'verify-full',max:1,prepare:false,connect_timeout:5,idle_timeout:10});
 const rows = await sql`SELECT payload FROM ea_public_intel.eastern_axis_v2_records WHERE collection='public_analysis_snapshots' AND payload->>'artifact'=${artifact} ORDER BY created_at DESC,id DESC LIMIT 1`;
 return rows[0];
}));
