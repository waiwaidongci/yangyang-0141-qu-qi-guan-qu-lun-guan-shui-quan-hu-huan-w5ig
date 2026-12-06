"""Convert database conflicts into stable API responses."""
import logging

import psycopg
from fastapi import Request
from fastapi.responses import JSONResponse

log = logging.getLogger("workbench")


def database_conflict(request: Request, exc: psycopg.IntegrityError):
    log.warning("Database rejected %s %s (%s)", request.method, request.url.path, exc.sqlstate)
    return JSONResponse(status_code=409, content={"detail": "记录冲突或不满足业务约束，请刷新后检查输入"})
