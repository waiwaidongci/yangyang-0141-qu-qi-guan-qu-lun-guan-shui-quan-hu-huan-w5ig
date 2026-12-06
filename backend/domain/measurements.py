import hashlib
import json

from fastapi import HTTPException


def record_observation(conn, data):
    if not conn.execute("SELECT 1 FROM canal_branches WHERE code=%s FOR UPDATE", (data.canal_code,)).fetchone():
        raise HTTPException(404, "没有对应支渠，无法归档量测")
    return conn.execute(
        """
        INSERT INTO flow_observations(sample_code, canal_code, observed_at, opening_pct, head_cm, flow_lps, ticket_ref)
        VALUES (%(sample_code)s, %(canal_code)s, %(observed_at)s, %(opening_pct)s, %(head_cm)s, %(flow_lps)s, %(ticket_ref)s)
        RETURNING *
        """, data.model_dump()
    ).fetchone()


def history(conn, canal_code, before=None):
    return conn.execute(
        """
        SELECT * FROM flow_observations
        WHERE canal_code=%s AND observed_at < COALESCE(%s::timestamptz, 'infinity'::timestamptz)
        ORDER BY observed_at, sample_code
        """, (canal_code, before)
    ).fetchall()


def fingerprint(history_rows):
    """Identify the exact ordered calibration cohort and feature/target values."""
    records = [
        (row["sample_code"], row["observed_at"].isoformat(), row["opening_pct"], row["head_cm"], row["flow_lps"])
        for row in history_rows
    ]
    return hashlib.sha256(json.dumps(records, separators=(",", ":")).encode()).hexdigest()
