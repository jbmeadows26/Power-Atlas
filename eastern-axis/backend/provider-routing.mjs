// Server-only, explicit routing. No cross-provider fallback or dual writes.
export function routeCollection(collection, operation, routes, publicCollections) {
  if (!['read', 'write'].includes(operation)) throw new Error('Invalid operation');
  const route = Object.hasOwn(routes, collection) ? routes[collection] : { read: 'neon', write: 'neon' };
  if (!route || !['neon', 'supabase'].includes(route.read) || route.read !== route.write)
    throw new Error('Invalid or divergent collection route');
  if (route[operation] === 'supabase' && !publicCollections.includes(collection))
    throw new Error('Collection is not approved for public intelligence');
  return route[operation];
}
