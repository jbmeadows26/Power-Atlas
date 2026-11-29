const names = new Set(['financial-markets','physical-early-warning','product-inventory-context']);
export function createHandler(readSnapshot) {
 return async request => {
  const headers = {'content-type':'application/json','x-ea-provider':'supabase','x-ea-project':'zutdlkprgxjehwcnivjc','cache-control':'no-store'};
  const respond = (body,status=200,extra={}) => new Response(body,{status,headers:{...headers,...extra}});
  if(request.method !== 'GET') return respond('{"error":"Method not allowed"}',405,{allow:'GET'});
  const match = new URL(request.url).pathname.match(/\/analysis\/([a-z-]+)\.json$/);
  if(!match || !names.has(match[1])) return respond('{"error":"Not found"}',404);
  try {
   const row = await readSnapshot(match[1]);
   if(!row) return respond('{"error":"Snapshot unavailable"}',503);
   const p = row.payload;
   const hash = [...new Uint8Array(await crypto.subtle.digest('SHA-256',new TextEncoder().encode(p.sourceText)))].map(x=>x.toString(16).padStart(2,'0')).join('');
   if(hash !== p.sha256 || p.artifact !== match[1] || !Number.isFinite(Date.parse(p.observedAt))) throw new Error('Invalid snapshot');
   return respond(p.sourceText,200,{'x-ea-observed-at':p.observedAt,'x-ea-completeness':'public-artifact-subset','etag':`"${hash}"`});
  } catch { return respond('{"error":"Source temporarily unavailable"}',503); }
 };
}
