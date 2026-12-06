from decimal import Decimal, ROUND_HALF_UP

import numpy as np
from fastapi import HTTPException
from sklearn.linear_model import ElasticNet
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler

FEATURES = ("opening_pct", "head_cm", "opening_x_head")
MIN_SAMPLES = 20


def design(rows):
    return np.asarray([
        [row["opening_pct"], row["head_cm"], row["opening_pct"] * row["head_cm"]]
        for row in rows
    ], dtype=float)


def estimator():
    return Pipeline([
        ("scale", StandardScaler()),
        ("regress", ElasticNet(alpha=0.025, l1_ratio=0.45, max_iter=20_000, tol=1e-7)),
    ])


def fit(rows, turns):
    if len(rows) < MIN_SAMPLES:
        raise HTTPException(409, "该支渠早于交换时段的有效量测不足 20 条")
    values = design(rows)
    requests = design(turns)
    if any(np.unique(values[:, column]).size < 3 for column in (0, 1)):
        raise HTTPException(409, "开度和水头各需要至少三种历史读数")
    if np.any(requests[:, :2] < values[:, :2].min(axis=0)) or np.any(requests[:, :2] > values[:, :2].max(axis=0)):
        raise HTTPException(409, "申请班次的水头或闸门开度超出该支渠量测范围")
    observed = np.asarray([row["flow_lps"] for row in rows])
    split = len(rows) * 4 // 5
    benchmark = estimator().fit(values[:split], observed[:split])
    error = np.abs(benchmark.predict(values[split:]) - observed[split:]).mean()
    reference = np.abs(np.median(observed[:split]) - observed[split:]).mean()
    full = estimator().fit(values, observed)
    return full.predict(requests), float(error), float(reference), full.named_steps["regress"].coef_.tolist()


def volume_m3(turn, predicted_lps):
    seconds = (turn["ends_at"] - turn["starts_at"]).total_seconds()
    volume = Decimal(str(float(predicted_lps) * seconds / 1000)).quantize(
        Decimal("0.01"), rounding=ROUND_HALF_UP
    )
    if volume <= 0:
        raise HTTPException(409, "量测模型估算的可交割体积不为正")
    return volume
