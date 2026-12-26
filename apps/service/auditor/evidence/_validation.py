"""Wire validation and pure comparison policies shared by all usage callers."""
import hashlib
import json
import re
from datetime import datetime
from typing import Annotated, Literal

from pydantic import AfterValidator, BaseModel, ConfigDict, Field, ValidationError, field_validator

Id = Annotated[str, Field(min_length=1, max_length=255, pattern=r"\S")]
Count = Annotated[int, Field(ge=0, le=9007199254740991)]
Unit = Literal["input_token", "output_token", "request", "document", "task"]


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def fingerprint(value):
    return hashlib.sha256(canonical(value).encode("ascii")).hexdigest()


def utc(value: str) -> str:
    if not re.fullmatch(r"[0-9]{4}-[0-9]{2}-[0-9]{2}T[0-9]{2}:[0-9]{2}:[0-9]{2}(?:\.[0-9]+)?Z", value):
        raise ValueError("Expected UTC RFC 3339")
    datetime.fromisoformat(value)
    whole, _, fraction = value[:-1].partition(".")
    fraction = fraction.rstrip("0")
    return whole + ("." + fraction if fraction else "") + "Z"


Timestamp = Annotated[str, AfterValidator(utc)]


class Wire(BaseModel):
    model_config = ConfigDict(extra="forbid", strict=True)


class Event(Wire):
    schema_version: Annotated[int, Field(ge=1, le=1)]
    source_id: Id
    partition_id: Id
    event_id: Id
    attempt_id: Id
    customer_id: Id
    subscription_item_id: Id
    meter_id: Id
    unit: Unit
    quantity: Count
    outcome: Literal["succeeded", "failed", "cancelled"]
    occurred_at: Timestamp
    logical_operation_id: Id | None = None
    model_id: Id | None = None

    @field_validator("logical_operation_id", "model_id")
    @classmethod
    def present_id(cls, value):
        if value is None:
            raise ValueError("Omit unused optional IDs")
        return value


class Batch(Wire):
    events: Annotated[list, Field(min_length=1, max_length=1000)]


class Manifest(Wire):
    source_id: Id
    start: Timestamp
    end_exclusive: Timestamp
    closed_through_exclusive: Timestamp
    partitions: dict[Id, Count]
    control_quantities: dict[Id, Annotated[int, Field(ge=0)]] = Field(default_factory=dict)


class Problem(Exception):
    def __init__(self, status, code, errors=()):
        super().__init__(code)
        self.status = status
        self.code = code
        self.errors = list(errors)


def fields(error, row=None):
    issues = []
    for detail in error.errors(include_input=False, include_url=False):
        item = {"field": ".".join(map(str, detail["loc"])) or "body", "reason": detail["type"]}
        if row is not None:
            item["row"] = row
        issues.append(item)
    return issues


def model_value(model, body):
    try:
        return model.model_validate(body)
    except ValidationError as exc:
        raise Problem(422, "invalid_data", fields(exc)) from None


def check_source(raw, source):
    claimed = raw.get("source_id") if isinstance(raw, dict) else None
    if isinstance(claimed, str) and claimed.strip() and claimed != source.source_id:
        raise Problem(403, "source_forbidden")


def validate_batch(body, source):
    batch = model_value(Batch, body)
    events, errors = [], []
    for index, raw in enumerate(batch.events):
        check_source(raw, source)
        try:
            event = Event.model_validate(raw)
        except ValidationError as exc:
            errors.extend(fields(exc, index))
            continue
        checks = [
            (event.partition_id in source.partitions, "partition_id", "unknown_partition"),
            (source.meters.get(event.meter_id) == event.unit, "meter_id", "unmapped_meter_unit"),
            (event.unit != "task" or event.quantity == 1, "quantity", "task_requires_one"),
            (event.unit != "task" or event.logical_operation_id is not None,
             "logical_operation_id", "task_requires_identity"),
        ]
        errors.extend({"row": index, "field": field, "reason": reason}
                      for valid, field, reason in checks if not valid)
        events.append(event.model_dump(exclude_unset=True))
    if errors:
        raise Problem(422, "invalid_rows", errors)
    return {"events": events}


def validate_manifest(body, source):
    check_source(body, source)
    manifest = model_value(Manifest, body)
    if manifest.start[:-1] >= manifest.end_exclusive[:-1]:
        raise Problem(422, "invalid_interval", [{"field": "end_exclusive"}])
    if set(manifest.control_quantities) - source.meters.keys():
        raise Problem(422, "unknown_meter", [{"field": "control_quantities"}])
    return manifest.model_dump()


def evaluate_close(manifest, partitions, counts, quantities, gaps):
    """Compare independent controls to accepted unique rows in [start, end)."""
    reasons = set(gaps)
    if set(manifest["partitions"]) != set(partitions) or counts.keys() - manifest["partitions"].keys():
        reasons.add("partition_coverage")
    if manifest["closed_through_exclusive"][:-1] < manifest["end_exclusive"][:-1]:
        reasons.add("short_watermark")
    for key, expected in manifest["partitions"].items():
        if counts.get(key, 0) != expected:
            reasons.add("partition_count")
    for key, expected in manifest["control_quantities"].items():
        if quantities.get(key, 0) != expected:
            reasons.add("control_quantity")
    return {"state": "incomplete" if reasons else "closed", "reasons": sorted(reasons),
            "unique_rows": sum(counts.values()), "counts": counts, "quantities": quantities}
