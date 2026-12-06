from datetime import UTC, datetime, timedelta
from typing import Literal

import jwt
from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field

from foundation.config import JWT_SECRET
from foundation.db import transaction
from foundation.limits import limit_login
from foundation.security import verify_password

router = APIRouter(prefix="/auth", tags=["access"])
bearer = HTTPBearer(auto_error=False)
Role = Literal["operator", "reviewer", "viewer"]


class Credentials(BaseModel):
    email: str = Field(min_length=3, max_length=150)
    password: str = Field(min_length=1, max_length=150)


def require(*roles: Role):
    def actor(credentials: HTTPAuthorizationCredentials | None = Depends(bearer)):
        if credentials is None:
            raise HTTPException(401, "请先登录")
        try:
            claims = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=["HS256"])
            if claims["role"] not in ("operator", "reviewer", "viewer"):
                raise ValueError("Unknown role")
            person = {"id": int(claims["sub"]), "email": claims["email"], "role": claims["role"]}
        except (jwt.InvalidTokenError, KeyError, ValueError):
            raise HTTPException(401, "会话已失效，请重新登录") from None
        if roles and person["role"] not in roles:
            raise HTTPException(403, "当前角色没有这项操作权限")
        return person
    return actor


@router.post("/login", dependencies=[Depends(limit_login)])
def login(credentials: Credentials):
    with transaction() as conn:
        person = conn.execute(
            "SELECT id, email, role, password_hash FROM app_users WHERE email=%s",
            (credentials.email.strip().lower(),),
        ).fetchone()
    fallback = "00" * 16 + "$" + "00" * 32
    password_ok = verify_password(credentials.password, person["password_hash"] if person else fallback)
    if not password_ok or not person:
        raise HTTPException(401, "邮箱或密码不正确")
    person.pop("password_hash")
    now = datetime.now(UTC)
    token = jwt.encode({
        "sub": str(person["id"]),
        "email": person["email"],
        "role": person["role"],
        "iat": now,
        "exp": now + timedelta(hours=8),
    }, JWT_SECRET, algorithm="HS256")
    return {"access_token": token, "token_type": "bearer", "user": person, **person}


@router.get("/me")
def me(person=Depends(require())):
    return person
