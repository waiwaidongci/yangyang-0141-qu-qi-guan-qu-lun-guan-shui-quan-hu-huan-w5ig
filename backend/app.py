import logging
from contextlib import asynccontextmanager

import psycopg
from fastapi import FastAPI

from domain.routes import router as business_router
from foundation.auth import router as access_router
from foundation.bootstrap import load_demo
from foundation.config import SEED_DEMO
from foundation.db import migrate
from foundation.diagnostics import router as probe_router
from foundation.errors import database_conflict
from foundation.jobs import router as queue_router
from foundation.runtime import BrowserHeaders, RequestAudit

logging.basicConfig(level=logging.INFO)
log = logging.getLogger("workbench")


@asynccontextmanager
async def lifespan(app):
    migrate()
    if SEED_DEMO:
        try:
            log.info("Seed counts %s", load_demo())
        except Exception:
            log.exception("Demo seed failed")
    yield


app = FastAPI(title='渠契 · 灌区轮灌水权互换', lifespan=lifespan)
app.add_middleware(BrowserHeaders)
app.add_middleware(RequestAudit)
app.add_exception_handler(psycopg.IntegrityError, database_conflict)
app.include_router(probe_router)
for router in (access_router, queue_router, business_router):
    app.include_router(router, prefix="/api")
