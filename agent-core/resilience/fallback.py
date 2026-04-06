# ============================================
# 降级策略 (Fallback Strategy)
# LLM/HR系统不可用时的备选方案
# ============================================

import json
import logging
from typing import Any, Callable, Optional

import redis.asyncio as aioredis

from .circuit_breaker import CircuitOpenError

logger = logging.getLogger(__name__)


class FallbackStrategy:
    """
    降级策略

    - LLM 不可用: 切换备用模型 → 返回缓存回答 → 降级到规则引擎
    - HR 系统不可用: 返回缓存数据 + 过期提示 → 友好错误消息
    """

    def __init__(
        self,
        redis_url: str = "redis://localhost:6379/3",
        cache_ttl: int = 300,  # 缓存 5 分钟
    ):
        self.redis_url = redis_url
        self.cache_ttl = cache_ttl
        self._redis: Optional[aioredis.Redis] = None
        self._fallback_handlers: dict[str, Callable] = {}

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(
                self.redis_url, encoding="utf-8", decode_responses=True
            )
        return self._redis

    def register_fallback(self, service_name: str, handler: Callable):
        """注册降级处理函数"""
        self._fallback_handlers[service_name] = handler

    async def execute_with_fallback(
        self,
        service_name: str,
        primary_func: Callable,
        cache_key: Optional[str] = None,
        *args,
        **kwargs,
    ) -> Any:
        """
        带降级策略的执行

        优先级: 主函数 → 缓存 → 注册的降级处理器 → 默认降级消息
        """
        # 1. 尝试主函数
        try:
            result = await primary_func(*args, **kwargs)
            # 成功则缓存结果
            if cache_key:
                await self._cache_result(cache_key, result)
            return result
        except CircuitOpenError:
            logger.warning(f"Service {service_name} circuit open, using fallback")
        except Exception as e:
            logger.error(f"Service {service_name} error: {e}, using fallback")

        # 2. 尝试缓存
        if cache_key:
            cached = await self._get_cached_result(cache_key)
            if cached is not None:
                logger.info(f"Using cached result for {service_name}")
                return {
                    **cached,
                    "_fallback": True,
                    "_cache_time": cached.get("_cached_at", "unknown"),
                }

        # 3. 尝试注册的降级处理器
        handler = self._fallback_handlers.get(service_name)
        if handler:
            try:
                return await handler(*args, **kwargs)
            except Exception as e:
                logger.error(f"Fallback handler error for {service_name}: {e}")

        # 4. 默认降级消息
        return self._default_fallback_message(service_name)

    async def _cache_result(self, key: str, result: Any):
        """缓存结果"""
        try:
            redis = await self._get_redis()
            cache_data = {**result, "_cached_at": "now"}
            await redis.set(
                f"fallback:{key}",
                json.dumps(cache_data, ensure_ascii=False, default=str),
                ex=self.cache_ttl,
            )
        except Exception as e:
            logger.warning(f"Failed to cache result: {e}")

    async def _get_cached_result(self, key: str) -> Optional[dict]:
        """获取缓存结果"""
        try:
            redis = await self._get_redis()
            data = await redis.get(f"fallback:{key}")
            if data:
                return json.loads(data)
        except Exception as e:
            logger.warning(f"Failed to get cached result: {e}")
        return None

    @staticmethod
    def _default_fallback_message(service_name: str) -> dict:
        """默认降级消息"""
        messages = {
            "llm": {
                "content": "抱歉，AI 服务暂时不可用，已切换到规则模式。如需 AI 服务，请稍后重试。",
                "type": "fallback",
            },
            "attendance": {
                "content": "考勤系统暂时无法访问。数据更新时间可能不是最新的，请稍后再试。",
                "type": "fallback",
                "stale_data_warning": True,
            },
            "salary": {
                "content": "薪资系统暂时无法访问。请联系 HR 部门获取最新薪资信息。",
                "type": "fallback",
            },
        }
        return messages.get(
            service_name,
            {"content": f"{service_name} 服务暂时不可用，请稍后重试。", "type": "fallback"},
        )

    async def health_check(self) -> bool:
        try:
            redis = await self._get_redis()
            return await redis.ping()
        except Exception:
            return False

    async def close(self):
        if self._redis:
            await self._redis.close()
