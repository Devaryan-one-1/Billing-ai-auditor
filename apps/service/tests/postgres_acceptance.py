"""Explicit native PostgreSQL acceptance. Creates a private cluster for this suite."""
import json
import os
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import threading
import time
import unittest
from pathlib import Path
from unittest.mock import patch
from urllib.request import ProxyHandler, Request, build_opener
from uuid import uuid4

from auditor.evidence import Postgres, migrate
from tests.pipeline.test_usage_close import UsageScenarios
from tests.support import FixedClock, ROOT, SOURCE, events


class PostgresUsageTests(UsageScenarios, unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import psycopg

        environment = {k: v for k, v in os.environ.items()
                       if not k.startswith(("PG", "AUDITOR_")) or k == "AUDITOR_TEST_PG_BIN"}
        cls.enterClassContext(patch.dict(os.environ, environment, clear=True))
        cls.psycopg = psycopg
        cls.password = secrets.token_hex(24)
        temp = tempfile.TemporaryDirectory(prefix="auditor-t01-")
        cls.addClassCleanup(temp.cleanup)
        root = Path(temp.name)
        data = root / "pgdata"
        password_file = root / "password"
        password_file.write_text(cls.password, encoding="ascii")
        password_file.chmod(0o600)
        bindir = os.environ.get("AUDITOR_TEST_PG_BIN", os.environ.get("PATH"))
        initdb = shutil.which("initdb", path=bindir)
        pg_ctl = shutil.which("pg_ctl", path=bindir)
        postgres = shutil.which("postgres", path=bindir)
        if not initdb or not pg_ctl or not postgres:
            raise RuntimeError("Set AUDITOR_TEST_PG_BIN to a PostgreSQL bin directory")
        subprocess.run([initdb, "-D", data, "-A", "scram-sha-256", "-U", "postgres",
                        "--pwfile", password_file, "--encoding=UTF8", "--locale=C"],
                       check=True, stdout=subprocess.DEVNULL)
        password_file.unlink()
        if not (data / "PG_VERSION").is_file():
            raise RuntimeError("initdb did not create a cluster. Check its diagnostic output.")
        with socket.socket() as probe:
            probe.bind(("127.0.0.1", 0))
            port = probe.getsockname()[1]
        cls.host = f"127.0.0.1:{port}"
        with (root / "postgres.log").open("wb") as log:
            server = subprocess.Popen([postgres, "-D", data, "-h", "127.0.0.1", "-p", str(port),
                                       "-c", "unix_socket_directories="], stdout=log, stderr=log)

        def stop_cluster():
            if server.poll() is None:
                subprocess.run([pg_ctl, "-D", data, "-m", "fast", "-w", "stop"], capture_output=True)
                if server.poll() is None:
                    server.terminate()
                server.wait(timeout=15)

        cls.addClassCleanup(stop_cluster)
        cls.admin = f"postgresql://postgres:{cls.password}@{cls.host}"
        for _ in range(150):
            if server.poll() is not None:
                raise RuntimeError((root / "postgres.log").read_text(errors="replace"))
            try:
                with psycopg.connect(cls.admin + "/postgres", connect_timeout=1) as db:
                    db.execute(psycopg.sql.SQL("CREATE ROLE auditor_runtime LOGIN PASSWORD {}").format(
                        psycopg.sql.Literal(cls.password)))
                break
            except psycopg.OperationalError:
                time.sleep(0.2)
        else:
            raise RuntimeError("Test PostgreSQL did not become ready")

    def setUp(self):
        dbname = "t01_" + uuid4().hex
        with self.psycopg.connect(self.admin + "/postgres", autocommit=True) as conn:
            conn.execute(self.psycopg.sql.SQL("CREATE DATABASE {}").format(self.psycopg.sql.Identifier(dbname)))
        self.owner_dsn = self.admin + "/" + dbname
        subprocess.run([sys.executable, "-m", "auditor.migrate"], check=True, timeout=20,
                       cwd=ROOT / "apps/service", env=os.environ | {"AUDITOR_MIGRATION_URL": self.owner_dsn})
        migrate(self.owner_dsn)
        self.dsn = f"postgresql://auditor_runtime:{self.password}@{self.host}/{dbname}"
        self.db = Postgres(self.dsn)
        self.clock = FixedClock()
        self.reset_app()

    def test_unscoped_runtime_cannot_read_tenant_rows(self):
        self.run_job(self.batch("first"))
        with self.psycopg.connect(self.dsn) as conn:
            for table in ("usage_event", "evidence_job"):
                self.assertEqual(conn.execute("SELECT count(*) FROM "+table).fetchone()[0], 0)
            with self.assertRaises(self.psycopg.errors.InsufficientPrivilege):
                conn.execute("DELETE FROM usage_event")

    def test_uvicorn_and_worker_process(self):
        import uvicorn

        env = {"AUDITOR_DATABASE_URL":self.dsn, "AUDITOR_DEMO_TOKEN":secrets.token_hex(24),
               "AUDITOR_SOURCES":str(ROOT / "apps/service/sources.example.json")}
        with socket.socket() as listener, patch.dict(os.environ, env):
            listener.bind(("127.0.0.1", 0))
            listener.listen()
            port = listener.getsockname()[1]
            server = uvicorn.Server(uvicorn.Config("auditor.api:app_factory", factory=True, log_level="error"))
            thread = threading.Thread(target=server.run, kwargs={"sockets":[listener]}, daemon=True)
            thread.start()
            try:
                deadline = time.monotonic() + 10
                while not server.started:
                    if not thread.is_alive() or time.monotonic() >= deadline:
                        self.fail("Uvicorn failed to start")
                    time.sleep(0.02)
                headers = {"Authorization":"Bearer "+env["AUDITOR_DEMO_TOKEN"], "Idempotency-Key":"process",
                           "Content-Type":"application/json"}
                request = Request(f"http://127.0.0.1:{port}/v1/usage/batches", headers=headers,
                                  data=json.dumps({"events":events()}).encode())
                with build_opener(ProxyHandler({})).open(request, timeout=5) as response:
                    self.assertEqual(response.status, 202)
                    receipt = json.load(response)
                subprocess.run([sys.executable,"-m","auditor.worker","--once"],
                               cwd=Path(__file__).resolve().parents[1], check=True, timeout=20)
                self.assertEqual(self.evidence.job(SOURCE,receipt["job_id"])["result"]["accepted"], 5)
            finally:
                server.should_exit = True
                thread.join(10)
