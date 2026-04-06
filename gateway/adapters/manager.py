# -*- coding: utf-8 -*-
"""
适配器管理器

统一管理所有 HR 系统适配器：
- 注册/注销适配器
- 按名称查找
- 批量健康检查
- 系统路由（根据数据类型路由到对应适配器）
"""

import logging
from typing import Dict, List, Optional, Any
from datetime import datetime

from .base import (
    BaseSystemAdapter,
    AdapterConfig,
    AdapterStatus,
    HealthCheckResult,
)

logger = logging.getLogger(__name__)


class AdapterManager:
    """
    适配器管理器

    用法：
        manager = AdapterManager()
        manager.register("attendance", AttendanceAdapter())
        manager.register("payroll", PayrollAdapter())

        # 查询
        result = await manager.query("attendance", "get_attendance", employee_id="001")
    """

    def __init__(self):
        self._adapters: Dict[str, BaseSystemAdapter] = {}
        self._adapter_configs: Dict[str, AdapterConfig] = {}

    # ==================== 注册管理 ====================

    def register(self, name: str, adapter: BaseSystemAdapter) -> None:
        """
        注册适配器

        Args:
            name: 适配器名称（如 attendance, payroll）
            adapter: 适配器实例
        """
        if name in self._adapters:
            logger.warning(f"适配器 '{name}' 已存在，将被覆盖")

        self._adapters[name] = adapter
        self._adapter_configs[name] = adapter.config
        logger.info(f"适配器注册: {name} -> {adapter.config.system_name}")

    def unregister(self, name: str) -> None:
        """注销适配器"""
        if name in self._adapters:
            del self._adapters[name]
            del self._adapter_configs[name]
            logger.info(f"适配器注销: {name}")

    def get(self, name: str) -> Optional[BaseSystemAdapter]:
        """获取适配器"""
        return self._adapters.get(name)

    def list_adapters(self) -> Dict[str, str]:
        """列出所有适配器"""
        return {
            name: adapter.config.system_name
            for name, adapter in self._adapters.items()
        }

    # ==================== 统一查询 ====================

    async def query(
        self,
        adapter_name: str,
        method: str,
        **kwargs,
    ) -> Any:
        """
        统一查询接口

        Args:
            adapter_name: 适配器名称
            method: 方法名 (get_employees, get_attendance, ...)
            **kwargs: 方法参数

        Returns:
            查询结果
        """
        adapter = self.get(adapter_name)
        if not adapter:
            raise ValueError(f"适配器不存在: {adapter_name}")

        # 检查方法是否存在
        if not hasattr(adapter, method):
            raise ValueError(f"方法不存在: {adapter_name}.{method}")

        func = getattr(adapter, method)
        result = await adapter._execute_with_retry(func, **kwargs)

        logger.info(f"查询完成: {adapter_name}.{method}")
        return result

    # ==================== 批量健康检查 ====================

    async def health_check_all(self) -> Dict[str, HealthCheckResult]:
        """对所有适配器执行健康检查"""
        results = {}
        for name, adapter in self._adapters.items():
            try:
                result = await adapter.health_check()
                results[name] = result
            except Exception as e:
                results[name] = HealthCheckResult(
                    status=AdapterStatus.ERROR,
                    latency_ms=-1,
                    last_check=datetime.now().isoformat(),
                    details={"error": str(e)},
                )
        return results

    async def health_check_one(self, name: str) -> Optional[HealthCheckResult]:
        """对单个适配器执行健康检查"""
        adapter = self.get(name)
        if not adapter:
            return None
        return await adapter.health_check()

    # ==================== 生命周期 ====================

    async def startup_all(self) -> None:
        """启动所有适配器"""
        for name, adapter in self._adapters.items():
            try:
                await adapter.startup()
            except Exception as e:
                logger.error(f"适配器 {name} 启动失败: {e}")

    async def shutdown_all(self) -> None:
        """关闭所有适配器"""
        for name, adapter in self._adapters.items():
            try:
                await adapter.shutdown()
            except Exception as e:
                logger.error(f"适配器 {name} 关闭失败: {e}")

    # ==================== 数据类型路由 ====================

    ROUTING_MAP = {
        "attendance": "attendance",       # 考勤 -> 考勤系统
        "leave_balance": "attendance",    # 假期余额 -> 考勤系统
        "salary": "payroll",              # 薪资 -> 薪酬系统
        "payroll": "payroll",             # 工资条 -> 薪酬系统
        "performance": "performance",     # 绩效 -> 绩效系统
        "okr": "performance",             # OKR -> 绩效系统
        "employee": "attendance",         # 员工基本信息 -> 考勤系统（默认）
    }

    def route(self, data_type: str) -> Optional[str]:
        """
        根据数据类型路由到对应适配器

        Args:
            data_type: 数据类型

        Returns:
            适配器名称
        """
        return self.ROUTING_MAP.get(data_type)
