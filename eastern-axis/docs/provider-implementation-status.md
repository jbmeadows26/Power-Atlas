# Provider implementation evidence — 2026-11-29

PR #276 implements and stages a public artifact replica workload. Production acceptance remains unchanged. This is not a complete Neon migration.

## Collection review completed

Approved: `public_analysis_snapshots`, an append-only collection containing exact committed public JSON for `financial-markets`, `physical-early-warning`, and `product-inventory-context`. These independent collector outputs are already publicly served by GitHub Pages. Their public sources include FRED, NY Fed, World Bank, FAO, EIA, official CISA GitHub data and OpenSSF. The exact source URLs and Git commit are in `evidence/public-reconstruction.json`. Original document content, observations, limitations, nested timestamps and source health are retained, including old observations. Replication is not a revalidation of upstream facts or a claim of freshness.

Existing consumers use the same three static analysis paths; the staged endpoint serves the exact original body at `/analysis/<artifact>.json`. No UI routing is changed. Other derived analyst outputs remain on their existing path. `mil_watch_records`, `mil_watch_health`, and `mil_ai_analysis` must remain a coherent group; none is approved for transfer because the static files cannot establish their complete contents or dependencies. `military-holdings-history.json` has zero observations and explicitly awaits reviewed sources; it cannot supply missing history. Customer documents, private profiles and Digital Twin data are excluded. Personal Intelligence was not accessed.

## Applied and measured

- Dedicated project `zutdlkprgxjehwcnivjc`, organization `ggjgnetbipliudakfpcm`: ACTIVE_HEALTHY, Free plan, PostgreSQL 17.12.
- Bounded reconstruction: 3 rows, 149,273 original source bytes; SQL request 168,842 bytes. All three database-side SHA-256 checks passed; original observation timestamps equal stored created/updated timestamps. Content-derived stable IDs prevent duplicate copies. Original Git commit and path remain in each payload.
- Table size before/after: 24,576 / 106,496 bytes. Database size before/after: 11,220,659 / 11,327,155 bytes. These are storage measurements, not provider-billed egress.
- `ea_snapshot_reader`: SELECT only. `ea_snapshot_writer`: SELECT/INSERT only; neither can UPDATE/DELETE. Passwords remain unset. Both have connection and statement-time limits, no BYPASSRLS, no role/database creation rights.
- RLS allows only the reviewed collection; insert policy enforces approved artifact names, stable identity, source byte cap, checksum and original timestamps. anon/authenticated/service_role have no schema or table access. Security advisor returned no findings after identity setup.
- Database role assertions passed: reader sees 3 rows; reader DELETE rejected; writer unapproved collection and bad checksum inserts rejected. Temporary test memberships were revoked; no test rows persisted.
- Staging function `ea-public-analysis-staging`, version 2, ACTIVE, JWT verification enabled. Deployment ID `cbb505e0-0235-4af3-ba36-985d59647f8c`; bundle SHA-256 `7e69ae677834bc51fa57336d0efe48bc1a5a6aaee398aadf247abf5181acd07f`.
- Live unauthenticated request: 401. Authorized gateway request: 503 with `x-ea-provider: supabase`; expected because reader secret is absent. This proves deployed fail-closed behavior, not successful live database serving.
- All 42 local *.test.mjs tests passed, including eight routing, endpoint-contract, outage, checksum and budget tests. API and Neon bundles built. CI added for these checks. The 29 acceptance-registry unit tests also passed; the acceptance validator reports no independently verified current release context, so this is not a production pass. No mandatory release gate was removed or promoted.

## Runtime and cost constraints checked

Current Supabase docs: https://supabase.com/docs/guides/functions/limits and https://supabase.com/docs/guides/storage/serving/bandwidth . Free Edge limits: 256 MB memory, 150 s wall time, 2 s CPU; server-side bundle limit 5 MB. Current organization bandwidth allowance is 5 GB uncached plus 5 GB cached, shared across database, storage and functions. Those categories are not interchangeable and projects do not get additive allowances. The organization remains Free; no add-ons, branches, upgrades or paid providers were created.

Changelog reviewed: https://supabase.com/changelog.md . Recent CLI/local and branch merge changes do not affect this MCP deployment. No deprecated CBC TLS ciphers or prepared statements are requested. Supabase uses pinned postgres 3.4.7; Neon HTTP remains pinned 1.0.0. The independent Deno function imports no Neon runtime. Its connection requires the dedicated reader identity and project, TLS with full certificate verification, one connection, no prepared statements and short timeouts. Full connected runtime compatibility remains unverified until a reader secret is provisioned.

Current organization egress consumption is unavailable through the connected tools; `capacity.json` records null, not zero. Automated verification refuses missing/stale telemetry, caps source bytes at 200,000, reserves two transfer legs and stops above 70% of the shared allowance. Reservations must be serialized by orchestration; the helper is not a durable organization-wide quota ledger. No scheduler, retry loop, public UI polling or failover was enabled. Only the bounded one-time maintenance import and four live probes (two per deployed version) were performed.

## Recovery and rollback

Reconstruction reads immutable Git blobs, never Neon. Replay uses unchanged content IDs and ON CONFLICT DO NOTHING; reconciliation checks exact hashes and timestamps. The manifest pins the verification set; its newest observation is the high-water mark for this subset, not the source database. Before further imports, retain the prior manifest and reconcile collisions. Writer access cannot delete or overwrite records. Rollback means retaining GitHub Pages as the serving path and disabling the staged route; do not delete source or target history. No blind dual writes or automatic fallback.

After independently verified Neon recovery, run #275's approved read-only inventory, then inspect all readers/writers and dependencies before selecting any live collection group. Storage estimates alone are insufficient for capacity or query-cost selection. Source transfers, cutover and rollback to a divergent database require measured budgets, bounded batches, stable IDs, a source high-water mark, quiescence/change capture and reconciliation. They were not executed during the outage.

## Concrete remaining blockers

1. Securely provision `EA_PUBLIC_INTEL_READER_URL` with a password for `ea_snapshot_reader` in the dedicated project's Edge Function secrets. No secret-management tool is exposed, no Supabase token exists in the workspace, and browser initialization failed (`the gaas-browser node_repl sandbox cannot be disabled`). Do not put credentials in chat or use the admin/service role as a shortcut. The deployment intentionally returns 503 until this is resolved.
2. Obtain current shared organization egress/usage telemetry and serialize workload reservations before scheduling transfers or enabling public traffic.
3. Run successful live read, identity, endpoint-byte reconciliation and outage/recovery acceptance after secret provisioning. Staging deployment alone is not acceptance. Preserve all existing mandatory release gates before production routing.
4. Neon recovery remains required only for source inventory and live workload migration, not for the artifact reconstruction completed here.
