from fastapi import APIRouter, Depends

from domain import canal_registry as registry
from domain.canal_forms import CanalCode, GateTurnInput
from domain.trial_release import issue_trial_release
from foundation.auth import require
from foundation.db import transaction

router = APIRouter(prefix="/canals", tags=["渠系与轮灌时段"])


@router.get("")
def list_branches(actor=Depends(require())):
    with transaction() as conn:
        return registry.branches(conn)


@router.get("/{canal_code}/plots")
def list_plots(canal_code: CanalCode, actor=Depends(require("operator", "reviewer"))):
    with transaction() as conn:
        return registry.plots(conn, canal_code)


@router.get("/{canal_code}/turns")
def list_turns(canal_code: CanalCode, actor=Depends(require())):
    with transaction() as conn:
        return registry.canal_turns(conn, canal_code)


@router.post("/turns", status_code=201)
def post_turn(data: GateTurnInput, actor=Depends(require("operator"))):
    with transaction() as conn:
        return registry.schedule_turn(conn, data)


@router.post("/{canal_code}/trial-releases", status_code=202)
def post_trial_release(canal_code: CanalCode, actor=Depends(require("operator", "reviewer"))):
    with transaction() as conn:
        return issue_trial_release(conn, canal_code, actor)
