from fastapi import HTTPException

from domain.exchange_agreement import agreement, ensure_turns_available, turns_for
from domain.forecasting import approved_forecast, forecast_row
from domain.party_consents import consents, ensure_mutual_agreement
from domain.water_ledger import post_swap, posted_entries


def dossier(conn, row, *, public=False):
    if public and row["phase"] != "signed":
        raise HTTPException(404, "尚未发布此契约")
    if public:
        return {
            **{key: row[key] for key in ("code", "offered_turn", "requested_turn", "phase", "reviewed_at")},
            "entries": [
                {key: entry[key] for key in ("plot_code", "relinquished_turn", "received_turn", "debit_m3", "credit_m3")}
                for entry in posted_entries(conn, row["code"])
            ],
        }
    return {
        **row,
        "consents": consents(conn, row["code"]),
        "forecast": forecast_row(conn, row["code"]),
        "entries": posted_entries(conn, row["code"]),
    }


def review(conn, code, data, actor):
    row = agreement(conn, code, lock=True)
    final_phase = "signed" if data.decision == "sign" else "refused"
    if row["phase"] != "draft":
        if row["phase"] == final_phase and row["review_ref"] == data.review_ref:
            return dossier(conn, row)
        raise HTTPException(409, "已审契约不得被改写")
    if final_phase == "signed":
        turns = turns_for(conn, row)
        ensure_mutual_agreement(conn, code, (turn["plot_code"] for turn in turns))
        forecast = approved_forecast(conn, row, turns)
        ensure_turns_available(conn, [turn["code"] for turn in turns])
        post_swap(conn, code, turns, forecast)
    finished = conn.execute(
        """
        UPDATE turn_exchanges SET phase=%s, reviewed_by=%s, reviewed_at=now(), review_ref=%s
        WHERE code=%s RETURNING *
        """, (final_phase, actor["id"], data.review_ref, code)
    ).fetchone()
    return dossier(conn, finished)
