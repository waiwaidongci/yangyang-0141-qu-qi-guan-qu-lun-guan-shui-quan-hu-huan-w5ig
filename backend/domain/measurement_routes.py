from fastapi import APIRouter, Depends

from domain.canal_forms import CanalCode, ObservationInput
from domain.measurements import history, record_observation
from foundation.auth import require
from foundation.db import transaction

router = APIRouter(prefix="/gauges", tags=["水尺量测归档"])


@router.post("/observations", status_code=201)
def new_observation(data: ObservationInput, actor=Depends(require("operator"))):
    with transaction() as conn:
        return record_observation(conn, data)


@router.get("/{canal_code}/observations")
def branch_observations(canal_code: CanalCode, actor=Depends(require("operator", "reviewer"))):
    with transaction() as conn:
        return history(conn, canal_code)
