"""Bound the cost of repeated password verification."""
from hashlib import sha256

from fastapi import HTTPException, Request
from redis.exceptions import RedisError

from foundation.runtime import redis

WINDOW_SECONDS = 60
MAX_ATTEMPTS = 20


def limit_login(request: Request):
    address = request.client.host if request.client else "unknown"
    identity = sha256(address.encode()).hexdigest()
    key = f"workbench:login:{identity}"
    try:
        with redis.pipeline() as pipe:
            attempts, _ = pipe.incr(key).expire(key, WINDOW_SECONDS, nx=True).execute()
    except RedisError:
        raise HTTPException(503, "登录暂不可用，请稍后重试") from None
    if attempts > MAX_ATTEMPTS:
        raise HTTPException(429, "登录请求过多，请稍后重试", headers={"Retry-After": str(WINDOW_SECONDS)})
