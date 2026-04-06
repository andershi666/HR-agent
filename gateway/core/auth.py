# -*- coding: utf-8 -*-
"""
认证模块 - JWT 认证与权限校验
"""

import os
from datetime import datetime, timedelta
from typing import Optional

from fastapi import FastAPI, Depends, HTTPException, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from jose import JWTError, jwt

ALGORITHM = "HS256"
JWT_SECRET = os.getenv("JWT_SECRET", "dev_secret_change_in_production")
JWT_EXPIRE_MINUTES = int(os.getenv("JWT_EXPIRE_MINUTES", "1440"))

security = HTTPBearer(auto_error=False)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    to_encode = data.copy()
    expire = datetime.utcnow() + (expires_delta or timedelta(minutes=JWT_EXPIRE_MINUTES))
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=ALGORITHM)


def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)) -> dict:
    if credentials is None:
        raise HTTPException(status_code=401, detail="未提供认证令牌")
    try:
        payload = jwt.decode(credentials.credentials, JWT_SECRET, algorithms=[ALGORITHM])
        return payload
    except JWTError:
        raise HTTPException(status_code=401, detail="无效的认证令牌")


def init_auth(app: FastAPI):
    """注册认证中间件"""
    @app.middleware("http")
    async def auth_middleware(request: Request, call_next):
        # 跳过不需要认证的路径
        skip_paths = {"/health", "/docs", "/openapi.json", "/redoc"}
        if request.url.path in skip_paths:
            return await call_next(request)
        # LobeChat OpenAI 兼容接口 - 跳过 JWT 验证，自行处理 Bearer token
        if request.url.path.startswith("/v1/"):
            return await call_next(request)
        return await call_next(request)
