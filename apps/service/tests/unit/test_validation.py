import json
import unittest
from dataclasses import replace

from auditor.evidence import Problem
from auditor.evidence._validation import Event, evaluate_close, utc, validate_batch, validate_manifest
from tests.support import ROOT, SOURCE, events, manifest


class ValidationTests(unittest.TestCase):
    def test_model_keys_and_required_fields_follow_contract(self):
        schema = json.loads((ROOT / "spec/contracts/usage-event.schema.json").read_text())
        self.assertEqual(set(Event.model_fields), set(schema["properties"]))
        self.assertEqual({k for k, v in Event.model_fields.items() if v.is_required()}, set(schema["required"]))

    def test_batch_size_and_envelope(self):
        for raw in ([], {}, {"events": []}, {"events": events() * 201}, {"events": events(), "raw": []}):
            with self.subTest(raw_type=type(raw)), self.assertRaises(Problem):
                validate_batch(raw, SOURCE)
        self.assertEqual(len(validate_batch({"events": events() * 200}, SOURCE)["events"]), 1000)

    def test_field_errors_are_indexed_and_strict(self):
        cases = [("event_id", " "), ("attempt_id", "x"*256), ("quantity", -1), ("quantity", True),
                 ("quantity", 2), ("quantity", "1"), ("quantity", 9007199254740992),
                 ("schema_version", True), ("schema_version", 2), ("outcome", "ok"),
                 ("model_id", None), ("logical_operation_id", None), ("source_id", None), ("partition_id", "other"),
                 ("meter_id", "unknown"), ("unit", "bytes"), ("occurred_at", "2026-02-30T00:00:00Z"),
                 ("occurred_at", "2026-11-03T00:00:00+00:00"), ("prompt", "private value")]
        for field, value in cases:
            with self.subTest(field=field, value=value), self.assertRaises(Problem) as ctx:
                validate_batch({"events": [events()[0], events()[1] | {field: value}]}, SOURCE)
            self.assertIn((1, field), [(e["row"], e["field"]) for e in ctx.exception.errors])

    def test_task_and_request_identity(self):
        event = events()[0]
        del event["logical_operation_id"]
        with self.assertRaises(Problem):
            validate_batch({"events": [event]}, SOURCE)
        del event["model_id"]
        source = replace(SOURCE, meters={"api": "request"})
        event.update(unit="request", meter_id="api", quantity=0)
        self.assertEqual(validate_batch({"events": [event]}, source)["events"], [event])

    def test_timestamps_preserve_order_and_normalize_equivalent_instants(self):
        base = "2026-11-01T00:00:00"
        stamps = [base + suffix + "Z" for suffix in ("", ".00000001", ".1", ".11")]
        self.assertEqual(sorted(stamps, key=lambda x: utc(x)[:-1]), stamps)
        self.assertEqual(utc(base+".1000Z"), utc(base+".1Z"))

    def test_manifest_shape_and_interval(self):
        for delta in ({"end_exclusive":manifest()["start"]}, {"partitions":{"main":True}},
                      {"control_quantities":{"bad":0}}, {"control_quantities":{"tasks":-1}},
                      {"closed_through_exclusive":"yesterday"}, {"producer":"forged"}):
            with self.subTest(delta=delta), self.assertRaises(Problem):
                validate_manifest(manifest() | delta, SOURCE)

    def test_close_policy_in_isolation(self):
        base = validate_manifest(manifest(), SOURCE)
        result = evaluate_close(base, ("main",), {"main":5}, {"tasks":5}, [])
        self.assertEqual(result["state"], "closed")
        retired = evaluate_close(base, ("main",), {"main": 5, "retired": 1}, {"tasks": 6}, [])
        self.assertIn("partition_coverage", retired["reasons"])
        altered = base | {"closed_through_exclusive":base["start"], "control_quantities":{"tasks":0}}
        result = evaluate_close(altered, ("main","extra"), {"main":4}, {"tasks":4}, ["rejected_rows"])
        self.assertEqual(set(result["reasons"]), {"partition_count","partition_coverage","short_watermark",
                                                  "control_quantity","rejected_rows"})
