# HR AI 平台 - 统一数据网关

import os
import sys
from pathlib import Path
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from gateway.core.auth import init_auth
from gateway.core.observability import init_observability

# 添加 agent-core 到路径
agent_core_path = Path(__file__).parent.parent / "agent-core"
if agent_core_path.exists() and str(agent_core_path) not in sys.path:
    sys.path.insert(0, str(agent_core_path))

app = FastAPI(
    title="HR AI Platform API Gateway",
    version="1.0.0",
    description="HR 智能平台统一数据网关",
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 认证初始化
init_auth(app)

# 可观测性初始化
init_observability(app)

# ========== 用户 API (LobeChat 使用) ==========
from gateway.api.user import chat, conversations, capabilities, openai_compat
app.include_router(chat.router, prefix="/api/v1", tags=["用户-对话"])
app.include_router(conversations.router, prefix="/api/v1", tags=["用户-会话"])
app.include_router(capabilities.router, prefix="/api/v1", tags=["用户-能力发现"])

# ========== OpenAI 兼容接口 (LobeChat 使用) ==========
app.include_router(openai_compat.router, tags=["OpenAI 兼容"])

# ========== 管理 API (Admin Dashboard 使用) ==========
from gateway.api.admin import (
    agents_admin, workflows_admin, tools_admin, adapters_admin,
    knowledge_admin, conversations_admin, permissions_admin,
    audit_admin, settings_admin, dashboard_admin,
)
app.include_router(agents_admin.router, prefix="/admin/api/v1", tags=["管理-智能体"])
app.include_router(workflows_admin.router, prefix="/admin/api/v1", tags=["管理-工作流"])
app.include_router(tools_admin.router, prefix="/admin/api/v1", tags=["管理-工具"])
app.include_router(adapters_admin.router, prefix="/admin/api/v1", tags=["管理-适配器"])
app.include_router(knowledge_admin.router, prefix="/admin/api/v1", tags=["管理-知识库"])
app.include_router(conversations_admin.router, prefix="/admin/api/v1", tags=["管理-对话历史"])
app.include_router(permissions_admin.router, prefix="/admin/api/v1/permissions", tags=["管理-权限"])
app.include_router(audit_admin.router, prefix="/admin/api/v1", tags=["管理-审计"])
app.include_router(settings_admin.router, prefix="/admin/api/v1", tags=["管理-设置"])
app.include_router(dashboard_admin.router, prefix="/admin/api/v1/dashboard", tags=["管理-仪表盘"])

# ========== 用户聊天前端 ==========
STATIC_DIR = Path(__file__).parent / "static"
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=str(STATIC_DIR)), name="static")

    @app.get("/")
    async def chat_page():
        return FileResponse(str(STATIC_DIR / "index.html"))
@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "hr-ai-gateway"}

# ========== LobeChat 连接测试支持 ==========
@app.get("/v1")
async def v1_root():
    """LobeChat 连接测试接口"""
    return {"status": "ok", "message": "HR AI Gateway is running"}

@app.get("/v1/chat/completions")
async def chat_completions_get():
    """LobeChat GET 请求支持（测试连接用）"""
    return {"status": "ok"}
