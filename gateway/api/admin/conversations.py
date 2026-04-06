# -*- coding: utf-8 -*-
"""
对话历史管理 API（管理端）
"""

from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel
from fastapi import APIRouter, Depends, Query
from fastapi.security import HTTPBearer

router = APIRouter()
security = HTTPBearer(auto_error=False)  # 开发环境暂时禁用认证


class ConversationSummary(BaseModel):
    id: str
    title: str
    user_id: str
    agent_id: Optional[str]
    message_count: int
    created_at: datetime
    status: str = "active"


@router.get("/conversations")
async def list_all_conversations(
    user_id: Optional[str] = None,
    status: Optional[str] = None,
    limit: int = 20,
    offset: int = 0,
    token: str = Depends(security),
):
    """获取所有对话（管理端）"""
    return {
        "total": 0,
        "conversations": [],
        "limit": limit,
        "offset": offset,
    }


@router.get("/conversations/stats")
async def conversation_stats(token: str = Depends(security)):
    """对话统计"""
    return {
        "total_conversations": 0,
        "active_conversations": 0,
        "average_messages": 0,
    }
