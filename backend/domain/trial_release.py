from decimal import Decimal, ROUND_HALF_UP

from fastapi import HTTPException

from domain.gate_model import FEATURES, fit, volume_m3
from domain.measurements import fingerprint, history
from foundation.jobs import enqueue


def pending_turns(conn, canal_code):
    """待换班次：本渠仍处于草拟阶段的契约所涉及的两个班次。"""
    return conn.execute(
        """
        SELECT e.code AS exchange_code, e.offered_turn, e.requested_turn,
               t.code, t.plot_code, t.starts_at, t.ends_at, t.opening_pct, t.head_cm
        FROM turn_exchanges e
        JOIN gate_turns t ON t.code IN (e.offered_turn, e.requested_turn)
        WHERE e.phase='draft' AND t.canal_code=%s
        ORDER BY t.starts_at, t.code
        """, (canal_code,)
    ).fetchall()


def drafts_by_exchange(rows):
    grouped = {}
    for row in rows:
        grouped.setdefault(row["exchange_code"], []).append(row)
    return grouped


def choose_opening(rows):
    """从待换班次里挑一个开度：让最多地块能借这次试放判清余量。

    地块数相同再比覆盖的契约数，仍相同取较小开度，保证结果确定。
    """
    drafts = drafts_by_exchange(rows)
    best = None
    for opening in sorted({row["opening_pct"] for row in rows}):
        covered = [turns for turns in drafts.values()
                   if any(turn["opening_pct"] == opening for turn in turns)]
        plots = {turn["plot_code"] for turns in covered for turn in turns}
        score = (len(plots), len(covered), -opening)
        if best is None or score > best[0]:
            best = (score, opening)
    return best[1]


def order_view(order):
    return {
        "canal_code": order["canal_code"],
        "trial_date": order["trial_date"].isoformat(),
        "opening_pct": order["opening_pct"],
        "job_id": str(order["job_id"]),
        "filed_at": order["filed_at"].isoformat(),
    }


def issue_trial_release(conn, canal_code, actor):
    # 同一支渠的试放单通过同一锁序列化；同渠每天开闸前只够试放一次。
    canal = conn.execute(
        "SELECT code FROM canal_branches WHERE code=%s FOR UPDATE", (canal_code,)
    ).fetchone()
    if canal is None:
        raise HTTPException(404, "找不到支渠")
    today = conn.execute("SELECT CURRENT_DATE AS today").fetchone()["today"]
    existing = conn.execute(
        "SELECT * FROM trial_release_orders WHERE canal_code=%s AND trial_date=%s",
        (canal_code, today),
    ).fetchone()
    if existing:
        # 两岗同时提交只领到同一张试放单，领单后不改开度。
        return order_view(existing)
    rows = pending_turns(conn, canal_code)
    if not rows:
        raise HTTPException(409, "该支渠没有待换班次可试放")
    opening = choose_opening(rows)
    job_id = enqueue(conn, "trial_release", {
        "canal_code": canal_code,
        "trial_date": today.isoformat(),
        "opening_pct": opening,
    })
    order = conn.execute(
        """
        INSERT INTO trial_release_orders(canal_code, trial_date, opening_pct, job_id, filed_by)
        VALUES (%s, %s, %s, %s, %s) RETURNING *
        """, (canal_code, today, opening, job_id, actor["id"]),
    ).fetchone()
    return order_view(order)


def run_trial_release(conn, payload):
    canal_code = payload["canal_code"]
    opening = float(payload["opening_pct"])  # 领单后不改开度：以试放单登记的开度为准。
    conn.execute("SELECT code FROM canal_branches WHERE code=%s FOR UPDATE", (canal_code,))
    rows = pending_turns(conn, canal_code)
    if not rows:
        raise HTTPException(409, "该支渠没有待换班次可试放")
    turns = list({row["code"]: row for row in rows}.values())
    # 迟到的量测记录归原单：按执行时同渠全部合格量测拟合。
    cohort = history(conn, canal_code, min(turn["starts_at"] for turn in turns))
    rates, error, baseline, coefficients = fit(cohort, turns)
    volumes = {turn["code"]: volume_m3(turn, rate) for turn, rate in zip(turns, rates)}
    drafts = drafts_by_exchange(rows)
    covered = {
        code: members for code, members in drafts.items()
        if any(turn["opening_pct"] == opening for turn in members)
    }
    plot_codes = sorted({turn["plot_code"] for members in covered.values() for turn in members})
    rights = {}
    if plot_codes:
        for right in conn.execute(
            "SELECT code, balance_m3, minimum_m3 FROM irrigated_plots WHERE code=ANY(%s)",
            (plot_codes,),
        ).fetchall():
            rights[right["code"]] = right
    clarifies = []
    for code in sorted(covered):
        members = covered[code]
        offered = next(turn for turn in members if turn["code"] == turn["offered_turn"])
        requested = next(turn for turn in members if turn["code"] == turn["requested_turn"])
        seconds = (offered["ends_at"] - offered["starts_at"]).total_seconds() \
            + (requested["ends_at"] - requested["starts_at"]).total_seconds()
        band = Decimal(str(error * seconds / 1000)).quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        for own, incoming in ((offered, requested), (requested, offered)):
            right = rights[own["plot_code"]]
            post = right["balance_m3"] - volumes[own["code"]] + volumes[incoming["code"]]
            margin = post - right["minimum_m3"]
            clarifies.append({
                "exchange_code": code,
                "plot_code": own["plot_code"],
                "projected_balance_m3": float(post),
                "minimum_m3": float(right["minimum_m3"]),
                "margin_m3": float(margin),
                "error_band_m3": float(band),
                "stays_above_reserve": margin >= 0,
                "decisive": abs(margin) > band,
            })
    return {
        "canal_code": canal_code,
        "trial_date": payload["trial_date"],
        "opening_pct": opening,
        "algorithm": "ElasticNet",
        "standardized_coefficients": dict(zip(FEATURES, coefficients)),
        "holdout_mae_lps": error,
        "holdout_reference_mae_lps": baseline,
        "sample_count": len(cohort),
        "sample_sha256": fingerprint(cohort),
        "turns": [
            {"code": turn["code"], "opening_pct": turn["opening_pct"],
             "predicted_lps": round(float(rate), 4), "volume_m3": float(volumes[turn["code"]])}
            for turn, rate in zip(turns, rates)
        ],
        "clarifies": sorted(clarifies, key=lambda item: (item["exchange_code"], item["plot_code"])),
    }
