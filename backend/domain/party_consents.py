from fastapi import HTTPException

from domain.exchange_agreement import agreement, require_draft, turns_for


def consents(conn, code):
    return conn.execute(
        "SELECT plot_code, decision, ticket_ref, recorded_at FROM plot_consents "
        "WHERE exchange_code=%s ORDER BY plot_code", (code,)
    ).fetchall()


def append_consent(conn, code, data, actor):
    exchange = agreement(conn, code, lock=True)
    members = {turn["plot_code"] for turn in turns_for(conn, exchange)}
    if data.plot_code not in members:
        raise HTTPException(409, "回执地块并非交换当事方")
    saved = next((row for row in consents(conn, code) if row["plot_code"] == data.plot_code), None)
    if saved:
        if saved["decision"] == data.decision and saved["ticket_ref"] == data.ticket_ref:
            return saved
        raise HTTPException(409, "该地块的决定已固化，需另开契约")
    require_draft(exchange)
    return conn.execute(
        """
        INSERT INTO plot_consents(exchange_code, plot_code, decision, ticket_ref, recorded_by)
        VALUES (%s, %s, %s, %s, %s) RETURNING plot_code, decision, ticket_ref, recorded_at
        """, (code, data.plot_code, data.decision, data.ticket_ref, actor["id"])
    ).fetchone()


def ensure_mutual_agreement(conn, code, eligible):
    approved = {row["plot_code"] for row in consents(conn, code) if row["decision"] == "accepted"}
    if approved != set(eligible):
        raise HTTPException(409, "签发前须取得两个地块各自的书面同意")
