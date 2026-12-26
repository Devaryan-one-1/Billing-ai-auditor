import asyncio
import json
import sqlite3
from contextlib import closing, contextmanager
from dataclasses import replace
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlsplit

from auditor.api import create_app
from auditor.config import Sources
from auditor.evidence import Evidence, Source
from auditor.evidence._database import MIGRATIONS, Transaction

ROOT = Path(__file__).resolve().parents[3]
FIXTURE = json.loads((ROOT / "spec/examples/retry-audit.json").read_text())
SOURCE = Source("demo", "UK", "acct_demo", "test", "app", "demo-operator", ("main",), {"tasks": "task"})
OTHER = replace(SOURCE, workspace="other")
SOURCES = Sources([("first", SOURCE), ("second", OTHER), ("third", replace(SOURCE, source_id="other-app"))])


def events():
    return [FIXTURE["event_defaults"] | row for row in FIXTURE["events"]]


def manifest():
    data = FIXTURE["manifest"]
    return {**{k: data[k] for k in ("source_id", "partitions", "closed_through_exclusive")},
            **{k: FIXTURE["scope"][k] for k in ("start", "end_exclusive")}}


class FixedClock:
    now = datetime(2026, 12, 4, 12, tzinfo=timezone.utc)

    def __call__(self):
        return self.now


class OfflineDatabase:
    """Same migration and queries, on a per-test file with no runtime DSN or queue."""
    def __init__(self, path):
        self.path = path
        with closing(self.connect()) as db:
            db.executescript((MIGRATIONS / "001_evidence.sql").read_text())

    def connect(self):
        conn = sqlite3.connect(self.path, isolation_level=None)
        conn.row_factory = sqlite3.Row
        conn.create_collation("C", lambda a, b: (a > b) - (a < b))
        conn.execute("PRAGMA foreign_keys=ON")
        return conn

    @contextmanager
    def transaction(self, source, *, write=False):
        with closing(self.connect()) as conn, conn:
            conn.execute("BEGIN IMMEDIATE" if write else "BEGIN")
            yield Transaction(conn, source, "?")


class LocalAPI:
    """Send real ASGI requests in process, without sockets or a test HTTP dependency."""
    def __init__(self, evidence):
        self.app = create_app(evidence, SOURCES)

    def request(self, method, target, body=None, token="first", key=None):
        url = urlsplit(target)
        headers = [(b"content-type", b"application/json")]
        if token is not None:
            headers.append((b"authorization", ("Bearer " + token).encode()))
        if key is not None:
            headers.append((b"idempotency-key", key.encode()))
        scope = {"type": "http", "asgi": {"version": "3.0", "spec_version": "2.4"}, "http_version": "1.1",
                 "server": ("offline", 80), "client": ("offline", 1), "scheme": "http", "method": method,
                 "path": url.path, "raw_path": url.path.encode(), "query_string": url.query.encode(),
                 "headers": headers, "root_path": ""}
        messages = []
        async def receive():
            return {"type": "http.request", "body": json.dumps(body).encode(), "more_body": False}

        async def send(message):
            messages.append(message)

        asyncio.run(self.app(scope, receive, send))
        start = messages[0]
        value = json.loads(b"".join(m.get("body", b"") for m in messages[1:]))
        return start["status"], value
