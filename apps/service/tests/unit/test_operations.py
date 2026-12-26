import os
import tempfile
import unittest
from dataclasses import replace
from pathlib import Path
from unittest.mock import patch

from auditor.config import Sources, load_runtime
from auditor.evidence import Evidence, Problem
from tests.support import LocalAPI, OfflineDatabase, ROOT, SOURCE, SOURCES, events, manifest


class OperationTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = OfflineDatabase(Path(directory.name)/"unit.db")
        self.evidence = Evidence(self.db)

    def test_configuration_and_authentication(self):
        env = {"AUDITOR_DATABASE_URL":"postgresql://unused", "AUDITOR_DEMO_TOKEN":"temporary",
               "AUDITOR_SOURCES":str(ROOT / "apps/service/sources.example.json")}
        with patch.dict(os.environ, env, clear=True):
            _, sources = load_runtime()
            self.assertEqual(sources.authenticate("bearer temporary"), SOURCE)
        for entries in ([], [("", SOURCE)], [("one", SOURCE), ("two", SOURCE)],
                        [("same", SOURCE), ("same", replace(SOURCE,workspace="other"))]):
            with self.assertRaises(ValueError):
                Sources(entries)

    def test_worker_rechecks_producer_before_acceptance(self):
        receipt = self.evidence.submit_batch(SOURCE,"one", {"events":events()})
        self.evidence.process_next(replace(SOURCE, producer="new"))
        self.assertEqual(self.evidence.job(SOURCE, receipt["job_id"])["result"]["code"], "producer_revoked")
        self.evidence.submit_manifest(SOURCE,"close",manifest())
        self.evidence.process_next(SOURCE)
        self.assertIn("producer_revoked", self.evidence.period(SOURCE,manifest()["start"],
                                                              manifest()["end_exclusive"])["reasons"])

    def test_transaction_rollback_and_retry(self):
        receipt = self.evidence.submit_batch(SOURCE,"one", {"events":events()})
        from auditor.evidence._pipeline import apply_batch

        def interrupt(tx, seq, rows):
            apply_batch(tx, seq, rows[:1])
            raise RuntimeError("simulate process loss before commit")

        with patch("auditor.evidence._pipeline.apply_batch", interrupt), self.assertRaises(RuntimeError):
            self.evidence.process_next(SOURCE)
        restarted = Evidence(self.db)
        self.assertEqual(restarted.job(SOURCE,receipt["job_id"])["state"], "queued")
        restarted.process_next(SOURCE)
        self.assertEqual(restarted.job(SOURCE,receipt["job_id"])["result"]["accepted"], 5)

    def test_idempotent_receipt_survives_worker_mapping_change(self):
        body = {"events": events()}
        original = self.evidence.submit_batch(SOURCE, "retry", body)
        self.evidence.process_next(replace(SOURCE, meters={"tasks": "document"}))
        self.assertEqual(self.evidence.job(SOURCE, original["job_id"])["state"], "failed")
        self.assertEqual(self.evidence.submit_batch(SOURCE, "retry", body), original)

    def test_invalid_manifest_keeps_original_idempotency_response(self):
        invalid = manifest() | {"partitions": {"main": -1}}
        for _ in range(2):
            with self.assertRaises(Problem) as caught:
                self.evidence.submit_manifest(SOURCE, "attest", invalid)
            self.assertEqual(caught.exception.status, 422)
        with self.assertRaises(Problem) as caught:
            self.evidence.submit_manifest(SOURCE, "attest", manifest())
        self.assertEqual(caught.exception.status, 409)

    def test_sanitized_http_errors(self):
        api = LocalAPI(self.evidence)
        for path, method, body, key in [
            ("/v1/usage/batches","POST", {"events":events()}, None),
            ("/v1/usage/batches","POST", {"events":[{"prompt":"secret prompt content"}]}, "bad"),
            ("/v1/usage/period","GET", None, None),
            ("/v1/usage/period?start=x&end_exclusive=y","GET", None, None),
        ]:
            code, result = api.request(method, path, body, key=key)
            self.assertEqual(code, 422)
            self.assertTrue(result["request_id"])
            self.assertFalse(result["retryable"])
            self.assertNotIn("secret prompt content", str(result))
        self.assertNotIn(b"secret prompt content", self.db.path.read_bytes())

    def test_unscopable_rejection_blocks_attested_zero(self):
        with self.assertRaises(Problem):
            self.evidence.submit_batch(SOURCE,"bad", {"events":[None]})
        job = self.evidence.submit_manifest(SOURCE,"zero",manifest() | {"partitions":{"main":0}})
        self.evidence.process_next(SOURCE)
        self.assertEqual(self.evidence.job(SOURCE,job["job_id"])["result"]["reasons"], ["rejected_rows"])
