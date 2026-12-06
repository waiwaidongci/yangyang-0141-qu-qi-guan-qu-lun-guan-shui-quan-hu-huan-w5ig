from psycopg import sql

from domain.seed import seed
from foundation.db import transaction
from foundation.security import hash_password

DEMO_PASSWORD = "Demo-Repair-2026"


def load_demo():
    with transaction() as conn:
        conn.execute("SELECT pg_advisory_xact_lock(754313)")
        for role in ("operator", "reviewer", "viewer"):
            email = f"{role}@demo.local"
            if conn.execute("SELECT 1 FROM app_users WHERE email = %s", (email,)).fetchone():
                continue
            conn.execute(
                "INSERT INTO app_users (email, role, password_hash) VALUES (%s, %s, %s)",
                (email, role, hash_password(DEMO_PASSWORD)),
            )
        seed(conn)
        tables = conn.execute(
            "SELECT tablename FROM pg_tables WHERE schemaname = 'public' ORDER BY tablename"
        ).fetchall()
        return {
            table["tablename"]: conn.execute(
                sql.SQL("SELECT count(*) AS total FROM {}").format(sql.Identifier(table["tablename"]))
            ).fetchone()["total"]
            for table in tables
        }
