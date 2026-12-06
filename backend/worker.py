import logging
from time import sleep

from psycopg.types.json import Jsonb

from domain.tasks import JOBS
from foundation.db import transaction
from foundation.diagnostics import HEARTBEAT_FILE, heartbeat

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("worker")


def process_one():
    with transaction() as conn:
        task = conn.execute(
            "SELECT id, kind, payload FROM worker_jobs WHERE status='queued' "
            "ORDER BY created_at, id LIMIT 1 FOR UPDATE SKIP LOCKED"
        ).fetchone()
        if not task:
            return False
        try:
            with conn.transaction():
                result = Jsonb(JOBS[task["kind"]](conn, task["payload"]))
                conn.execute(
                    "UPDATE worker_jobs SET status='completed', result=%s, completed_at=now() WHERE id=%s",
                    (result, task["id"]),
                )
        except Exception as exc:
            log.exception("Job %s (%s) failed", task["id"], task["kind"])
            conn.execute(
                "UPDATE worker_jobs SET status='failed', error=%s, completed_at=now() WHERE id=%s",
                (str(getattr(exc, "detail", exc))[:350], task["id"]),
            )
        return True


def run():
    HEARTBEAT_FILE.unlink(missing_ok=True)
    while True:
        try:
            worked = process_one()
            heartbeat()
            if not worked:
                sleep(0.6)
        except Exception:
            log.exception("Worker loop will retry")
            sleep(2)


if __name__ == "__main__":
    run()
