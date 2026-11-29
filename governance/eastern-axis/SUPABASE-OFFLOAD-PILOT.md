# Eastern Axis: dedicated Supabase offload pilot

Status: dedicated target provisioned and schema verified; workload migration and production routing not deployed.

## Constraints
- Zero incremental recurring cost; no Cloudflare or Vercel.
- Existing personal-intelligence Supabase project is reserved for its private-data purpose. Never use it for this public-intelligence offload.
- Keep GitHub Pages as public delivery, GitHub Actions as orchestration, Neon as source of record until verified cutover.
- Do not access or export customer documents/profiles. Do not publish credentials or private material.
- Do not increase source load during quota exhaustion. PR #269's optimization/recovery remains independent.

## Execution
1. Provision a separate free project in the authorized organization, verify ACTIVE_HEALTHY, confirm remaining organization egress and project storage budgets.
2. After confirmed Neon quota recovery, run supabase-offload-inventory.sql via a read-only connection. Compare aggregate collection sizes and dependencies; nominate a coherent public-only collection group based on measured volume, not arbitrary split. The existing military monitor uses mil_watch_records, mil_watch_health and mil_ai_analysis together; audit all readers/writers before choosing it or another group.
3. Review target proposal; deploy as an approved migration to the NEW project. Run security advisors. Create a dedicated application identity with limited table privileges and explicit RLS policy; no anon/authenticated exposure.
4. Implement a provider-neutral query adapter. Current runtime uses @neondatabase/serverless HTTP SQL; do not pass a Supabase URL into that driver. Select compatible PostgreSQL driver/transport for the actual deployed runtime and pin dependencies. Explicit allowlist per collection group; default remains Neon. Route reads and writes consistently, never silently fall back across divergent databases.
5. Initial copy only selected public collections with bounded batches, unchanged IDs/timestamps, checksums, and high-water marks. Quiesce writes or capture/replay changes before cutover. Reconcile counts and checksums and verify capacity. No delete at source; no blind dual-write.
6. Stage independent runtime path (Supabase or GitHub Actions public snapshots). A second database accessed only through a failed Neon Function does not solve service availability. Route supported public reads to validated versioned snapshots with visible capture times when live service is unavailable; never label old records current.
7. Test API contracts, empty vs unavailable states, deduplication, stale snapshots, rollback, outage/timeout, RLS and credential leakage. Verify live production before updating acceptance. Revert routing only with reconciliation; otherwise remain on last verified snapshots.
8. Monitor actual provider usage, stale data and source health. Shared Supabase organization egress is not additive per project. Proposed protection thresholds 50/70/85/95%; calibrate after measurement. Keep Prisma deferred until justified.

## Blockers
- GitHub-linked organization selection and project creation complete; organization vdmqvwlemndhhkajdffz; quoted incremental project cost $0/month.
- Source quota recovery and verified read authorization; no source inventory run yet. Neon control-plane measured 3,937,633,408 / 3,000,000,000 transfer bytes; period ends 2026-12-01T00:00:00Z.
- Backend deploy credentials/runtime and approved GitHub secret configuration.
- No cross-provider data copied; production cutover remains gated on reconciliation and tests.

## Codex handoff
Review this preflight and target proposal alongside PR #269. Produce a tested migration and rollback plan, implementation and production verification evidence before promoting acceptance. DeepSeek preliminary review is desired, not claimed completed.

## Provisioning evidence — 2026-11-29
- Dedicated Supabase project: wsykmzqhxqrbhezyqcur, us-east-1, ACTIVE_HEALTHY, PostgreSQL 17.12.0.002.
- Migration initialize_isolated_public_intelligence applied successfully. SQL verification confirmed RLS enabled, anon/authenticated schema and table read denied, service_role table read denied, zero rows.
- Security advisor: one INFO (RLS enabled without policies), intentional deny-by-default staging; performance advisor: one INFO (unused new index). No other findings returned by these two advisor calls.
- No application credential has been created or copied; no public API exposure, source transfer, or production routing change.

## Target supersession — 2026-11-29
The sole approved offload target is the GitHub-linked project wsykmzqhxqrbhezyqcur, organization vdmqvwlemndhhkajdffz. The earlier Apple-relay project zutdlkprgxjehwcnivjc is excluded from deployment and remains untouched. TradesBench and personal-intelligence are excluded. All future credential provisioning and identity checks must target the new project explicitly. No data was copied from the superseded target.
