from fastapi import HTTPException

from domain.exchange_agreement import agreement, require_draft, turns_for
from domain.gate_model import FEATURES, fit, volume_m3
from domain.measurements import fingerprint, history
from foundation.jobs import enqueue


def queue_forecast(conn, code):
    row = agreement(conn, code, lock=True)
    require_draft(row)
    latest = row["forecast_job_id"]
    if latest:
        status = conn.execute("SELECT status FROM worker_jobs WHERE id=%s", (latest,)).fetchone()
        if status["status"] == "queued":
            return {"exchange_code": code, "job_id": str(latest)}
    new_job = enqueue(conn, "calibrate_exchange", {"exchange_code": code})
    conn.execute("UPDATE turn_exchanges SET forecast_job_id=%s WHERE code=%s", (new_job, code))
    return {"exchange_code": code, "job_id": new_job}


def forecast_row(conn, code):
    return conn.execute("SELECT * FROM exchange_forecasts WHERE exchange_code=%s", (code,)).fetchone()


def calibration_cohort(conn, turns):
    canal = turns[0]["canal_code"]
    conn.execute("SELECT code FROM canal_branches WHERE code=%s FOR UPDATE", (canal,))
    return history(conn, canal, min(turn["starts_at"] for turn in turns))


def estimate_exchange(conn, payload):
    code = payload["exchange_code"]
    row = agreement(conn, code, lock=True)
    require_draft(row)
    turns = turns_for(conn, row)
    cohort = calibration_cohort(conn, turns)
    rates, error, baseline, coefficients = fit(cohort, turns)
    volumes = [volume_m3(turn, rate) for turn, rate in zip(turns, rates)]
    cohort_hash = fingerprint(cohort)
    forecast = conn.execute(
        """
        INSERT INTO exchange_forecasts(exchange_code, job_id, offered_m3, requested_m3,
                                       holdout_mae_lps, holdout_reference_mae_lps, sample_count, sample_sha256)
        VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
        ON CONFLICT (exchange_code) DO UPDATE SET
            job_id=EXCLUDED.job_id, offered_m3=EXCLUDED.offered_m3, requested_m3=EXCLUDED.requested_m3,
            holdout_mae_lps=EXCLUDED.holdout_mae_lps, holdout_reference_mae_lps=EXCLUDED.holdout_reference_mae_lps,
            sample_count=EXCLUDED.sample_count, sample_sha256=EXCLUDED.sample_sha256, recalculated_at=now()
        RETURNING recalculated_at
        """, (code, row["forecast_job_id"], *volumes, error, baseline, len(cohort), cohort_hash)
    ).fetchone()
    return {
        "exchange_code": code,
        "algorithm": "ElasticNet",
        "standardized_coefficients": dict(zip(FEATURES, coefficients)),
        "holdout_mae_lps": error,
        "holdout_reference_mae_lps": baseline,
        "sample_count": len(cohort),
        "sample_sha256": cohort_hash,
        "recalculated_at": forecast["recalculated_at"].isoformat(),
        "turns": [
            {"code": turn["code"], "predicted_lps": round(float(rate), 4), "volume_m3": float(volume)}
            for turn, rate, volume in zip(turns, rates, volumes)
        ],
    }


def approved_forecast(conn, row, turns):
    forecast = forecast_row(conn, row["code"])
    if not forecast or forecast["job_id"] != row["forecast_job_id"]:
        raise HTTPException(409, "最新交割预测尚未产出")
    if forecast["holdout_mae_lps"] > forecast["holdout_reference_mae_lps"]:
        raise HTTPException(409, "模型在最近留出期未达到对照误差要求")
    if forecast["sample_sha256"] != fingerprint(calibration_cohort(conn, turns)):
        raise HTTPException(409, "量测凭据已变化，请重算交割预测")
    return forecast
