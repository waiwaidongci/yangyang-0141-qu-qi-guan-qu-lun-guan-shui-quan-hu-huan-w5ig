from fastapi import HTTPException


def posted_entries(conn, code):
    return conn.execute(
        """
        SELECT l.*, p.minimum_m3 FROM water_ledger_entries l JOIN irrigated_plots p ON p.code=l.plot_code
        WHERE l.exchange_code=%s ORDER BY l.plot_code
        """, (code,)
    ).fetchall()


def post_swap(conn, exchange_code, turns, forecast):
    codes = [turn["plot_code"] for turn in turns]
    rights = conn.execute(
        "SELECT * FROM irrigated_plots WHERE code=ANY(%s) ORDER BY code FOR UPDATE", (codes,)
    ).fetchall()
    by_plot = {right["code"]: right for right in rights}
    volumes = [forecast["offered_m3"], forecast["requested_m3"]]
    entries = []
    for direction, own_turn in enumerate(turns):
        incoming = turns[1 - direction]
        right = by_plot[own_turn["plot_code"]]
        prior = right["balance_m3"]
        debit, credit = volumes[direction], volumes[1 - direction]
        balance = prior - debit + credit
        if balance < right["minimum_m3"]:
            raise HTTPException(409, f"地块 {own_turn['plot_code']} 低于最低保留量 {right['minimum_m3']} m³")
        entries.append((own_turn["plot_code"], own_turn["code"], incoming["code"], prior, debit, credit, balance))

    # 先固定两个受让班次，随后落守恒分录。任一写入失败时整体回滚。
    for plot, _, received, *_ in entries:
        conn.execute(
            "INSERT INTO exchanged_turn_claims(turn_code, exchange_code, recipient_plot) VALUES (%s, %s, %s)",
            (received, exchange_code, plot),
        )
    for entry in entries:
        conn.execute(
            """
            INSERT INTO water_ledger_entries(exchange_code, plot_code, relinquished_turn, received_turn,
                                             prior_m3, debit_m3, credit_m3, post_m3)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s)
            """, (exchange_code, *entry)
        )
        conn.execute("UPDATE irrigated_plots SET balance_m3=%s WHERE code=%s", (entry[-1], entry[0]))
