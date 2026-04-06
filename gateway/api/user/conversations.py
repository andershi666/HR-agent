# -*- coding: utf-8 -*-
"""
会话管理 API
"""

from typing import List, Optional
from datetime import datetime
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer

router = APIRouter()
security = HTTPBearer()


class ConversationMessage(BaseModel):
    """消息模型"""
    role: str  # user / assistant / system
    content: str
    timestamp: Optional[datetime] = None


class ConversationCreate(BaseModel):
    """创建会话"""
    title: Optional[str] = None
    workflow_name: Optional[str] = None
    metadata: Optional[dict] = None


class ConversationResponse(BaseModel):
    """会话响应"""
    id: str
    title: str
    created_at: datetime
    updated_at: datetime
    message_count: int = 0
    workflow_name: Optional[str] = None


class ConversationListResponse(BaseModel):
    """会话列表响应"""
    total: int
    conversations: List[ConversationResponse]


# 模拟数据存储（生产环境应使用数据库）
_mock_conversations: dict = {}


@router.post("/conversations", response_model=ConversationResponse)
async def create_conversation(
    data: ConversationCreate,
    token: str = Depends(security),
):
    """创建新会话"""
    import uuid

    conv_id = str(uuid.uuid4())
    now = datetime.now()

    conversation = {
        "id": conv_id,
        "title": data.title or f"新会话 {now.strftime('%Y-%m-%d %H:%M')}",
        "created_at": now,
        "updated_at": now,
        "message_count": 0,
        "workflow_name": data.workflow_name,
        "messages": [],
    }

    _mock_conversations[conv_id] = conversation

    return ConversationResponse(
        id=conv_id,
        title=conversation["title"],
        created_at=now,
        updated_at=now,
        message_count=0,
        workflow_name=data.workflow_name,
    )


@router.get("/conversations", response_model=ConversationListResponse)
async def list_conversations(
    limit: int = 20,
    offset: int = 0,
    token: str = Depends(security),
):
    """获取会话列表"""
    all_conversations = list(_mock_conversations.values())
    all_conversations.sort(key=lambda x: x["updated_at"], reverse=True)

    paginated = all_conversations[offset : offset + limit]

    return ConversationListResponse(
        total=len(all_conversations),
        conversations=[
            ConversationResponse(
                id=c["id"],
                title=c["title"],
                created_at=c["created_at"],
                updated_at=c["updated_at"],
                message_count=c["message_count"],
                workflow_name=c.get("workflow_name"),
            )
            for c in paginated
        ],
    )


@router.get("/conversations/{conversation_id}")
async def get_conversation(
    conversation_id: str,
    token: str = Depends(security),
):
    """获取会话详情"""
    if conversation_id not in _mock_conversations:
        raise HTTPException(status_code=404, detail="会话不存在")

    return _mock_conversations[conversation_id]


@router.get("/conversations/{conversation_id}/messages")
async def get_conversation_messages(
    conversation_id: str,
    limit: int = 50,
    token: str = Depends(security),
):
    """获取会话消息"""
    if conversation_id not in _mock_conversations:
        raise HTTPException(status_code=404, detail="会话不存在")

    messages = _mock_conversations[conversation_id]["messages"]
    return {"messages": messages[-limit:]}


@router.delete("/conversations/{conversation_id}")
async def delete_conversation(
    conversation_id: str,
    token: str = Depends(security),
):
    """删除会话"""
    if conversation_id not in _mock_conversations:
        raise HTTPException(status_code=404, detail="会话不存在")

    del _mock_conversations[conversation_id]
    return {"status": "deleted"}
