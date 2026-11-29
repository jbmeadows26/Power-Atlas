import {test} from 'node:test';
import assert from 'node:assert/strict';
import {reserveTransfer} from '../backend/transfer-budget.mjs';
const now=Date.parse('2026-11-29T00:00:00Z');
const base={scope:'organization',provider:'supabase',organization:'vdmqvwlemndhhkajdffz',measuredAt:new Date(now).toISOString(),usedBytes:0,reservedBytes:0,limitBytes:5000000000};
test('unknown, stale and exhausted capacity deny transfer',()=>{
 for(const t of [null,{...base,usedBytes:null},{...base,measuredAt:'2026-11-20'},{...base,usedBytes:3500000000}]) assert.throws(()=>reserveTransfer(t,100,now));
 assert.throws(()=>reserveTransfer(base,200001,now));
});
test('accounts for both transfer legs and existing reservations',()=>assert.deepEqual(reserveTransfer({...base,reservedBytes:20},100,now),{reservedBytes:220,transferBytes:200}));
