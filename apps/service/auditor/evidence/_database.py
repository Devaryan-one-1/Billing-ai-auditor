from contextlib import contextmanager
from pathlib import Path

MIGRATIONS = Path(__file__).resolve().parents[2] / "migrations"


class Transaction:
    """Bind the transaction's workspace and stream to every evidence query."""
    def __init__(self, connection, source, placeholder):
        self.connection = connection
        self.scope = (source.workspace, source.stream)
        self.placeholder = placeholder

    def query(self, sql, *args, before_scope=()):
        params = (*before_scope, *self.scope, *args)
        return self.connection.execute(sql.replace("?", self.placeholder), params)


class Postgres:
    def __init__(self, dsn):
        self.dsn = dsn

    @contextmanager
    def transaction(self, source, *, write=False):
        import psycopg
        from psycopg.rows import dict_row

        with psycopg.connect(self.dsn, row_factory=dict_row) as connection:
            if not write:
                connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ, READ ONLY")
            connection.execute("SELECT set_config('auditor.workspace', %s, true), "
                               "set_config('auditor.stream', %s, true)", (source.workspace, source.stream))
            if write:
                # Serialize receipt ordering and publication per stream across all processes.
                connection.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s, 0))",
                                   (str((source.workspace, source.stream)),))
            yield Transaction(connection, source, "%s")


def migrate(dsn):
    import psycopg

    with psycopg.connect(dsn) as connection:
        connection.execute("SELECT pg_advisory_xact_lock(908177361)")
        connection.execute("CREATE TABLE IF NOT EXISTS auditor_migration (version INTEGER PRIMARY KEY)")
        if connection.execute("SELECT 1 FROM auditor_migration WHERE version=1").fetchone():
            return
        for name in ("001_evidence.sql", "001_postgres.sql"):
            connection.execute((MIGRATIONS / name).read_text(encoding="utf-8"))
        connection.execute("INSERT INTO auditor_migration VALUES (1)")
