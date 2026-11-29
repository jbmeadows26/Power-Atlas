-- Dedicated project zutdlkprgxjehwcnivjc ONLY. No passwords in source.
CREATE ROLE ea_snapshot_reader LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS CONNECTION LIMIT 2;
CREATE ROLE ea_snapshot_writer LOGIN NOSUPERUSER NOCREATEDB NOCREATEROLE NOINHERIT NOBYPASSRLS CONNECTION LIMIT 1;
ALTER ROLE ea_snapshot_reader SET statement_timeout = '5s';
ALTER ROLE ea_snapshot_writer SET statement_timeout = '10s';
GRANT USAGE ON SCHEMA ea_public_intel TO ea_snapshot_reader, ea_snapshot_writer;
GRANT SELECT ON ea_public_intel.eastern_axis_v2_records TO ea_snapshot_reader, ea_snapshot_writer;
GRANT INSERT ON ea_public_intel.eastern_axis_v2_records TO ea_snapshot_writer;
CREATE POLICY public_snapshot_read ON ea_public_intel.eastern_axis_v2_records FOR SELECT TO ea_snapshot_reader, ea_snapshot_writer USING (collection = 'public_analysis_snapshots');
CREATE POLICY public_snapshot_insert ON ea_public_intel.eastern_axis_v2_records FOR INSERT TO ea_snapshot_writer WITH CHECK (collection = 'public_analysis_snapshots' AND payload->>'artifact' IN ('financial-markets','physical-early-warning','product-inventory-context') AND id = (payload->>'artifact') || ':' || (payload->>'sha256'));
REVOKE ALL ON SCHEMA ea_public_intel FROM PUBLIC, anon, authenticated, service_role;
REVOKE ALL ON ea_public_intel.eastern_axis_v2_records FROM PUBLIC, anon, authenticated, service_role;
-- Passwords remain unset until secure runtime secret provisioning is available.
