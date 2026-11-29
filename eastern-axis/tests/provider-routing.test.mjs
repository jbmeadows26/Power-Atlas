import { test } from 'node:test';
import assert from 'node:assert/strict';
import { routeCollection as route } from '../backend/provider-routing.mjs';
test('unconfigured collections remain on Neon', () => assert.equal(route('x','read',{},[]),'neon'));
test('explicit public reads and writes route consistently', () => {
 for (const op of ['read','write']) assert.equal(route('x',op,{x:{read:'supabase',write:'supabase'}},['x']),'supabase');
});
test('private and divergent routes fail closed', () => {
 assert.throws(()=>route('private','read',{private:{read:'supabase',write:'supabase'}},[]));
 assert.throws(()=>route('x','read',{x:{read:'supabase',write:'neon'}},['x']));
 assert.throws(()=>route('x','delete',{},[]));
});
