from fastapi import HTTPException


def branches(conn):
    return conn.execute("SELECT * FROM canal_branches ORDER BY code").fetchall()


def plots(conn, canal_code):
    return conn.execute(
        "SELECT * FROM irrigated_plots WHERE canal_code=%s ORDER BY code", (canal_code,)
    ).fetchall()


def canal_turns(conn, canal_code):
    return conn.execute(
        """
        SELECT t.*, COALESCE(c.recipient_plot, t.plot_code) AS receiving_plot, c.exchange_code
        FROM gate_turns t LEFT JOIN exchanged_turn_claims c ON c.turn_code=t.code
        WHERE t.canal_code=%s ORDER BY t.starts_at, t.code
        """, (canal_code,)
    ).fetchall()


def get_turn(conn, code):
    turn = conn.execute("SELECT * FROM gate_turns WHERE code=%s", (code,)).fetchone()
    if turn is None:
        raise HTTPException(404, f"找不到闸门班次 {code}")
    return turn


def schedule_turn(conn, data):
    canal = conn.execute(
        "SELECT code FROM canal_branches WHERE code=%s FOR UPDATE", (data.canal_code,)
    ).fetchone()
    if canal is None:
        raise HTTPException(404, "找不到支渠")
    matches = conn.execute(
        "SELECT 1 FROM irrigated_plots WHERE code=%s AND canal_code=%s", (data.plot_code, data.canal_code)
    ).fetchone()
    if matches is None:
        raise HTTPException(409, "地块水票不属于该支渠")
    conflict = conn.execute(
        "SELECT code FROM gate_turns WHERE canal_code=%s AND starts_at < %s AND ends_at > %s",
        (data.canal_code, data.ends_at, data.starts_at),
    ).fetchone()
    if conflict:
        raise HTTPException(409, f"闸门时段与 {conflict['code']} 重叠")
    return conn.execute(
        """
        INSERT INTO gate_turns(code, canal_code, plot_code, starts_at, ends_at, opening_pct, head_cm)
        VALUES (%(code)s, %(canal_code)s, %(plot_code)s, %(starts_at)s, %(ends_at)s, %(opening_pct)s, %(head_cm)s)
        RETURNING *
        """, data.model_dump()
    ).fetchone()
