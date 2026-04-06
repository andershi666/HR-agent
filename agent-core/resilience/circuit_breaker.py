# ============================================
# 熔断器 (Circuit Breaker)
# 防止故障级联扩散
# ============================================

import asyncio
import logging
import time
from enum import Enum
from typing import Any, Callable, Optional

logger = logging.getLogger(__name__)


class CircuitState(Enum):
    """熔断器状态"""
    CLOSED = "closed"        # 正常（关闭状态=允许通过）
    OPEN = "open"            # 熔断（打开状态=拒绝请求）
    HALF_OPEN = "half_open"  # 半开（试探性放行）


class CircuitBreaker:
    """
    熔断器

    状态转换:
    - CLOSED → OPEN: 连续失败次数达到阈值
    - OPEN → HALF_OPEN: 熔断时间到期
    - HALF_OPEN → CLOSED: 试探请求成功
    - HALF_OPEN → OPEN: 试探请求失败
    """

    def __init__(
        self,
        name: str = "default",
        error_threshold: int = 5,          # 连续失败次数阈值
        recovery_timeout: float = 60.0,    # 熔断恢复超时(秒)
        half_open_max_calls: int = 3,      # 半开状态最大试探次数
    ):
        self.name = name
        self.error_threshold = error_threshold
        self.recovery_timeout = recovery_timeout
        self.half_open_max_calls = half_open_max_calls

        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._last_failure_time: float = 0
        self._half_open_calls = 0
        self._lock = asyncio.Lock()

    @property
    def state(self) -> CircuitState:
        """获取当前状态（自动检查是否恢复）"""
        if self._state == CircuitState.OPEN:
            if time.time() - self._last_failure_time >= self.recovery_timeout:
                self._state = CircuitState.HALF_OPEN
                self._half_open_calls = 0
                logger.info(f"Circuit breaker '{self.name}' -> HALF_OPEN")
        return self._state

    async def call(self, func: Callable, *args, **kwargs) -> Any:
        """
        通过熔断器执行函数

        Args:
            func: 要执行的异步函数
            *args, **kwargs: 函数参数

        Returns:
            函数返回值

        Raises:
            CircuitOpenError: 熔断器打开时拒绝请求
        """
        state = self.state

        if state == CircuitState.OPEN:
            raise CircuitOpenError(
                f"Circuit breaker '{self.name}' is OPEN. "
                f"Retry after {self.recovery_timeout}s"
            )

        if state == CircuitState.HALF_OPEN:
            async with self._lock:
                if self._half_open_calls >= self.half_open_max_calls:
                    raise CircuitOpenError(
                        f"Circuit breaker '{self.name}' HALF_OPEN limit reached"
                    )
                self._half_open_calls += 1

        try:
            result = await func(*args, **kwargs)
            await self._on_success()
            return result
        except Exception as e:
            await self._on_failure()
            raise

    async def _on_success(self):
        """请求成功"""
        async with self._lock:
            if self._state == CircuitState.HALF_OPEN:
                self._state = CircuitState.CLOSED
                self._failure_count = 0
                logger.info(f"Circuit breaker '{self.name}' -> CLOSED (recovered)")

    async def _on_failure(self):
        """请求失败"""
        async with self._lock:
            self._failure_count += 1
            self._last_failure_time = time.time()

            if self._failure_count >= self.error_threshold:
                self._state = CircuitState.OPEN
                logger.warning(
                    f"Circuit breaker '{self.name}' -> OPEN "
                    f"(failures: {self._failure_count})"
                )

    def get_status(self) -> dict[str, Any]:
        """获取熔断器状态"""
        return {
            "name": self.name,
            "state": self.state.value,
            "failure_count": self._failure_count,
            "error_threshold": self.error_threshold,
            "recovery_timeout": self.recovery_timeout,
            "last_failure": self._last_failure_time,
        }

    def reset(self):
        """手动重置熔断器"""
        self._state = CircuitState.CLOSED
        self._failure_count = 0
        self._success_count = 0
        self._half_open_calls = 0
        logger.info(f"Circuit breaker '{self.name}' reset to CLOSED")


class CircuitOpenError(Exception):
    """熔断器打开异常"""
    pass
