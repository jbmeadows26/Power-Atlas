BEGIN;
GRANT ea_snapshot_reader, ea_snapshot_writer TO postgres WITH INHERIT FALSE;
SET LOCAL ROLE ea_snapshot_reader;
DO $$ BEGIN
 IF (SELECT count(*) FROM ea_public_intel.eastern_axis_v2_records) <> 3 THEN RAISE EXCEPTION 'Unexpected reader row count'; END IF;
 BEGIN
  DELETE FROM ea_public_intel.eastern_axis_v2_records WHERE false;
  RAISE EXCEPTION 'Reader delete unexpectedly allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL;
 END;
END $$;
RESET ROLE;
SET LOCAL ROLE ea_snapshot_writer;
DO $$ BEGIN
 BEGIN
  INSERT INTO ea_public_intel.eastern_axis_v2_records(collection,id,payload) VALUES ('forbidden_test','denied','{}');
  RAISE EXCEPTION 'Unapproved collection unexpectedly allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL;
 END;
 BEGIN
  INSERT INTO ea_public_intel.eastern_axis_v2_records(collection,id,payload) VALUES ('public_analysis_snapshots','financial-markets:wrong','{"artifact":"financial-markets","sha256":"wrong","sourceText":"{}","observedAt":"2026-11-28T00:00:00Z"}');
  RAISE EXCEPTION 'Corrupt checksum unexpectedly allowed';
 EXCEPTION WHEN insufficient_privilege THEN NULL;
 END;
END $$;
RESET ROLE;
REVOKE ea_snapshot_reader, ea_snapshot_writer FROM postgres;
ROLLBACK;
