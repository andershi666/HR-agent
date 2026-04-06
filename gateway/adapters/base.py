# -*- coding: utf-8 -*-
"""
HR 系统适配器基类

提供统一的接口规范，所有 HR 系统适配器必须继承此基类。
包含：重试策略、超时控制、健康检查、数据校验、审计日志。
"""

import logging
import time
from abc import ABC, abstractmethod
from typing import Any, Dict, List, Optional
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum

logger = logging.getLogger(__name__)


class AdapterStatus(str, Enum):
    """适配器状态"""
    HEALTHY = "healthy"
    WARNING = "warning"
    ERROR = "error"
    UNKNOWN = "unknown"


@dataclass
class AdapterConfig:
    """适配器配置"""
    system_name: str                          # 系统名称
    base_url: str                             # API 基础地址
    timeout: int = 30                         # 超时时间(秒)
    max_retries: int = 3                      # 最大重试次数
    retry_delay: float = 1.0                  # 重试间隔(秒)
    retry_backoff: float = 2.0                # 重试退避系数
    enable_cache: bool = False                # 是否启用缓存
    cache_ttl: int = 300                      # 缓存过期时间(秒)
    page_size: int = 100                      # 分页大小
    verify_ssl: bool = True                   # 是否验证 SSL
    auth_type: str = "bearer"                 # 认证方式: bearer / basic / api_key / cookie
    auth_config: Dict[str, str] = field(default_factory=dict)


@dataclass
class QueryFilter:
    """查询过滤器"""
    fields: Optional[List[str]] = None        # 返回字段
    conditions: Dict[str, Any] = field(default_factory=dict)  # 查询条件
    page: int = 1                             # 页码
    page_size: int = 100                      # 每页大小
    sort_by: Optional[str] = None             # 排序字段
    sort_order: str = "asc"                   # 排序方向
    date_from: Optional[str] = None           # 日期范围(起)
    date_to: Optional[str] = None             # 日期范围(止)


@dataclass
class SyncResult:
    """同步结果"""
    success: bool
    records_synced: int = 0
    records_failed: int = 0
    duration_ms: int = 0
    error_message: Optional[str] = None
    details: Optional[List[Dict]] = None


@dataclass
class HealthCheckResult:
    """健康检查结果"""
    status: AdapterStatus
    latency_ms: int
    last_check: str
    details: Optional[Dict[str, Any]] = None


