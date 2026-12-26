"""One receipt and its durable validation outcome commit atomically."""
import json
from collections import Counter
from datetime import datetime, timezone
from uuid import uuid4

from ._validation import (Problem, canonical, evaluate_close, fingerprint, utc,
                          validate_batch, validate_manifest)

SCOPE = "workspace=? AND stream=?"


def wall_time():
    return datetime.now(timezone.utc)


def job_by_id(tx, job_id):
    row = tx.query(f"SELECT * FROM evidence_job WHERE {SCOPE} AND job_id=?", job_id).fetchone()
    if row is None:
        raise Problem(404, "job_not_found")
    return row


def reject_times(body):
    # No rows from a rejected batch are committed. Cover every discarded row.
    times = set()
    for row in body["events"]:
        try:
            times.add(utc(row["occurred_at"])[:-1])
        except (KeyError, TypeError, ValueError):
            return [None]
    return sorted(times)


def store_gap(tx, seq, occurred, reason):
    tx.query("INSERT INTO evidence_gap(workspace,stream,job_seq,occurred,reason) VALUES (?,?,?,?,?)",
             seq, occurred, reason)


def apply_batch(tx, seq, events):
    counts = {"accepted": 0, "identical": 0, "conflicting": 0}
    for event in events:
        key, payload = canonical(event["event_id"]), canonical(event)
        existing = tx.query(f"SELECT payload, occurred FROM usage_event WHERE {SCOPE} AND event_key=?",
                            key).fetchone()
        occurred = event["occurred_at"][:-1]
        if existing is None:
            tx.query("INSERT INTO usage_event(workspace,stream,event_key,first_seq,occurred,payload,payload_hash) "
                     "VALUES (?,?,?,?,?,?,?)", key, seq, occurred, payload, fingerprint(event))
            counts["accepted"] += 1
        elif existing["payload"] == payload:
            counts["identical"] += 1
        else:
            for instant in {existing["occurred"], occurred}:
                store_gap(tx, seq, instant, "conflicting_event")
            counts["conflicting"] += 1
    return counts


def measure(tx, manifest, source, seq, close_policy):
    start, end = manifest["start"][:-1], manifest["end_exclusive"][:-1]
    counts = {p: 0 for p in source.partitions}
    quantities = Counter()
    for row in tx.query(f"SELECT payload FROM usage_event WHERE {SCOPE} AND occurred>=? AND occurred<? "
                        "AND first_seq<=?", start, end, seq):
        event = json.loads(row["payload"])
        counts[event["partition_id"]] = counts.get(event["partition_id"], 0) + 1
        quantities[event["meter_id"]] += event["quantity"]
    gaps = tx.query(f"SELECT DISTINCT reason FROM evidence_gap WHERE {SCOPE} AND job_seq<=? "
                    "AND (occurred IS NULL OR (occurred>=? AND occurred<?))", seq, start, end)
    return close_policy(manifest, source.partitions, counts, dict(quantities), [r["reason"] for r in gaps])


