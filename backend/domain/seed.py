from datetime import datetime, timedelta, timezone


def seed(conn):
    with conn.cursor() as cur:
        cur.executemany(
            "INSERT INTO canal_branches(code,label) VALUES (%s,%s) ON CONFLICT DO NOTHING",
            [("NAN-01", "南埠一支渠"), ("NAN-02", "白石二支渠")],
        )
        cur.executemany(
            """INSERT INTO irrigated_plots(code,canal_code,holder,allocation_m3,minimum_m3,balance_m3)
            VALUES (%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
            [
                ("PLOT-A", "NAN-01", "北埂稻田", 136, 80, 136),
                ("PLOT-B", "NAN-01", "河坪豆田", 120, 90, 120),
                ("PLOT-C", "NAN-01", "水尾试验田", 93, 89, 93),
                ("PLOT-D", "NAN-02", "西堤育秧田", 105, 62, 105),
            ],
        )
        china = timezone(timedelta(hours=8))
        day = datetime(2027, 6, 18, 8, tzinfo=china)
        turns = [
            ("TURN-A", "NAN-01", "PLOT-A", 0, 45, 50, 75),
            ("TURN-B", "NAN-01", "PLOT-B", 60, 40, 40, 65),
            ("TURN-C", "NAN-01", "PLOT-C", 120, 50, 60, 80),
            ("TURN-E", "NAN-01", "PLOT-B", 180, 30, 32, 55),
            ("TURN-D", "NAN-02", "PLOT-D", 60, 40, 40, 65),
        ]
        cur.executemany(
            """INSERT INTO gate_turns(code,canal_code,plot_code,starts_at,ends_at,opening_pct,head_cm)
            VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""",
            [
                (code, canal, plot, day + timedelta(minutes=offset),
                 day + timedelta(minutes=offset + duration), opening, head)
                for code, canal, plot, offset, duration, opening, head in turns
            ],
        )
        data = []
        start = datetime(2026, 6, 1, 7, tzinfo=china)
        for index in range(54):
            opening = 25 + (index * 7) % 49
            head = 48 + (index * 13) % 49
            measured = 1.5 + 0.08 * opening + 0.025 * head + 0.0028 * opening * head
            noise = ((index % 5) - 2) * 0.07
            data.append((f"N1-M{index+1:03}", "NAN-01", start + timedelta(days=index),
                         opening, head, round(measured + noise, 4), f"南埠量水票-{index+1:03}"))
        cur.executemany(
            """INSERT INTO flow_observations(sample_code,canal_code,observed_at,opening_pct,head_cm,flow_lps,ticket_ref)
            VALUES (%s,%s,%s,%s,%s,%s,%s) ON CONFLICT DO NOTHING""", data,
        )
