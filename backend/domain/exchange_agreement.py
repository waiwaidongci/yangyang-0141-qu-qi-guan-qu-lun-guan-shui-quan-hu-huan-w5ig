from fastapi import HTTPException

from domain.canal_registry import get_turn


def agreement(conn, code, *, lock=False):
    sql = "SELECT * FROM turn_exchanges WHERE code=%s"
    row = conn.execute(sql + (" FOR UPDATE" if lock else ""), (code,)).fetchone()
    if row is None:
        raise HTTPException(404, "交换契约不存在")
    return row


def turns_for(conn, row):
    return [get_turn(conn, row[key]) for key in ("offered_turn", "requested_turn")]


def require_draft(row):
    if row["phase"] != "draft":
        raise HTTPException(409, "已审完的契约不得补签或改量测")


def ensure_turns_available(conn, turn_codes):
    claimed = conn.execute(
        "SELECT turn_code FROM exchanged_turn_claims WHERE turn_code=ANY(%s) ORDER BY turn_code LIMIT 1",
        (turn_codes,),
    ).fetchone()
    if claimed:
        raise HTTPException(409, f"班次 {claimed['turn_code']} 已在其他契约中交割")


def create_agreement(conn, data, actor):
    parameters = data.model_dump()
    offered, requested = turns_for(conn, parameters)
    if offered["canal_code"] != requested["canal_code"]:
        raise HTTPException(409, "异渠水权不能互换")
    if offered["plot_code"] == requested["plot_code"]:
        raise HTTPException(409, "同一地块的两个班次无需水权交割")

    # 同一支渠的交割与草拟通过同一锁序列化。
    conn.execute("SELECT code FROM canal_branches WHERE code=%s FOR UPDATE", (offered["canal_code"],))
    existing = conn.execute("SELECT * FROM turn_exchanges WHERE code=%s", (data.code,)).fetchone()
    if existing is not None:
        if all(existing[key] == value for key, value in parameters.items()):
            return existing
        raise HTTPException(409, "契约号已用于不同的交换条款")
    ensure_turns_available(conn, [data.offered_turn, data.requested_turn])
    return conn.execute(
        """
        INSERT INTO turn_exchanges(code, offered_turn, requested_turn, rationale, filed_by)
        VALUES (%(code)s, %(offered_turn)s, %(requested_turn)s, %(rationale)s, %(filed_by)s)
        RETURNING *
        """, {**parameters, "filed_by": actor["id"]}
    ).fetchone()


def exchanges(conn, *, public):
    return conn.execute(
        "SELECT code, offered_turn, requested_turn, phase, reviewed_at FROM turn_exchanges "
        "WHERE (%s = false OR phase='signed') ORDER BY filed_at, code",
        (public,),
    ).fetchall()
