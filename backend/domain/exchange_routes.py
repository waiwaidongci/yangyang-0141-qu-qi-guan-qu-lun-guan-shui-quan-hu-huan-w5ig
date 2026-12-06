from fastapi import APIRouter, Depends

from domain.canal_forms import CanalCode
from domain.exchange_agreement import agreement, create_agreement, exchanges
from domain.exchange_forms import ConsentInput, ExchangeInput, ReviewInput
from domain.exchange_review import dossier, review
from domain.forecasting import queue_forecast
from domain.party_consents import append_consent
from foundation.auth import require
from foundation.db import transaction

router = APIRouter(prefix="/exchanges", tags=["轮灌换班契约"])


@router.get("")
def exchange_list(actor=Depends(require())):
    with transaction() as conn:
        return exchanges(conn, public=actor["role"] == "viewer")


@router.post("", status_code=201)
def register_exchange(data: ExchangeInput, actor=Depends(require("operator"))):
    with transaction() as conn:
        return create_agreement(conn, data, actor)


@router.get("/{code}")
def exchange_detail(code: CanalCode, actor=Depends(require())):
    with transaction() as conn:
        return dossier(conn, agreement(conn, code), public=actor["role"] == "viewer")


@router.post("/{code}/consents", status_code=201)
def record_consent(code: CanalCode, data: ConsentInput, actor=Depends(require("operator"))):
    with transaction() as conn:
        return append_consent(conn, code, data, actor)


@router.post("/{code}/forecast", status_code=202)
def request_forecast(code: CanalCode, actor=Depends(require("operator", "reviewer"))):
    with transaction() as conn:
        return queue_forecast(conn, code)


@router.post("/{code}/review")
def make_decision(code: CanalCode, data: ReviewInput, actor=Depends(require("reviewer"))):
    with transaction() as conn:
        return review(conn, code, data, actor)
