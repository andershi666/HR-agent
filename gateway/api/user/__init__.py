# -*- coding: utf-8 -*-
"""
用户端 API 路由
"""

from fastapi import APIRouter

from . import chat, capabilities, conversations

# 创建路由
router = APIRouter(prefix="/api/v1", tags=["用户端"])

# 注册子路由
router.include_router(chat.router, prefix="/chat", tags=["对话"])
router.include_router(conversations.router, prefix="/conversations", tags=["会话"])
router.include_router(capabilities.router, prefix="/agents", tags=["能力发现"])
