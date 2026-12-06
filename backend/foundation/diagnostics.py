"""Service readiness probes and shared worker heartbeat."""
from pathlib import Path
from time import time

from fastapi import APIRouter, HTTPException
from redis.exceptions import RedisError
from psycopg import OperationalError

from foundation.db import transaction
from foundation.runtime import redis


router = APIRouter(include_in_schema=False)
HEARTBEAT_FILE = Path("/var/lib/workbench/worker-heartbeat")
HEARTBEAT_MAX_AGE = 45


def heartbeat():
    staging = HEARTBEAT_FILE.with_suffix(".new")
    staging.touch()
    staging.replace(HEARTBEAT_FILE)


def worker_is_live():
    try:
        return time() - HEARTBEAT_FILE.stat().st_mtime < HEARTBEAT_MAX_AGE
    except FileNotFoundError:
        return False


@router.get("/health")
@router.get("/api/health")
def health():
    try:
        with transaction() as conn:
            conn.execute("SELECT 1")
        redis.ping()
    except (OperationalError, RedisError):
        raise HTTPException(503, "数据库或 Redis 尚未就绪") from None
    return {"status": "ok"}


@router.get("/api/ready")
def readiness():
    health()
    if not worker_is_live():
        raise HTTPException(503, "计算进程尚未就绪")
    return {"status": "ready", "worker": "live"}