class Evidence:
    def __init__(self, database, clock=wall_time, *, close_policy=evaluate_close):
        self.database = database
        self.clock = clock
        self.close_policy = close_policy

    def _submit(self, source, kind, key, body, validate):
        if not isinstance(key, str) or not key.strip() or len(key) > 255 or "\x00" in key:
            raise Problem(422, "idempotency_key_required", [{"field": "Idempotency-Key"}])
        try:
            digest = fingerprint(body)
        except (TypeError, ValueError, RecursionError):
            raise Problem(422, "invalid_json") from None
        now = self.clock()
        timestamp = int(now.timestamp())
        with self.database.transaction(source, write=True) as tx:
            existing = tx.query(f"SELECT * FROM evidence_job WHERE {SCOPE} AND kind=? AND request_key=?",
                                kind, key).fetchone()
            if existing and existing["expires_at"] > timestamp:
                if existing["fingerprint"] != digest:
                    raise Problem(409, "idempotency_conflict")
                if existing["receipt_status"] == 422:
                    prior = json.loads(existing["result"])
                    raise Problem(422, prior["code"], prior["errors"])
                return {"job_id": existing["job_id"]}
            error = None
            try:
                payload = validate(body, source)
            except Problem as exc:
                if exc.status != 422:
                    raise
                error = exc
                # Never persist invalid raw rows, even as a job payload.
                payload = {}
            if existing:
                tx.query(f"UPDATE evidence_job SET request_key=NULL WHERE {SCOPE} AND seq=?", existing["seq"])
            seq = tx.query(f"SELECT COALESCE(MAX(seq),0)+1 AS n FROM evidence_job WHERE {SCOPE}").fetchone()["n"]
            job_id = str(uuid4())
            result = {"code": error.code, "errors": error.errors} if error else {}
            tx.query("INSERT INTO evidence_job(workspace,stream,seq,job_id,producer,kind,received_at,"
                     "request_key,expires_at,fingerprint,payload,state,result,receipt_status) "
                     "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)",
                     seq, job_id, source.producer, kind, now.isoformat().replace("+00:00", "Z"), key,
                     timestamp + 7 * 86400, digest, canonical(payload), "failed" if error else "queued",
                     canonical(result), 422 if error else 202)
            if error and error.code == "invalid_rows":
                for instant in reject_times(body):
                    store_gap(tx, seq, instant, "rejected_rows")
        if error:
            raise error
        return {"job_id": job_id}

    def submit_batch(self, source, key, body):
        return self._submit(source, "batch", key, body, validate_batch)

    def submit_manifest(self, source, key, body):
        return self._submit(source, "manifest", key, body, validate_manifest)

    def process_next(self, source):
        with self.database.transaction(source, write=True) as tx:
            job = tx.query(f"SELECT * FROM evidence_job WHERE {SCOPE} AND state='queued' "
                           "ORDER BY seq LIMIT 1").fetchone()
            if job is None:
                return False
            seq = job["seq"]
            payload = json.loads(job["payload"])
            state = "succeeded"
            try:
                if job["producer"] != source.producer:
                    raise Problem(403, "producer_revoked")
                if job["kind"] == "batch":
                    events = validate_batch(payload, source)["events"]
                    result = apply_batch(tx, seq, events)
                    if result["conflicting"]:
                        state = "partial"
                else:
                    manifest = validate_manifest(payload, source)
                    result = measure(tx, manifest, source, seq, self.close_policy)
                    if result["state"] == "closed":
                        result["snapshot_id"] = job["job_id"]
                    else:
                        state = "partial"
            except Problem as exc:
                result = {"code": exc.code, "errors": exc.errors}
                state = "failed"
                if job["kind"] == "batch":
                    for instant in reject_times(payload):
                        store_gap(tx, seq, instant, exc.code)
            if job["kind"] == "manifest":
                tx.query("INSERT INTO usage_period(workspace,stream,start_at,end_at,manifest_seq) VALUES "
                         "(?,?,?,?,?) ON CONFLICT(workspace,stream,start_at,end_at) DO UPDATE SET "
                         "manifest_seq=excluded.manifest_seq", payload["start"], payload["end_exclusive"], seq)
            tx.query(f"UPDATE evidence_job SET state=?,result=? WHERE {SCOPE} AND seq=?",
                     seq, before_scope=(state, canonical(result)))
        return True

    def job(self, source, job_id):
        with self.database.transaction(source) as tx:
            row = job_by_id(tx, job_id)
            receipt = {k: row[k] for k in ("job_id", "kind", "received_at", "producer", "state")}
            if row["kind"] == "manifest":
                receipt["manifest"] = json.loads(row["payload"])
            return {**receipt, "result": json.loads(row["result"])}

    def period(self, source, start, end):
        try:
            start, end = utc(start), utc(end)
            if start[:-1] >= end[:-1]:
                raise ValueError()
        except (ValueError, TypeError):
            raise Problem(422, "invalid_interval") from None
        with self.database.transaction(source) as tx:
            row = tx.query("SELECT j.* FROM evidence_job j JOIN usage_period p USING(workspace,stream) "
                           "WHERE j.workspace=? AND j.stream=? AND p.start_at=? AND p.end_at=? "
                           "AND j.seq=p.manifest_seq", start, end).fetchone()
            if not row:
                return {"state": "incomplete", "reasons": ["missing_manifest"]}
            manifest = json.loads(row["payload"])
            result = measure(tx, manifest, source, 2**63 - 1, self.close_policy)
            prior = json.loads(row["result"])
            reasons = set(result["reasons"]) | set(prior.get("reasons", []))
            if row["state"] == "failed":
                reasons.add(prior["code"])
            if tx.query(f"SELECT 1 FROM evidence_job WHERE {SCOPE} AND state='queued' LIMIT 1").fetchone():
                reasons.add("validation_pending")
            result.update(state="incomplete" if reasons else "closed", reasons=sorted(reasons))
            if not reasons:
                result["snapshot_id"] = row["job_id"]
            return result

    def snapshot_events(self, source, snapshot_id):
        """Stream immutable rows of one previously closed version for a downstream replay."""
        with self.database.transaction(source) as tx:
            job = job_by_id(tx, snapshot_id)
            if job["kind"] != "manifest" or job["state"] != "succeeded":
                raise Problem(409, "snapshot_unavailable")
            manifest = json.loads(job["payload"])
            rows = tx.query(f"SELECT payload FROM usage_event WHERE {SCOPE} AND first_seq<=? "
                            "AND occurred>=? AND occurred<? ORDER BY occurred,event_key",
                            job["seq"], manifest["start"][:-1], manifest["end_exclusive"][:-1])
            for row in rows:
                yield json.loads(row["payload"])
