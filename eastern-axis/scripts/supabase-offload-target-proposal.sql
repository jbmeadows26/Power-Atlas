-- Applied to dedicated project eastern-axis (wsykmzqhxqrbhezyqcur).
-- Migration: initialize_isolated_public_intelligence.
-- Approved organization: vdmqvwlemndhhkajdffz (GitHub-linked).
-- Do not execute against personal-intelligence, TradesBench, Neon, or the superseded Apple-linked project.
-- This is the exact applied DDL, retained for reproducibility.
CREATE SCHEMA ea_public_intel;
REVOKE ALL ON SCHEMA ea_public_intel FROM PUBLIC, anon, authenticated, service_role;
CREATE TABLE ea_public_intel.eastern_axis_v2_records (
 collection text NOT NULL, id text NOT NULL, payload jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (collection,id));
ALTER TABLE ea_public_intel.eastern_axis_v2_records ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE ea_public_intel.eastern_axis_v2_records FROM PUBLIC, anon, authenticated, service_role;
CREATE INDEX ea_records_collection_created_idx ON ea_public_intel.eastern_axis_v2_records(collection,created_at DESC);
-- No runtime grants until the selected collection group and dedicated
-- application identity have been reviewed. No private records are eligible.
