# ============================================
# 重试策略 (Retry Policy)
# ============================================

import asyncio
import logging
import random
from typing import Any, Callable, Optional, Type

logger = logging.getLogger(__name__)


class RetryPolicy:
    """
    重试策略

    - 指数退避 (Exponential Backoff)
    - 抖动 (Jitter) 防止惊群效应
    - 可配置重试条件和最大次数
    """

    def __init__(
        self,
        max_retries: int = 3,
        base_delay: float = 1.0,
        max_delay: float = 30.0,
        exponential_base: float = 2.0,
        jitter: bool = True,
        retryable_exceptions: tuple[Type[Exception], ...] | None = None,
    ):
        self.max_retries = max_retries
        self.base_delay = base_delay
        self.max_delay = max_delay
        self.exponential_base = exponential_base
        self.jitter = jitter
        self.retryable_exceptions = retryable_exceptions or (
            ConnectionError,
            TimeoutError,
            OSError,
        )

    def _calculate_delay(self, attempt: int) -> float:
        """计算退避延迟"""
        delay = min(
            self.base_delay * (self.exponential_base ** attempt),
            self.max_delay,
        )
        if self.jitter:
            delay = delay * (0.5 + random.random())
        return delay

    def _is_retryable(self, exception: Exception) -> bool:
        """判断异常是否可重试"""
        return isinstance(exception, self.retryable_exceptions)

    async def execute(
        self,
        func: Callable,
        *args,
        on_retry: Optional[Callable[[int, Exception], Any]] = None,
        **kwargs,
    ) -> Any:
        """
        带重试策略的执行

        Args:
            func: 要执行的异步函数
            on_retry: 每次重试时的回调
        """
        last_exception: Exception | None = None

        for attempt in range(self.max_retries + 1):
            try:
                return await func(*args, **kwargs)
            except Exception as e:
                last_exception = e

                if attempt == self.max_retries or not self._is_retryable(e):
                    raise

                delay = self._calculate_delay(attempt)
                logger.warning(
                    f"Retry {attempt + 1}/{self.max_retries} after {delay:.1f}s: {e}"
                )

                if on_retry:
                    on_retry(attempt + 1, e)

                await asyncio.sleep(delay)

        raise last_exception  # type: ignore
