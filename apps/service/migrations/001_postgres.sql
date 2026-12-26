-- The migration owner must be a different role from the application login.
DO $$
DECLARE tab text;
BEGIN
  FOREACH tab IN ARRAY ARRAY['evidence_job','usage_event','evidence_gap','usage_period'] LOOP
    EXECUTE format('ALTER TABLE %I ENABLE ROW LEVEL SECURITY', tab);
    EXECUTE format('ALTER TABLE %I FORCE ROW LEVEL SECURITY', tab);
    EXECUTE format(
      'CREATE POLICY scoped_source ON %I USING
       (workspace = current_setting(''auditor.workspace'', true)
        AND stream = current_setting(''auditor.stream'', true))', tab);
    EXECUTE format('GRANT SELECT, INSERT ON %I TO auditor_runtime', tab);
  END LOOP;
END $$;
GRANT UPDATE (request_key, state, result) ON evidence_job TO auditor_runtime;
GRANT UPDATE (manifest_seq) ON usage_period TO auditor_runtime;
