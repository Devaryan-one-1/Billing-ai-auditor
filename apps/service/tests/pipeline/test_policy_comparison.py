from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from auditor.evidence import Evidence
from auditor.evidence._validation import evaluate_close
from tests.support import OfflineDatabase, SOURCE, events, manifest


class PolicyComparisonTests(unittest.TestCase):
    def test_compare_optional_and_required_meter_controls_on_same_fixture(self):
        def require_meter_controls(manifest, partitions, counts, quantities, gaps):
            if set(quantities) - manifest["control_quantities"].keys():
                gaps = [*gaps, "meter_control_required"]
            return evaluate_close(manifest, partitions, counts, quantities, gaps)

        with TemporaryDirectory() as temp:
            results = []
            for name, policy in (("baseline", evaluate_close), ("candidate", require_meter_controls)):
                evidence = Evidence(OfflineDatabase(Path(temp) / name), close_policy=policy)
                evidence.submit_batch(SOURCE, "same-input", {"events":events()})
                evidence.process_next(SOURCE)
                receipt = evidence.submit_manifest(SOURCE, "same-attestation", manifest())
                evidence.process_next(SOURCE)
                results.append(evidence.job(SOURCE, receipt["job_id"])["result"])
        baseline, candidate = results
        self.assertEqual(baseline["unique_rows"], candidate["unique_rows"])
        self.assertEqual(baseline["state"], "closed")
        self.assertEqual(candidate["reasons"], ["meter_control_required"])
