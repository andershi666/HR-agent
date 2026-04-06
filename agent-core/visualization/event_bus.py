# ============================================
# SSE 事件总线
# 实时推送工具执行状态到前端
# ============================================

import asyncio
import json
import logging
from collections import defaultdict
from typing import Any, AsyncGenerator

import redis.asyncio as aioredis

from .event_types import EventType, ToolEvent, ConfirmationEvent

logger = logging.getLogger(__name__)


class SSEEventBus:
    """
    SSE 事件总线

    - 使用 Redis Pub/Sub 实现多实例间的事件广播
    - 每个 session_id 对应一个 Redis channel
    - 支持 SSE (Server-Sent Events) 长连接推送
    """

    CHANNEL_PREFIX = "sse:session:"

    def __init__(self, redis_url: str = "redis://localhost:6379/2"):
        self.redis_url = redis_url
        self._redis: aioredis.Redis | None = None

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
        return self._redis

    def _channel(self, session_id: str) -> str:
        return f"{self.CHANNEL_PREFIX}{session_id}"

    def _format_sse(self, data: dict[str, Any]) -> str:
        """格式化为 SSE 协议文本"""
        json_str = json.dumps(data, ensure_ascii=False)
        return f"data: {json_str}\n\n"

    # ============================================
    # 事件发送
    # ============================================

    async def emit_tool_start(self, session_id: str, tool_name: str, description: str):
        """发送工具开始事件"""
        event = ToolEvent(
            event_type=EventType.TOOL_START,
            tool_name=tool_name,
            session_id=session_id,
            description=description,
        )
        await self._publish(session_id, event.to_dict())
        logger.debug(f"Tool start: {tool_name} in session {session_id}")

    async def emit_tool_progress(
        self, session_id: str, tool_name: str, progress: int, step: str = ""
    ):
        """发送工具进度事件"""
        event = ToolEvent(
            event_type=EventType.TOOL_PROGRESS,
            tool_name=tool_name,
            session_id=session_id,
            progress=progress,
            step_description=step,
        )
        await self._publish(session_id, event.to_dict())

    async def emit_tool_complete(
        self, session_id: str, tool_name: str, result_summary: str
    ):
        """发送工具完成事件"""
        event = ToolEvent(
            event_type=EventType.TOOL_COMPLETE,
            tool_name=tool_name,
            session_id=session_id,
            result_summary=result_summary,
        )
        await self._publish(session_id, event.to_dict())
        logger.debug(f"Tool complete: {tool_name} in session {session_id}")

    async def emit_tool_error(
        self, session_id: str, tool_name: str, error: str, suggestion: str = ""
    ):
        """发送工具错误事件"""
        event = ToolEvent(
            event_type=EventType.TOOL_ERROR,
            tool_name=tool_name,
            session_id=session_id,
            error_message=error,
            suggestion=suggestion or "请稍后重试或联系管理员",
        )
        await self._publish(session_id, event.to_dict())

    async def emit_confirmation_request(
        self,
        session_id: str,
        request_id: str,
        action: str,
        prompt: str,
        detail: dict | None = None,
        expires_at: str = "",
    ):
        """发送确认请求事件"""
        event = ConfirmationEvent(
            event_type=EventType.CONFIRMATION_REQUEST,
            request_id=request_id,
            action=action,
            prompt=prompt,
            session_id=session_id,
            detail=detail or {},
            expires_at=expires_at,
        )
        await self._publish(session_id, event.to_dict())

    async def emit_system_message(self, session_id: str, message: str):
        """发送系统消息"""
        await self._publish(session_id, {
            "event": EventType.SYSTEM_MESSAGE.value,
            "message": message,
            "session_id": session_id,
        })

    # ============================================
    # SSE 流式输出
    # ============================================

    async def stream(self, session_id: str) -> AsyncGenerator[str, None]:
        """
        SSE 事件流（供 FastAPI StreamingResponse 使用）

        Usage:
            @router.get("/api/v1/chat/stream")
            async def chat_stream(session_id: str):
                return StreamingResponse(
                    event_bus.stream(session_id),
                    media_type="text/event-stream",
                )
        """
        redis = await self._get_redis()
        channel = self._channel(session_id)
        pubsub = redis.pubsub()

        try:
            await pubsub.subscribe(channel)
            logger.info(f"SSE stream opened: {session_id}")

            # 发送连接成功事件
            yield self._format_sse({
                "event": "connected",
                "session_id": session_id,
            })

            # 持续监听事件
            while True:
                message = await pubsub.get_message(
                    ignore_subscribe_messages=True, timeout=30.0
                )
                if message and message["type"] == "message":
                    yield self._format_sse(json.loads(message["data"]))
                else:
                    # 发送心跳包保持连接
                    yield self._format_sse({
                        "event": "heartbeat",
                        "session_id": session_id,
                    })

        except asyncio.CancelledError:
            logger.info(f"SSE stream closed: {session_id}")
        finally:
            await pubsub.unsubscribe(channel)
            await pubsub.close()

    # ============================================
    # 内部方法
    # ============================================

    async def _publish(self, session_id: str, data: dict[str, Any]):
        """发布事件到 Redis channel"""
        redis = await self._get_redis()
        channel = self._channel(session_id)
        await redis.publish(channel, json.dumps(data, ensure_ascii=False))

    async def health_check(self) -> bool:
        try:
            redis = await self._get_redis()
            return await redis.ping()
        except Exception:
            return False

    async def close(self):
        if self._redis:
            await self._redis.close()
