# Eastern Axis Neon transfer budget

Observed 2026-11-28 against project `long-moon-55587048`: 3,034,107,856 bytes used against a 3,000,000,000-byte public-transfer quota. The provider reports a reset at 2026-12-01T00:00:00Z; that timestamp is not proof that reset occurred.

## Measured findings

- The free plan's daily branch-consumption endpoint returned HTTP 403 (`v3 paid plan required`). Query-level byte attribution and a defensible daily growth series are therefore unavailable. Missing telemetry is not recorded as zero.
- One complete live deployment API audit read 144,496 response bytes. Largest responses were `/api/overview` (61,518), `/api/factbook/countries` (19,407), `/api/defense-intel` (16,582), `/api/world-signals` (8,116), and `/api/factbook/RU` (7,120). These are client HTTP bytes, not Neon database-transfer attribution.
- Nine distinct scheduled collectors are configured. Each has one daily schedule; no duplicate trigger name or path was observed.
- Source inspection found synchronized five-minute consumers of `/api/intelligence` and `/api/world-signals`, an immediate retry of every 5xx response, and database reads that retrieved up to 740 JSON records before application filtering across the intelligence, evidence, and source-monitor endpoints.
- The deployment audit's measured 144,496 bytes is too small to explain 3 GB by itself. It remains an acceptance cost and is now executed only after a bounded recovery probe.

## Corrections

- Successful browser GETs are reused for 60 seconds and concurrent requests remain deduplicated. Explicit 503 and 429 states are not immediately repeated; one retry remains for transport, 502, and 504 gateway failures.
- Warm Neon function instances cache only successful GET responses for 60 seconds, or 300 seconds for bounded factbook and defense catalogs. Responses have content-addressed ETags. Failures are never cached as successes.
- JSONB filtering, ordering, and limiting now occur in PostgreSQL before response transfer. The inspected maximum row set across one call to each affected endpoint is reduced from 740 to 328 records (55.7%). This is a source-level bound; byte reduction must be measured after quota recovery.
- The public API audit records response bytes and clearly separates client payload size from provider database-transfer accounting.
- Existing versioned GitHub Pages intelligence artifacts and validated release mirrors remain the preferred delivery path for public snapshots. A mirror retains its capture time and cannot be represented as live.

## Operating budget

The 3 GB monthly allowance is governed to a 70% operational budget: 2.1 GB per reset period, leaving 900 MB headroom. For a 30-day period, the average operating target is at most 70 MB/day. Advisory, elevated, critical, and exhausted thresholds are 70%, 85%, 95%, and 100% respectively.

Automated release recovery requires a fresh authenticated control-plane reading for the expected project below 70%, successful bounded endpoint-contract probes, and the complete existing public API audit before it may dispatch the fully gated Pages workflow. It never assumes that the calendar reset occurred. A matching public manifest SHA is not production acceptance: the recovery process invokes the content-addressed asset verifier and records production functionality as a separate state.

Scheduled observations are partitioned by project ID, transfer limit and provider-reported quota period. Growth is never calculated across those boundaries. Counter corrections, confirmed counter-drop resets, duplicate observations, measured zero growth and unavailable growth have separate states. Closed periods remain in a bounded 12-period ledger while the active window retains at most 31 observations.

The monitor retrieves the prior scheduled artifact before reading the provider and uploads only the derived health report and sanitized event record. Raw control-plane project configuration stays in runner temporary storage and is deleted after derivation. The repository Actions secret `NEON_API_KEY` is an activation dependency; inability to inspect or use that secret with the workflow token leaves authenticated monitoring and recovery unavailable rather than inferred.

## Remaining measurement limits

Actual per-query, per-collector, and daily transfer reductions cannot be claimed until capacity returns and at least two control-plane observations are recorded. Upstream publisher downloads and browser response bytes are tracked separately because neither is automatically equivalent to Neon database transfer.