class BaseSystemAdapter(ABC):
    """
    HR 系统适配器基类

    所有适配器必须实现以下抽象方法：
    - authenticate(): 认证
    - get_employees(): 查询员工
    - health_check(): 健康检查

    可选覆盖：
    - on_error(): 错误处理
    - transform_data(): 数据转换
    """

    def __init__(self, config: AdapterConfig):
        self.config = config
        self._session = None
        self._last_health_check: Optional[HealthCheckResult] = None
        self._error_count = 0
        self._last_error_time: Optional[datetime] = None

        # 缓存
        self._cache: Dict[str, tuple] = {}  # key -> (data, expire_at)

        logger.info(f"适配器初始化: {config.system_name} ({config.base_url})")

    # ==================== 认证 ====================

    @abstractmethod
    async def authenticate(self) -> bool:
        """
        系统认证

        Returns:
            认证是否成功
        """
        pass

    @abstractmethod
    async def _get_auth_headers(self) -> Dict[str, str]:
        """获取认证请求头"""
        pass

    # ==================== 核心查询接口 ====================

    @abstractmethod
    async def get_employees(self, filters: QueryFilter) -> List[Dict[str, Any]]:
        """
        查询员工信息

        Args:
            filters: 查询过滤器

        Returns:
            员工列表
        """
        pass

    async def get_employee_by_id(self, employee_id: str, fields: Optional[List[str]] = None) -> Optional[Dict[str, Any]]:
        """根据 ID 查询单个员工"""
        filters = QueryFilter(
            conditions={"employee_id": employee_id},
            fields=fields,
        )
        results = await self.get_employees(filters)
        return results[0] if results else None

    async def search_employees(self, keyword: str, page: int = 1, page_size: int = 20) -> List[Dict[str, Any]]:
        """关键词搜索员工"""
        filters = QueryFilter(
            conditions={"keyword": keyword},
            page=page,
            page_size=page_size,
        )
        return await self.get_employees(filters)

    # ==================== 扩展查询接口(子类按需覆盖) ====================

    async def get_attendance(self, employee_id: str, date_from: str, date_to: str) -> List[Dict]:
        """查询考勤记录"""
        raise NotImplementedError(f"{self.config.system_name} 不支持考勤查询")

    async def get_leave_balance(self, employee_id: str) -> Dict[str, Any]:
        """查询假期余额"""
        raise NotImplementedError(f"{self.config.system_name} 不支持假期查询")

    async def get_salary_info(self, employee_id: str, month: str) -> Dict[str, Any]:
        """查询薪资信息"""
        raise NotImplementedError(f"{self.config.system_name} 不支持薪资查询")

    async def get_performance(self, employee_id: str, period: str) -> Dict[str, Any]:
        """查询绩效信息"""
        raise NotImplementedError(f"{self.config.system_name} 不支持绩效查询")

    async def submit_approval(self, approval_data: Dict[str, Any]) -> Dict[str, Any]:
        """提交审批"""
        raise NotImplementedError(f"{self.config.system_name} 不支持审批提交")

    async def get_approval_status(self, approval_id: str) -> Dict[str, Any]:
        """查询审批状态"""
        raise NotImplementedError(f"{self.config.system_name} 不支持审批查询")

    # ==================== 健康检查 ====================

    @abstractmethod
    async def health_check(self) -> HealthCheckResult:
        """
        健康检查

        Returns:
            健康检查结果
        """
        pass

    async def quick_health_check(self) -> bool:
        """快速健康检查（仅返回是否正常）"""
        result = await self.health_check()
        self._last_health_check = result
        return result.status == AdapterStatus.HEALTHY

    # ==================== 重试机制 ====================

    async def _execute_with_retry(
        self,
        func,
        *args,
        max_retries: Optional[int] = None,
        **kwargs,
    ) -> Any:
        """
        带重试的执行

        Args:
            func: 要执行的函数
            max_retries: 最大重试次数，默认使用配置

        Returns:
            函数执行结果
        """
        retries = max_retries or self.config.max_retries
        last_error = None
        delay = self.config.retry_delay

        for attempt in range(1, retries + 1):
            try:
                result = await func(*args, **kwargs)
                # 成功后重置错误计数
                self._error_count = 0
                return result

            except Exception as e:
                last_error = e
                self._error_count += 1
                self._last_error_time = datetime.now()
                logger.warning(
                    f"[{self.config.system_name}] 第 {attempt} 次尝试失败: {e}"
                )

                if attempt < retries:
                    time.sleep(delay)
                    delay *= self.config.retry_backoff

        # 重试耗尽，调用错误处理
        self.on_error(last_error)
        raise last_error

    # ==================== 数据转换 ====================

    def transform_data(self, raw_data: Any) -> Dict[str, Any]:
        """
        数据转换 - 将原始系统数据转换为统一格式

        Args:
            raw_data: 原始数据

        Returns:
            转换后的统一格式数据
        """
        # 默认实现：直接返回（子类按需覆盖）
        if isinstance(raw_data, dict):
            return raw_data
        return {"raw_data": raw_data}

    def transform_list(self, raw_list: List[Any]) -> List[Dict[str, Any]]:
        """批量数据转换"""
        return [self.transform_data(item) for item in raw_list]

    # ==================== 数据校验 ====================

    def validate_data(self, data: Dict[str, Any], required_fields: List[str]) -> bool:
        """
        校验数据完整性

        Args:
            data: 待校验数据
            required_fields: 必填字段列表

        Returns:
            是否通过校验
        """
        for field_name in required_fields:
            if field_name not in data or data[field_name] is None:
                logger.warning(f"数据校验失败: 缺少必填字段 {field_name}")
                return False
        return True

    # ==================== 错误处理 ====================

    def on_error(self, error: Exception) -> None:
        """错误处理钩子（子类可覆盖）"""
        logger.error(
            f"[{self.config.system_name}] 适配器错误: {error}",
            exc_info=True,
        )

    # ==================== 缓存 ====================

    def _get_cache(self, key: str) -> Optional[Any]:
        """获取缓存"""
        if not self.config.enable_cache:
            return None

        if key in self._cache:
            data, expire_at = self._cache[key]
            if datetime.now().timestamp() < expire_at:
                return data
            del self._cache[key]
        return None

    def _set_cache(self, key: str, data: Any) -> None:
        """设置缓存"""
        if not self.config.enable_cache:
            return

        expire_at = datetime.now().timestamp() + self.config.cache_ttl
        self._cache[key] = (data, expire_at)

    def clear_cache(self) -> None:
        """清除缓存"""
        self._cache.clear()

    # ==================== 审计日志 ====================

    def _log_audit(self, action: str, resource: str, details: Optional[Dict] = None) -> None:
        """
        记录审计日志

        Args:
            action: 操作类型 (READ/WRITE/DELETE)
            resource: 操作的资源
            details: 详细信息
        """
        logger.info(
            f"[AUDIT] system={self.config.system_name} "
            f"action={action} resource={resource} "
            f"details={details}"
        )

    # ==================== 生命周期 ====================

    async def startup(self) -> None:
        """启动适配器"""
        logger.info(f"[{self.config.system_name}] 适配器启动中...")
        try:
            auth_ok = await self.authenticate()
            if not auth_ok:
                logger.error(f"[{self.config.system_name}] 认证失败")
                return

            health = await self.health_check()
            self._last_health_check = health

            if health.status == AdapterStatus.HEALTHY:
                logger.info(f"[{self.config.system_name}] 适配器启动成功 (延迟: {health.latency_ms}ms)")
            else:
                logger.warning(f"[{self.config.system_name}] 适配器状态: {health.status.value}")

        except Exception as e:
            logger.error(f"[{self.config.system_name}] 启动失败: {e}")

    async def shutdown(self) -> None:
        """关闭适配器"""
        self.clear_cache()
        logger.info(f"[{self.config.system_name}] 适配器已关闭")

    def __repr__(self) -> str:
        return (
            f"<{self.__class__.__name__} "
            f"system={self.config.system_name} "
            f"status={self._last_health_check.status.value if self._last_health_check else 'unknown'}>"
        )
