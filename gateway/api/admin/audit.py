# -*- coding: utf-8 -*-
"""
审计日志 API
"""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer

router = APIRouter()
security = HTTPBearer(auto_error=False)  # 开发环境暂时禁用认证


class AuditLog(BaseModel):
    """审计日志"""
    id: str
    event_type: str
    user_id: str
    user_role: str
    action: str
    resource: Optional[str] = None
    details: Optional[dict] = None
    ip_address: str
    timestamp: str


@router.get("/logs")
async def list_audit_logs(
    start_date: Optional[str] = Query(None, description="开始日期"),
    end_date: Optional[str] = Query(None, description="结束日期"),
    event_type: Optional[str] = Query(None, description="事件类型"),
    user_id: Optional[str] = Query(None, description="用户ID"),
    limit: int = Query(50, description="条数"),
    offset: int = Query(0, description="偏移"),
    token: str = Depends(security),
):
    """获取审计日志列表"""
    logs = [
        AuditLog(
            id="audit_001",
            event_type="DATA_READ",
            user_id="user_001",
            user_role="employee",
            action="查看员工个人信息",
            resource="employee:12345",
            details={"field": "salary"},
            ip_address="192.168.1.100",
            timestamp="2026-04-04T10:30:00Z",
        ),
        AuditLog(
            id="audit_002",
            event_type="AI_DRAFT_APPROVAL",
            user_id="user_002",
            user_role="employee",
            action="AI生成请假审批草稿",
            resource="approval:draft_001",
            details={"leave_type": "年假", "days": 3},
            ip_address="192.168.1.101",
            timestamp="2026-04-04T10:25:00Z",
        ),
        AuditLog(
            id="audit_003",
            event_type="SYSTEM_LOGIN",
            user_id="admin_001",
            user_role="admin",
            action="管理员登录",
            resource=None,
            details={"method": "SSO"},
            ip_address="192.168.1.1",
            timestamp="2026-04-04T09:00:00Z",
        ),
    ]

    filtered = logs
    if event_type:
        filtered = [l for l in filtered if l.event_type == event_type]
    if user_id:
        filtered = [l for l in filtered if l.user_id == user_id]

    return {
        "total": len(filtered),
        "logs": filtered[offset : offset + limit],
    }


@router.get("/logs/{log_id}")
async def get_audit_log(log_id: str, token: str = Depends(security)):
    """获取审计日志详情"""
    return {
        "id": log_id,
        "event_type": "DATA_READ",
        "user_id": "user_001",
        "user_role": "employee",
        "action": "查看员工个人信息",
        "resource": "employee:12345",
        "details": {"field": "salary", "reason": "查询工资条"},
        "ip_address": "192.168.1.100",
        "timestamp": "2026-04-04T10:30:00Z",
    }


@router.get("/stats")
async def get_audit_stats(token: str = Depends(security)):
    """获取审计统计"""
    return {
        "total_events_today": 1250,
        "by_type": {
            "DATA_READ": 800,
            "AI_DRAFT_APPROVAL": 200,
            "SYSTEM_LOGIN": 150,
            "PERMISSION_CHANGE": 50,
            "DATA_EXPORT": 50,
        },
        "sensitive_access_count": 15,
        "flagged_events": 2,
    }


@router.get("/alert-rules")
async def get_alert_rules(token: str = Depends(security)):
    """获取告警规则"""
    return {
        "rules": [
            {
                "id": "rule_001",
                "name": "频繁查询薪资",
                "condition": "count_queries(field=salary, window=1h) > 5",
                "action": "alert",
                "enabled": True,
            },
            {
                "id": "rule_002",
                "name": "非工作时间敏感操作",
                "condition": "sensitive_operation AND outside_working_hours",
                "action": "alert",
                "enabled": True,
            },
        ]
    }
