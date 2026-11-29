# Provider implementation status — 2026-11-29

Partial implementation; not deployed or accepted.

Adapter preserves get/list/add/update contracts and explicitly routes read/write operations. Unconfigured collections remain Neon. Divergent routes and non-approved Supabase collections fail closed. Public allowlist is intentionally empty pending source and dependency review. Transport versions: Neon HTTP 1.0.0 and postgres TCP 3.4.7. TCP runtime compatibility is not yet established for deployment. Dedicated project hostname is enforced; pooled URLs are not yet enabled.

Validation: three routing tests pass; API bundle builds. These are not production acceptance tests. Existing release gates remain unchanged.

Repository reconstruction candidates found: public/analysis/physical-early-warning.json, military-inventory.json, military-holdings-history.json, military-asset-changes.json and early-warning-triage.json. These are candidate artifacts, not verified complete database exports. Mapping, provenance/timestamp validation and stable-ID reconciliation remain outstanding. No records imported.

Remaining: current free-plan/organization quota verification, independent runtime, least-privilege identities and RLS policies, original-source inventory, measured workload budgets and telemetry, bounded migration/reconciliation tools, endpoint/outage/recovery/security tests and release gates. Neon inventory must wait for verified recovery. No new usage measurements were taken; PR #275 measurements are historical evidence only. No production or Personal Intelligence database changes were made.
