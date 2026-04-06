# -*- coding: utf-8 -*-
"""
HR 系统适配器模块
"""

from .base import (
    BaseSystemAdapter,
    AdapterConfig,
    AdapterStatus,
    QueryFilter,
    SyncResult,
    HealthCheckResult,
)

__all__ = [
    "BaseSystemAdapter",
    "AdapterConfig",
    "AdapterStatus",
    "QueryFilter",
    "SyncResult",
    "HealthCheckResult",
]
