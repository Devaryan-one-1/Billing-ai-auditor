import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from pathlib import Path
from urllib.parse import urlencode

from auditor.evidence import Evidence, Problem
from auditor.worker import sweep
from tests.support import FixedClock, LocalAPI, OfflineDatabase, SOURCE, SOURCES, events, manifest


class UsageScenarios:
    """The same HTTP and worker scenarios run against either isolated database."""
    def reset_app(self):
        self.evidence = Evidence(self.db, self.clock)
        self.api = LocalAPI(self.evidence)

    def post(self, path, body, key, token="first", expected=202):
        status, result = self.api.request("POST", "/v1/usage/"+path, body, token, key)
        self.assertEqual(status, expected, result)
        return result

    def batch(self, key, rows=None, **options):
        return self.post("batches", {"events": events() if rows is None else rows}, key, **options)

    def run_job(self, receipt, token="first"):
        sweep(self.evidence, SOURCES)
        status, result = self.api.request("GET", "/v1/jobs/"+receipt["job_id"], token=token)
        self.assertEqual(status, 200)
        return result

    def close(self, key="close", token="first", **patch):
        return self.run_job(self.post("manifests", manifest() | patch, key, token), token)

    def period(self, **patch):
        bounds = {k: manifest()[k] for k in ("start","end_exclusive")} | patch
        status, value = self.api.request("GET", "/v1/usage/period?"+urlencode(bounds))
        self.assertEqual(status, 200)
        return value

    def test_fixture_receipt_close_and_identical_replay(self):
        receipt = self.batch("fixture")
        self.assertEqual(self.batch("fixture"), receipt)
        self.assertEqual(self.api.request("GET","/v1/jobs/"+receipt["job_id"])[1]["state"], "queued")
        job = self.run_job(receipt)
        self.assertEqual(job["result"], {"accepted":5, "identical":0, "conflicting":0})
        close = self.close(control_quantities={"tasks":5})
        self.assertEqual(close["producer"], SOURCE.producer)
        self.assertEqual(close["state"], "succeeded")
        snapshot = close["result"]["snapshot_id"]
        self.assertEqual(list(self.evidence.snapshot_events(SOURCE, snapshot)), events())
        replay = self.run_job(self.batch("redelivery"))
        self.assertEqual(replay["result"], {"accepted":0,"identical":5,"conflicting":0})
        self.assertEqual(self.period()["unique_rows"], 5)
        self.assertEqual(self.period()["snapshot_id"], snapshot)
        self.assertEqual(sweep(self.evidence, SOURCES), 0)

    def test_idempotency_conflict_and_expiry_preserve_business_identity(self):
        first = self.batch("k")
        error = self.batch("k", events()[:1], expected=409)
        self.assertEqual(error["code"], "idempotency_conflict")
        self.run_job(first)
        self.clock.now += timedelta(days=7)
        second = self.batch("k")
        self.assertNotEqual(second, first)
        self.assertEqual(self.run_job(second)["result"]["identical"], 5)

    def test_invalid_batch_is_atomic_and_blocks_affected_period_across_restart(self):
        self.run_job(self.batch("fixture"))
        self.close()
        rows = events()
        rows[3]["quantity"] = -1
        first = self.batch("invalid", rows, expected=422)
        self.assertIn({"row":3,"field":"quantity","reason":"greater_than_equal"}, first["errors"])
        self.assertEqual(self.batch("invalid", rows, expected=422)["errors"], first["errors"])
        self.reset_app()
        self.assertEqual(self.period()["reasons"], ["rejected_rows"])
        self.assertEqual(self.period()["unique_rows"], 5)

    def test_attempt_and_task_ids_do_not_deduplicate_new_deliveries(self):
        first = events()[0]
        job = self.run_job(self.batch("three", [first, first, first | {"event_id":"other"}]))
        self.assertEqual(job["result"], {"accepted":2,"identical":1,"conflicting":0})

    def test_conflict_across_periods_and_historical_snapshot_after_restart(self):
        self.run_job(self.batch("fixture"))
        original = self.close()["result"]["snapshot_id"]
        next_start = manifest()["end_exclusive"]
        changed = events()[0] | {"occurred_at":next_start}
        conflict = self.run_job(self.batch("move", [changed]))
        self.assertEqual(conflict["state"], "partial")
        self.assertEqual(conflict["result"]["conflicting"], 1)
        self.reset_app()
        self.assertEqual(self.period()["reasons"], ["conflicting_event"])
        next_end = "2027-01-01T00:00:00Z"
        december = self.close("dec", start=next_start, end_exclusive=next_end, partitions={"main":0},
                              closed_through_exclusive=next_end)
        self.assertEqual(december["result"]["reasons"], ["conflicting_event"])
        self.assertEqual(list(self.evidence.snapshot_events(SOURCE, original)), events())

    def test_failed_control_totals_require_fresh_attestation(self):
        self.run_job(self.batch("fixture"))
        failure = self.close(partitions={"main":4}, control_quantities={"tasks":6})
        self.assertEqual(failure["state"], "partial")
        self.reset_app()
        self.assertEqual(self.period()["reasons"], ["control_quantity","partition_count"])
        with self.assertRaises(Problem):
            list(self.evidence.snapshot_events(SOURCE, failure["job_id"]))
        self.assertEqual(self.close("new")["result"]["state"], "closed")

    def test_pending_late_delivery_invalidates_current_close_only(self):
        self.run_job(self.batch("fixture"))
        original = self.close()["result"]["snapshot_id"]
        later = events()[0] | {"event_id":"late"}
        receipt = self.batch("late", [later])
        self.assertEqual(self.period()["reasons"], ["validation_pending"])
        self.run_job(receipt)
        self.assertEqual(self.period()["reasons"], ["partition_count"])
        self.assertEqual(list(self.evidence.snapshot_events(SOURCE, original)), events())
        fixed = self.close("six", partitions={"main":6})
        self.assertEqual(len(list(self.evidence.snapshot_events(SOURCE, fixed["job_id"]))), 6)

    def test_half_open_boundaries_and_verified_zero(self):
        self.assertEqual(self.period()["reasons"], ["missing_manifest"])
        self.assertEqual(self.close(partitions={"main":0})["result"]["unique_rows"], 0)
        rows = [events()[0] | {"event_id":str(i),"occurred_at":time}
                for i, time in enumerate([manifest()["start"],"2026-11-30T23:59:59.99999999Z",
                                          manifest()["end_exclusive"]])]
        self.run_job(self.batch("boundary", rows))
        close = self.close("two", partitions={"main":2})
        self.assertEqual(close["result"]["unique_rows"], 2)
        self.assertEqual(list(self.evidence.snapshot_events(SOURCE,close["job_id"])), rows[:2])

    def test_authentication_and_workspace_source_isolation(self):
        first = self.run_job(self.batch("k"))
        for token in (None, "unknown"):
            self.assertEqual(self.api.request("GET","/v1/jobs/"+first["job_id"],token=token)[0], 401)
        self.batch("bad", token="third", expected=403)
        self.post("manifests", manifest(), "bad", token="third", expected=403)
        self.assertEqual(self.api.request("GET","/v1/jobs/"+first["job_id"], token="second")[0], 404)
        second = self.run_job(self.batch("k", token="second"), token="second")
        self.assertEqual(second["result"]["accepted"], 5)
        self.assertNotEqual(first["job_id"], second["job_id"])
        self.assertEqual(self.close(token="second")["state"], "succeeded")

    def test_concurrent_receipts_workers_and_fifo(self):
        with ThreadPoolExecutor(4) as pool:
            receipts = list(pool.map(lambda _: self.evidence.submit_batch(SOURCE, "same", {"events":events()}),
                                     range(4)))
        self.assertTrue(all(item == receipts[0] for item in receipts))
        close = self.post("manifests", manifest(), "attestation")
        with ThreadPoolExecutor(3) as pool:
            results = list(pool.map(lambda _: self.evidence.process_next(SOURCE), range(3)))
        self.assertEqual(results.count(True), 2)
        self.assertEqual(self.evidence.job(SOURCE, close["job_id"])["result"]["state"], "closed")


class OfflineUsageTests(UsageScenarios, unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.db = OfflineDatabase(Path(directory.name) / "usage.sqlite")
        self.clock = FixedClock()
        self.reset_app()
