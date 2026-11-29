import policy from '../config/public-intelligence-provider.json' with { type: 'json' };

export const PUBLIC_PROVIDER_POLICY = Object.freeze(policy);
export const APPROVED_PROJECT = policy.project;
export const APPROVED_ORGANIZATION = policy.organization;
export const APPROVED_REGION = policy.region;
export const APPROVED_SCHEMA = policy.schema;

export function assertSupabaseIdentity(value) {
  if (!value || value.id !== APPROVED_PROJECT || value.organization_id !== APPROVED_ORGANIZATION || value.region !== APPROVED_REGION)
    throw new Error('Public intelligence provider identity mismatch');
  if (policy.excludedProjects.includes(value.id)) throw new Error('Excluded provider project');
  return true;
}

export function assertDatabaseUrl(value, role) {
  const parsed = new URL(value);
  const user = decodeURIComponent(parsed.username);
  const direct = parsed.hostname === `db.${APPROVED_PROJECT}.supabase.co` && user === role;
  const pooled = parsed.hostname.endsWith('.pooler.supabase.com') && user === `${role}.${APPROVED_PROJECT}`;
  if (!direct && !pooled) throw new Error('Unexpected public intelligence project or role');
  return parsed;
}
