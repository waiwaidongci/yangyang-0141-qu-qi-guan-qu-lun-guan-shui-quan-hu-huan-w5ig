from typing import Literal
from uuid import UUID, uuid4

from fastapi import APIRouter, Depends, HTTPException
from psycopg.types.json import Jsonb

from foundation.auth import require
from foundation.db import transaction

JobStatus = Literal["queued", "completed", "failed"]
router = APIRouter(prefix="/jobs", tags=["work queue"])


def enqueue(conn, kind, payload):
    key = uuid4()
    conn.execute(
        "INSERT INTO worker_jobs (id, kind, payload) VALUES (%s, %s, %s)",
        (key, kind, Jsonb(payload)),
    )
    return str(key)


@router.get("/{job_id}")
def read_job(job_id: UUID, actor=Depends(require("operator", "reviewer"))):
    with transaction() as conn:
        job = conn.execute(
            "SELECT id, kind, status, result, error, created_at, completed_at FROM worker_jobs WHERE id=%s",
            (job_id,),
        ).fetchone()
    if not job:
        raise HTTPException(404, "找不到这项计算")
    return job
