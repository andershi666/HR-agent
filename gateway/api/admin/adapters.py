# -*- coding: utf-8 -*-
"""
适配器管理 API
"""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer

router = APIRouter()
security = HTTPBearer(auto_error=False)  # 开发环境暂时禁用认证


class AdapterStatus(BaseModel):
    """适配器状态"""
    id: str
    name: str
    system_name: str
    status: str  # healthy, warning, error, unknown
    latency_ms: Optional[int] = None
    last_sync: Optional[str] = None
    config: dict


_mock_adapters = {
    "attendance": AdapterStatus(
        id="attendance",
        name="考勤适配器",
        system_name="HR考勤系统",
        status="healthy",
        latency_ms=45,
        last_sync="2026-04-04T10:30:00Z",
        config={"base_url": "http://attendance.hr.local", "timeout": 30},
    ),
    "payroll": AdapterStatus(
        id="payroll",
        name="薪酬适配器",
        system_name="HR薪酬系统",
        status="warning",
        latency_ms=230,
        last_sync="2026-04-04T10:30:00Z",
        config={"base_url": "http://payroll.hr.local", "timeout": 60},
    ),
    "performance": AdapterStatus(
        id="performance",
        name="绩效适配器",
        system_name="HR绩效系统",
        status="healthy",
        latency_ms=89,
        last_sync="2026-04-04T10:30:00Z",
        config={"base_url": "http://performance.hr.local", "timeout": 30},
    ),
}


@router.get("/adapters")
async def list_adapters(token: str = Depends(security)):
    """获取适配器列表"""
    return {"adapters": list(_mock_adapters.values())}


@router.get("/adapters/{adapter_id}")
async def get_adapter(adapter_id: str, token: str = Depends(security)):
    """获取适配器详情"""
    if adapter_id not in _mock_adapters:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="适配器不存在")
    return _mock_adapters[adapter_id]


@router.post("/adapters/{adapter_id}/health-check")
async def health_check_adapter(adapter_id: str, token: str = Depends(security)):
    """健康检查"""
    if adapter_id not in _mock_adapters:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="适配器不存在")

    return {
        "adapter_id": adapter_id,
        "status": "healthy",
        "latency_ms": 50,
        "checked_at": "2026-04-04T10:35:00Z",
    }


@router.get("/adapters/{adapter_id}/sync-logs")
async def get_sync_logs(
    adapter_id: str,
    limit: int = 20,
    token: str = Depends(security),
):
    """获取同步日志"""
    return {
        "logs": [
            {
                "id": "log_001",
                "adapter_id": adapter_id,
                "operation": "query_employees",
                "status": "success",
                "records": 100,
                "duration_ms": 1200,
                "timestamp": "2026-04-04T10:30:00Z",
            },
            {
                "id": "log_002",
                "adapter_id": adapter_id,
                "operation": "sync_attendance",
                "status": "success",
                "records": 500,
                "duration_ms": 3500,
                "timestamp": "2026-04-04T10:00:00Z",
            },
        ]
    }
