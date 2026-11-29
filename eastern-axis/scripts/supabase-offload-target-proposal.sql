-- Applied base DDL for the sole approved Eastern Axis target.
-- Project wsykmzqhxqrbhezyqcur; organization vdmqvwlemndhhkajdffz; us-east-1.
-- Never run against TradesBench, Personal Intelligence, Neon, or zutdlkprgxjehwcnivjc.
CREATE SCHEMA ea_public_intel;
REVOKE ALL ON SCHEMA ea_public_intel FROM PUBLIC, anon, authenticated, service_role;
CREATE TABLE ea_public_intel.eastern_axis_v2_records (
 collection text NOT NULL, id text NOT NULL, payload jsonb NOT NULL,
 created_at timestamptz NOT NULL DEFAULT now(), updated_at timestamptz NOT NULL DEFAULT now(),
 PRIMARY KEY (collection,id));
ALTER TABLE ea_public_intel.eastern_axis_v2_records ENABLE ROW LEVEL SECURITY;
REVOKE ALL ON TABLE ea_public_intel.eastern_axis_v2_records FROM PUBLIC, anon, authenticated, service_role;
CREATE INDEX ea_records_collection_created_idx ON ea_public_intel.eastern_axis_v2_records(collection,created_at DESC);
