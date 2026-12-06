from fastapi import APIRouter

from domain.canal_routes import router as canal_router
from domain.exchange_routes import router as exchange_router
from domain.measurement_routes import router as measurement_router

router = APIRouter()
router.include_router(canal_router)
router.include_router(measurement_router)
router.include_router(exchange_router)
