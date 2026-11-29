// Automated transfer is denied when shared organization telemetry is unknown or stale.
export function reserveTransfer(telemetry, bytes, now = Date.now()) {
 if (!Number.isSafeInteger(bytes) || bytes <= 0 || bytes > 200000) throw new Error('Workload byte budget exceeded');
 if (!telemetry || telemetry.scope !== 'organization' || telemetry.provider !== 'supabase' || telemetry.organization !== 'ggjgnetbipliudakfpcm') throw new Error('Missing organization telemetry');
 const age=now-Date.parse(telemetry.measuredAt);
 if (!Number.isFinite(age)||age<0||age>86400000) throw new Error('Stale telemetry');
 const {usedBytes,limitBytes,reservedBytes}=telemetry;
 if (![usedBytes,limitBytes,reservedBytes].every(x=>Number.isSafeInteger(x)&&x>=0)||limitBytes===0) throw new Error('Unknown capacity');
 // Reserve two copies for DB-to-runtime and runtime-to-client; no retry budget.
 const reservation=bytes*2;
 if (usedBytes+reservedBytes+reservation>Math.floor(limitBytes*0.70)) throw new Error('Shared egress budget exhausted');
 return {reservedBytes:reservedBytes+reservation,transferBytes:reservation};
}
