# -*- coding: utf-8 -*-
"""
工具-适配器桥接模块

建立 CrewAI Tool 与 HR 系统适配器之间的连接通道。
在 DEV_MODE 下，所有适配器返回结构化模拟数据，无需真实 HR 系统在线。

使用方式：
    # 在 Gateway 启动时初始化
    from agent_core.tools.bridge import init_adapter_manager
    init_adapter_manager(config)

    # 在 Tool 中使用
    from agent_core.tools.bridge import get_adapter_manager
    manager = get_adapter_manager()
    result = await manager.query("attendance", "get_attendance", employee_id="001", date_from="2026-01-01", date_to="2026-01-31")
"""

import os
import logging
from typing import Any, Dict, Optional

logger = logging.getLogger(__name__)

# 全局单例
_adapter_manager: Optional[Any] = None
_dev_mode: bool = False


def is_dev_mode() -> bool:
    """检查是否处于开发模式"""
    return _dev_mode


def init_adapter_manager(adapter_manager=None, config_path: Optional[str] = None) -> Any:
    """
    初始化适配器管理器

    Args:
        adapter_manager: 已创建的 AdapterManager 实例（如果已有）
        config_path: 适配器配置文件路径（YAML），为空时自动查找

    Returns:
        AdapterManager 实例
    """
    global _adapter_manager, _dev_mode

    if _adapter_manager is not None:
        logger.warning("AdapterManager 已初始化，将被覆盖")

    _dev_mode = os.getenv("DEV_MODE", "false").lower() == "true"

    if _dev_mode:
        logger.info("[Bridge] DEV_MODE 已启用，适配器将返回模拟数据")

    if adapter_manager is not None:
        _adapter_manager = adapter_manager
        logger.info(f"[Bridge] AdapterManager 已注入（{_adapter_manager.list_adapters()}）")
        return _adapter_manager

    # 自动创建并注册适配器
    _adapter_manager = _create_adapter_manager(config_path)
    return _adapter_manager


def get_adapter_manager() -> Any:
    """
    获取适配器管理器实例

    Returns:
        AdapterManager 实例

    Raises:
        RuntimeError: 如果 AdapterManager 未初始化
    """
    if _adapter_manager is None:
        # DEV_MODE 下自动初始化
        if os.getenv("DEV_MODE", "false").lower() == "true":
            logger.warning("[Bridge] AdapterManager 未初始化，自动以 DEV_MODE 创建")
            init_adapter_manager()
            return _adapter_manager

        raise RuntimeError(
            "AdapterManager 未初始化。请在 Gateway 启动时调用 init_adapter_manager()。"
        )
    return _adapter_manager


def shutdown() -> None:
    """关闭适配器管理器"""
    global _adapter_manager
    if _adapter_manager is not None:
        import asyncio
        try:
            loop = asyncio.get_event_loop()
            if loop.is_running():
                asyncio.ensure_future(_adapter_manager.shutdown_all())
            else:
                loop.run_until_complete(_adapter_manager.shutdown_all())
        except RuntimeError:
            pass
        _adapter_manager = None
        logger.info("[Bridge] AdapterManager 已关闭")


def _create_adapter_manager(config_path: Optional[str] = None):
    """自动创建并注册所有适配器"""
    from gateway.adapters.manager import AdapterManager
    from gateway.adapters.base import AdapterConfig

    manager = AdapterManager()

    # 适配器注册表：name -> (class, default_config)
    registry = [
        ("attendance", "gateway.adapters.attendance_adapter", "AttendanceAdapter"),
        ("payroll", "gateway.adapters.payroll_adapter", "PayrollAdapter"),
        ("performance", "gateway.adapters.performance_adapter", "PerformanceAdapter"),
        ("recruitment", "gateway.adapters.recruitment_adapter", "RecruitmentAdapter"),
        ("training", "gateway.adapters.training_adapter", "TrainingAdapter"),
        ("employee", "gateway.adapters.employee_adapter", "EmployeeAdapter"),
        ("approval", "gateway.adapters.approval_adapter", "ApprovalAdapter"),
        ("onboarding", "gateway.adapters.onboarding_adapter", "OnboardingAdapter"),
        ("offboarding", "gateway.adapters.offboarding_adapter", "OffboardingAdapter"),
        ("knowledge", "gateway.adapters.knowledge_adapter", "KnowledgeAdapter"),
    ]

    for name, module_path, class_name in registry:
        try:
            import importlib
            module = importlib.import_module(module_path)
            adapter_cls = getattr(module, class_name)
            adapter = adapter_cls()
            manager.register(name, adapter)
            logger.info(f"[Bridge] 适配器注册成功: {name}")
        except Exception as e:
            logger.error(f"[Bridge] 适配器注册失败: {name} - {e}")

    # 更新路由映射
    _update_routing_map(manager)

    return manager


def _update_routing_map(manager) -> None:
    """更新 AdapterManager 的路由映射表"""
    manager.ROUTING_MAP = {
        "attendance": "attendance",
        "leave_balance": "attendance",
        "leave_request": "approval",
        "salary": "payroll",
        "payroll": "payroll",
        "benefits": "payroll",
        "performance": "performance",
        "okr": "performance",
        "recruitment": "recruitment",
        "candidate": "recruitment",
        "interview": "recruitment",
        "training": "training",
        "course": "training",
        "learning": "training",
        "employee": "employee",
        "self_info": "employee",
        "approval": "approval",
        "onboarding": "onboarding",
        "it_account": "onboarding",
        "offboarding": "offboarding",
        "knowledge": "knowledge",
        "faq": "knowledge",
        "policy": "knowledge",
        "holiday": "knowledge",
        "complaint": "approval",
    }


async def call_adapter(adapter_name: str, method: str, **kwargs) -> Any:
    """
    便捷方法：调用适配器

    Args:
        adapter_name: 适配器名称
        method: 方法名
        **kwargs: 方法参数

    Returns:
        调用结果
    """
    manager = get_adapter_manager()
    return await manager.query(adapter_name, method, **kwargs)
