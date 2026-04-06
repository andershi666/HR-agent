# -*- coding: utf-8 -*-
"""
可观测性模块 - 日志、指标、链路追踪
"""

import logging
import time
from fastapi import FastAPI, Request

logger = logging.getLogger("hr-ai-gateway")


def init_observability(app: FastAPI):
    """注册可观测性中间件"""
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    @app.middleware("http")
    async def observability_middleware(request: Request, call_next):
        start = time.time()
        response = await call_next(request)
        duration = time.time() - start
        logger.info(
            f"{request.method} {request.url.path} - {response.status_code} - {duration:.3f}s"
        )
        response.headers["X-Process-Time"] = str(round(duration, 3))
        return response
