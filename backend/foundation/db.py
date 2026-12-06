from contextlib import contextmanager
from pathlib import Path

import psycopg
from psycopg.rows import dict_row

from foundation.config import DATABASE_URL


@contextmanager
def transaction():
    with psycopg.connect(DATABASE_URL, row_factory=dict_row, connect_timeout=5) as connection:
        yield connection


def migrate():
    with transaction() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(754312)")
        conn.execute(
            "CREATE TABLE IF NOT EXISTS schema_migrations (filename text PRIMARY KEY, applied_at timestamptz DEFAULT now())"
        )
        for path in sorted(Path(__file__).resolve().parents[1].joinpath("migrations").glob("*.sql")):
            if conn.execute("SELECT 1 FROM schema_migrations WHERE filename = %s", (path.name,)).fetchone():
                continue
            conn.execute(path.read_text(), prepare=False)
            conn.execute("INSERT INTO schema_migrations (filename) VALUES (%s)", (path.name,))
