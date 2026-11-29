-- PROPOSED schema for a NEW dedicated Eastern Axis public-intelligence
-- Supabase project only. Do not run on personal-intelligence or Neon.
-- Review via Codex and provision through approved migrations before use.
BEGIN;
CREATE SCHEMA ea_public_intel;
REVOKE ALL ON SCHEMA ea_public_intel FROM PUBLIC, anon, authenticated;
CREATE TABLE ea_public_intel.eastern_axis_v2_records (
    collection text NOT NULL,
    id text NOT NULL,
    payload jsonb NOT NULL,
    created_at timestamptz NOT NULL DEFAULT now(),
    updated_at timestamptz NOT NULL DEFAULT now(),
    PRIMARY KEY (collection, id)
);
ALTER TABLE ea_public_intel.eastern_axis_v2_records ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE ea_public_intel.eastern_axis_v2_records FROM PUBLIC, anon, authenticated;
CREATE INDEX ea_records_collection_created_idx
    ON ea_public_intel.eastern_axis_v2_records (collection, created_at DESC);
COMMIT;
-- No API grants or browser credential access. A separately provisioned,
-- least-privilege backend role and explicit RLS policies are required before
-- routing any traffic. No private profile/document data is eligible.
