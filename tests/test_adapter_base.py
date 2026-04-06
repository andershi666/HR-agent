# -*- coding: utf-8 -*-
"""
适配器基类单元测试
"""

import pytest
from datetime import datetime

from gateway.adapters.base import (
    BaseSystemAdapter,
    AdapterConfig,
    AdapterStatus,
    QueryFilter,
    HealthCheckResult,
)


class MockAdapter(BaseSystemAdapter):
    """用于测试的模拟适配器"""

    async def authenticate(self) -> bool:
        return True

    async def _get_auth_headers(self) -> dict:
        return {"X-Mock": "true"}

    async def get_employees(self, filters: QueryFilter) -> list:
        return [
            {"id": "001", "name": "张三", "department": "技术部"},
            {"id": "002", "name": "李四", "department": "产品部"},
        ]

    async def health_check(self) -> HealthCheckResult:
        return HealthCheckResult(
            status=AdapterStatus.HEALTHY,
            latency_ms=42,
            last_check=datetime.now().isoformat(),
        )


class TestBaseSystemAdapter:
    """适配器基类测试"""

    @pytest.fixture
    def adapter(self):
        config = AdapterConfig(
            system_name="测试系统",
            base_url="http://test.local/api",
        )
        return MockAdapter(config)

    def test_config_loading(self, adapter):
        """测试配置加载"""
        assert adapter.config.system_name == "测试系统"
        assert adapter.config.base_url == "http://test.local/api"
        assert adapter.config.timeout == 30

    @pytest.mark.asyncio
    async def test_authenticate(self, adapter):
        """测试认证"""
        assert await adapter.authenticate() is True

    @pytest.mark.asyncio
    async def test_get_employees(self, adapter):
        """测试查询员工"""
        filters = QueryFilter(page=1, page_size=10)
        result = await adapter.get_employees(filters)
        assert len(result) == 2
        assert result[0]["id"] == "001"

    @pytest.mark.asyncio
    async def test_health_check(self, adapter):
        """测试健康检查"""
        result = await adapter.health_check()
        assert result.status == AdapterStatus.HEALTHY
        assert result.latency_ms == 42

    @pytest.mark.asyncio
    async def test_quick_health_check(self, adapter):
        """测试快速健康检查"""
        assert await adapter.quick_health_check() is True

    def test_validate_data(self, adapter):
        """测试数据校验"""
        assert adapter.validate_data({"id": "001", "name": "张三"}, ["id", "name"]) is True
        assert adapter.validate_data({"id": "001"}, ["id", "name"]) is False

    def test_cache_operations(self, adapter):
        """测试缓存操作"""
        adapter.config.enable_cache = True

        adapter._set_cache("key1", "value1")
        assert adapter._get_cache("key1") == "value1"
        assert adapter._get_cache("key2") is None

        adapter.clear_cache()
        assert adapter._get_cache("key1") is None

    def test_transform_data(self, adapter):
        """测试数据转换"""
        raw = {"emp_id": "001", "emp_name": "张三"}
        result = adapter.transform_data(raw)
        # 默认实现直接返回原始数据
        assert result["emp_id"] == "001"
        assert result["emp_name"] == "张三"

    def test_repr(self, adapter):
        """测试字符串表示"""
        repr_str = repr(adapter)
        assert "MockAdapter" in repr_str
        assert "测试系统" in repr_str


class TestQueryFilter:
    """查询过滤器测试"""

    def test_default_values(self):
        """测试默认值"""
        f = QueryFilter()
        assert f.page == 1
        assert f.page_size == 100
        assert f.sort_order == "asc"
        assert f.conditions == {}

    def test_custom_values(self):
        """测试自定义值"""
        f = QueryFilter(
            page=2,
            page_size=50,
            sort_by="name",
            sort_order="desc",
            conditions={"department": "技术部"},
        )
        assert f.page == 2
        assert f.page_size == 50
        assert f.conditions["department"] == "技术部"


class TestAdapterManager:
    """适配器管理器测试"""

    @pytest.mark.asyncio
    async def test_register_and_get(self):
        """测试注册和获取"""
        from gateway.adapters.manager import AdapterManager

        manager = AdapterManager()
        adapter = MockAdapter(AdapterConfig(
            system_name="测试",
            base_url="http://test.local",
        ))

        manager.register("test", adapter)
        assert manager.get("test") is adapter
        assert manager.get("nonexistent") is None

    @pytest.mark.asyncio
    async def test_list_adapters(self):
        """测试列出适配器"""
        from gateway.adapters.manager import AdapterManager

        manager = AdapterManager()
        adapter1 = MockAdapter(AdapterConfig(system_name="系统1", base_url="http://a.local"))
        adapter2 = MockAdapter(AdapterConfig(system_name="系统2", base_url="http://b.local"))

        manager.register("a", adapter1)
        manager.register("b", adapter2)

        result = manager.list_adapters()
        assert result["a"] == "系统1"
        assert result["b"] == "系统2"

    @pytest.mark.asyncio
    async def test_route(self):
        """测试路由"""
        from gateway.adapters.manager import AdapterManager

        manager = AdapterManager()
        assert manager.route("attendance") == "attendance"
        assert manager.route("salary") == "payroll"
        assert manager.route("performance") == "performance"
        assert manager.route("unknown") is None

    @pytest.mark.asyncio
    async def test_health_check_all(self):
        """测试批量健康检查"""
        from gateway.adapters.manager import AdapterManager

        manager = AdapterManager()
        adapter = MockAdapter(AdapterConfig(system_name="测试", base_url="http://test.local"))
        manager.register("test", adapter)

        results = await manager.health_check_all()
        assert "test" in results
        assert results["test"].status == AdapterStatus.HEALTHY
