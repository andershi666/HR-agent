# ============================================
# 用户确认处理器
# 管理 AI 操作的用户确认流程
# ============================================

import json
import logging
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timedelta
from typing import Any, Optional

import redis.asyncio as aioredis

logger = logging.getLogger(__name__)


@dataclass
class ConfirmationRequest:
    """确认请求"""
    request_id: str
    action: str                       # 操作名称
    detail: dict[str, Any]            # 操作详情
    prompt: str                       # 展示给用户的确认文本
    session_id: str                   # 关联会话
    employee_id: str                  # 操作人
    created_at: datetime = field(default_factory=datetime.now)
    expires_at: datetime = field(default_factory=lambda: datetime.now() + timedelta(minutes=5))
    status: str = "pending"           # pending/confirmed/rejected/expired

    def to_dict(self) -> dict[str, Any]:
        return {
            "request_id": self.request_id,
            "action": self.action,
            "detail": self.detail,
            "prompt": self.prompt,
            "session_id": self.session_id,
            "status": self.status,
            "created_at": self.created_at.isoformat(),
            "expires_at": self.expires_at.isoformat(),
        }


class ConfirmationHandler:
    """
    用户确认处理器

    - 创建确认请求
    - 等待用户确认/拒绝
    - 超时自动取消
    - 支持通过 SSE 推送确认请求到前端
    """

    CONFIRM_TTL = 300                 # 确认请求有效期 5 分钟

    def __init__(self, redis_url: str = "redis://localhost:6379/1"):
        self.redis_url = redis_url
        self._redis: Optional[aioredis.Redis] = None

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
        return self._redis

    async def create_request(
        self,
        action: str,
        detail: dict[str, Any],
        prompt_template: str,
        session_id: str,
        employee_id: str,
    ) -> ConfirmationRequest:
        """
        创建确认请求

        Args:
            action: 操作名称
            detail: 操作详情（用于渲染 prompt 模板变量）
            prompt_template: 确认提示模板（支持 {variable} 变量）
            session_id: 关联会话
            employee_id: 操作人
        """
        # 渲染 prompt 模板
        prompt = prompt_template.format(**detail)

        request = ConfirmationRequest(
            request_id=str(uuid.uuid4()),
            action=action,
            detail=detail,
            prompt=prompt,
            session_id=session_id,
            employee_id=employee_id,
        )

        # 存储到 Redis
        redis = await self._get_redis()
        key = f"confirm:{request.request_id}"
        await redis.set(key, json.dumps(request.to_dict(), ensure_ascii=False), ex=self.CONFIRM_TTL)

        logger.info(
            f"Created confirmation request: {request.request_id}, "
            f"action={action}, employee={employee_id}"
        )

        return request

    async def confirm(self, request_id: str) -> bool:
        """用户确认操作"""
        return await self._update_status(request_id, "confirmed")

    async def reject(self, request_id: str) -> bool:
        """用户拒绝操作"""
        return await self._update_status(request_id, "rejected")

    async def get_request(self, request_id: str) -> Optional[ConfirmationRequest]:
        """获取确认请求"""
        redis = await self._get_redis()
        key = f"confirm:{request_id}"
        data = await redis.get(key)

        if not data:
            return None

        d = json.loads(data)
        return ConfirmationRequest(
            request_id=d["request_id"],
            action=d["action"],
            detail=d["detail"],
            prompt=d["prompt"],
            session_id=d["session_id"],
            employee_id=d["employee_id"],
            status=d["status"],
            created_at=datetime.fromisoformat(d["created_at"]),
            expires_at=datetime.fromisoformat(d["expires_at"]),
        )

    async def get_pending_requests(self, session_id: str) -> list[ConfirmationRequest]:
        """获取会话的待处理确认请求"""
        redis = await self._get_redis()
        requests = []
        async for key in redis.scan_iter("confirm:*"):
            data = await redis.get(key)
            if data:
                d = json.loads(data)
                if d["session_id"] == session_id and d["status"] == "pending":
                    requests.append(ConfirmationRequest(
                        request_id=d["request_id"],
                        action=d["action"],
                        detail=d["detail"],
                        prompt=d["prompt"],
                        session_id=d["session_id"],
                        employee_id=d["employee_id"],
                        status=d["status"],
                        created_at=datetime.fromisoformat(d["created_at"]),
                        expires_at=datetime.fromisoformat(d["expires_at"]),
                    ))
        return requests

    async def check_status(self, request_id: str) -> str:
        """检查确认状态（用于轮询）"""
        request = await self.get_request(request_id)
        if request is None:
            return "expired"
        return request.status

    async def wait_for_confirmation(
        self, request_id: str, timeout: float = 120.0, poll_interval: float = 2.0
    ) -> str:
        """
        等待用户确认（轮询方式）

        Returns:
            "confirmed" / "rejected" / "expired" / "timeout"
        """
        import asyncio

        elapsed = 0.0
        while elapsed < timeout:
            status = await self.check_status(request_id)
            if status in ("confirmed", "rejected"):
                return status
            if status == "expired":
                return "expired"
            await asyncio.sleep(poll_interval)
            elapsed += poll_interval

        return "timeout"

    async def _update_status(self, request_id: str, status: str) -> bool:
        """更新确认状态"""
        redis = await self._get_redis()
        key = f"confirm:{request_id}"
        data = await redis.get(key)

        if not data:
            logger.warning(f"Confirmation request not found: {request_id}")
            return False

        d = json.loads(data)
        if d["status"] != "pending":
            logger.warning(
                f"Confirmation request {request_id} already {d['status']}"
            )
            return False

        d["status"] = status
        await redis.set(key, json.dumps(d, ensure_ascii=False), ex=self.CONFIRM_TTL)

        logger.info(f"Confirmation {request_id}: {status}")
        return True

    async def health_check(self) -> bool:
        try:
            redis = await self._get_redis()
            return await redis.ping()
        except Exception:
            return False

    async def close(self):
        if self._redis:
            await self._redis.close()
