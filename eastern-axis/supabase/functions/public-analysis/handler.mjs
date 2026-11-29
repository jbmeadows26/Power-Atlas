const names = new Set(['financial-markets','physical-early-warning','product-inventory-context']);
const DAY = 86400000;
export function createHandler(readSnapshot, readVerifiedArtifact = null, now = () => Date.now(), maxFallbackAgeMs = 7 * DAY) {
 return async request => {
  const headers = {'content-type':'application/json','x-ea-provider':'supabase','x-ea-project':'wsykmzqhxqrbhezyqcur','cache-control':'no-store'};
  const respond = (body,status=200,extra={}) => new Response(body,{status,headers:{...headers,...extra}});
  if(request.method !== 'GET') return respond('{"error":"Method not allowed"}',405,{allow:'GET'});
  const match = new URL(request.url).pathname.match(/\/analysis\/([a-z-]+)\.json$/);
  if(!match || !names.has(match[1])) return respond('{"error":"Not found"}',404);
  try {
   let row, fallback = false;
   try { row = await readSnapshot(match[1]); } catch { row = null; }
   if(!row && readVerifiedArtifact) { row = await readVerifiedArtifact(match[1]); fallback = true; }
   if(!row) return respond('{"error":"Snapshot unavailable"}',503);
   const p = row.payload;
   const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(p.sourceText)))].map(x=>x.toString(16).padStart(2,'0')).join('');
   const observed = Date.parse(p.observedAt);
   if(hash !== p.sha256 || p.artifact !== match[1] || !Number.isFinite(observed)) throw new Error('Invalid snapshot');
   if(fallback && (!p.sourceCommit || now() - observed > maxFallbackAgeMs || observed > now() + 300000)) throw new Error('Fallback is stale or unverified');
   return respond(p.sourceText,200,{'x-ea-observed-at':p.observedAt,'x-ea-completeness':'public-artifact-subset','x-ea-source':fallback?'verified-git-artifact':'supabase','x-ea-freshness':fallback?'dated-fallback':'current-provider-record','etag':`"${hash}"`});
  } catch { return respond('{"error":"Source temporarily unavailable"}',503); }
 };
}
