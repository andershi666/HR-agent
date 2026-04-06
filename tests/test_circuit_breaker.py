# -*- coding: utf-8 -*-
"""
熔断器单元测试
"""

import pytest
import asyncio
import time
from datetime import datetime, timedelta

from agent_core.resilience.circuit_breaker import CircuitBreaker, CircuitState, CircuitOpenError


class TestCircuitBreaker:
    """熔断器测试"""

    @pytest.fixture
    def breaker(self):
        return CircuitBreaker(
            name="test_breaker",
            error_threshold=3,
            recovery_timeout=5,
            half_open_max_calls=2,
        )

    def test_initial_state_is_closed(self, breaker):
        """测试初始状态为关闭（正常）"""
        assert breaker.state == CircuitState.CLOSED

    @pytest.mark.asyncio
    async def test_record_success(self, breaker):
        """测试记录成功调用"""
        async def dummy_func():
            return "ok"

        result = await breaker.call(dummy_func)
        assert result == "ok"
        assert breaker.state == CircuitState.CLOSED

    @pytest.mark.asyncio
    async def test_record_failure(self, breaker):
        """测试记录失败调用"""
        async def fail_func():
            raise ValueError("error")

        for _ in range(3):
            try:
                await breaker.call(fail_func)
            except ValueError:
                pass

        assert breaker.state == CircuitState.OPEN

    @pytest.mark.asyncio
    async def test_open_state_blocks_calls(self, breaker):
        """测试开启状态阻止调用"""
        async def fail_func():
            raise ValueError("error")

        for _ in range(3):
            try:
                await breaker.call(fail_func)
            except ValueError:
                pass

        assert breaker.state == CircuitState.OPEN

        with pytest.raises(CircuitOpenError):
            async def dummy_func():
                return "ok"
            await breaker.call(dummy_func)

    @pytest.mark.asyncio
    async def test_recovery_after_timeout(self, breaker):
        """测试超时后进入半开状态"""
        async def fail_func():
            raise ValueError("error")

        for _ in range(3):
            try:
                await breaker.call(fail_func)
            except ValueError:
                pass

        assert breaker.state == CircuitState.OPEN

        # 模拟超时（将 _last_failure_time 设置为过去）
        breaker._last_failure_time = time.time() - 10

        # 半开状态可以放行
        async def dummy_func():
            return "ok"
        result = await breaker.call(dummy_func)
        assert result == "ok"
        assert breaker.state == CircuitState.CLOSED

    def test_reset(self, breaker):
        """测试重置"""
        breaker.reset()
        assert breaker.state == CircuitState.CLOSED

    def test_get_status(self, breaker):
        """测试获取状态"""
        status = breaker.get_status()
        assert status["name"] == "test_breaker"
        assert status["state"] == "closed"
        assert "failure_count" in status
        assert "error_threshold" in status
