# -*- coding: utf-8 -*-
"""
管理端 API 路由
"""

from fastapi import APIRouter

from . import agents as agents_admin, workflows as workflows_admin, adapters as adapters_admin, permissions as permissions_admin, audit as audit_admin, dashboard, tools as tools_admin, knowledge as knowledge_admin, settings as settings_admin, conversations as conversations_admin
dashboard_admin = dashboard

# 创建管理 API 路由
router = APIRouter(prefix="/admin/api/v1", tags=["管理端"])

# 注册子路由
router.include_router(dashboard.router, prefix="/dashboard", tags=["监控仪表盘"])
router.include_router(agents.router, prefix="/agents", tags=["智能体管理"])
router.include_router(workflows.router, prefix="/workflows", tags=["工作流管理"])
router.include_router(tools_admin.router, prefix="/tools", tags=["工具管理"])
router.include_router(adapters.router, prefix="/adapters", tags=["适配器管理"])
router.include_router(knowledge.router, prefix="/knowledge", tags=["知识库管理"])
router.include_router(permissions.router, prefix="/permissions", tags=["权限管理"])
router.include_router(audit.router, prefix="/audit", tags=["审计日志"])
router.include_router(settings.router, prefix="/settings", tags=["系统设置"])
