-- Eastern Axis source-side capacity inventory. Run ONLY after Neon quota
-- recovery is verified and an operator has approved the read.
-- No credentials in this file. Use a read-only PostgreSQL connection.
-- Returns aggregate metadata only; never exports record payloads.
\set ON_ERROR_STOP on
BEGIN TRANSACTION READ ONLY;
SET LOCAL statement_timeout = '15s';
SET LOCAL lock_timeout = '2s';
SELECT collection,
       count(*) AS row_count,
       coalesce(sum(pg_column_size(payload)::bigint),0) AS stored_payload_bytes,
       min(created_at) AS oldest_created_at,
       max(updated_at) AS newest_updated_at
FROM public.eastern_axis_v2_records
GROUP BY collection
ORDER BY stored_payload_bytes DESC, collection;
SELECT pg_total_relation_size('public.eastern_axis_v2_records'::regclass)
       AS total_relation_bytes;
ROLLBACK;
-- stored_payload_bytes is a storage estimate, NOT network egress or a
-- forecast of target database size. Includes no record identifiers or contents.
