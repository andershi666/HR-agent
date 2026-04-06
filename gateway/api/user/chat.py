# -*- coding: utf-8 -*-
"""
对话 API - SSE 流式响应
支持调用真实的 Agent Core (CrewAI + LangChain)
"""

import json
import asyncio
import logging
from typing import Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel

from fastapi import APIRouter, Depends, HTTPException
from fastapi.security import HTTPBearer
from sse_starlette.sse import EventSourceResponse

router = APIRouter()
security = HTTPBearer()
logger = logging.getLogger(__name__)

# Agent Core 单例
_agent_core = None


def get_agent_core():
    """获取 Agent Core 实例（延迟初始化）"""
    global _agent_core
    if _agent_core is None:
        try:
            from agent_core.main import get_agent_core as _get_core
            _agent_core = _get_core()
            logger.info("Agent Core 初始化成功")
        except Exception as e:
            logger.error(f"Agent Core 初始化失败: {e}")
            raise HTTPException(status_code=503, detail=f"Agent Core 不可用: {e}")
    return _agent_core


class ChatRequest(BaseModel):
    """对话请求"""
    message: str
    conversation_id: Optional[str] = None
    workflow_name: Optional[str] = None
    context: Optional[Dict[str, Any]] = None


class ChatResponse(BaseModel):
    """对话响应"""
    conversation_id: str
    message: str
    agent_id: Optional[str] = None
    tool_calls: list = []


async def call_agent_core(
    agent_id: str,
    message: str,
    context: dict
) -> Dict[str, Any]:
    """
    调用 Agent Core 获取响应
    
    Args:
        agent_id: 智能体 ID
        message: 用户消息
        context: 上下文信息
    
    Returns:
        响应结果
    """
    try:
        agent_core = get_agent_core()
        agent = agent_core.get_agent(agent_id)
        
        if agent is None:
            # 尝试使用通用助手
            agent = agent_core.get_agent("general_assistant") or agent_core.get_agent("hr-agent")
            if agent is None:
                return {
                    "message": "抱歉，当前没有可用的智能体处理您的请求。",
                    "agent_id": "unknown",
                    "intent": "error",
                }
            agent_id = "general_assistant" if agent_id != "general_assistant" else "general_assistant"
        
        # 添加上下文到记忆
        if context.get("conversation_id"):
            agent_core.add_conversation(
                context["conversation_id"],
                "user",
                message
            )
        
        # 创建任务并执行
        from crewai import Task
        
        task = Task(
            description=message,
            agent=agent,
            expected_output="简洁、自然的回复"
        )
        
        # 执行任务（异步）
        loop = asyncio.get_event_loop()
        crew = agent_core.create_crew(
            crew_id=f"chat_{context.get('conversation_id', 'default')}",
            agents=[agent],
            tasks=[task],
            process=None,  # 单智能体不需要 process
        )
        
        # 在线程池中执行 CrewAI（因为它是同步的）
        result = await loop.run_in_executor(
            None,
            lambda: crew.kickoff(inputs={"user_input": message})
        )
        
        response_text = str(result) if result else "抱歉，我无法处理您的请求。"
        
        # 添加回复到记忆
        if context.get("conversation_id"):
            agent_core.add_conversation(
                context["conversation_id"],
                "assistant",
                response_text
            )
        
        return {
            "message": response_text,
            "agent_id": agent_id,
            "intent": "chat",
        }
        
    except Exception as e:
        logger.error(f"Agent Core 调用失败: {e}")
        return {
            "message": f"抱歉，服务暂时不可用。请稍后再试。\n\n错误信息: {str(e)}",
            "agent_id": agent_id,
            "intent": "error",
        }


async def chat_event_generator(
    request: ChatRequest,
    agent_id: str,
    user_info: dict
):
    """生成 SSE 事件流"""
    import uuid

    conversation_id = request.conversation_id or str(uuid.uuid4())

    # 1. 发送开始事件
    yield {
        "event": "start",
        "data": json.dumps({
            "conversation_id": conversation_id,
            "status": "processing",
            "agent_id": agent_id,
        }),
    }

    try:
        # 2. 构建上下文
        context = {
            "user_id": user_info.get("user_id", "anonymous"),
            "role": user_info.get("role", "employee"),
            "conversation_id": conversation_id,
            **(request.context or {}),
        }

        # 3. 调用 Agent Core
        yield {
            "event": "tool_start",
            "data": json.dumps({
                "tool": f"agent:{agent_id}",
                "status": "running",
            }),
        }

        result = await call_agent_core(agent_id, request.message, context)

        yield {
            "event": "tool_end",
            "data": json.dumps({
                "tool": f"agent:{agent_id}",
                "status": "completed",
                "result": result.get("message", "")[:100],
            }),
        }

        # 4. 发送消息片段（流式输出）
        message = result.get("message", "")
        
        # 模拟打字效果，分段发送
        if len(message) > 0:
            # 首先发送完整内容类型标记
            yield {
                "event": "message",
                "data": json.dumps({
                    "content": message,
                    "done": True,
                    "full": True,
                }),
            }
        else:
            yield {
                "event": "message",
                "data": json.dumps({
                    "content": "抱歉，没有收到回复。",
                    "done": True,
                }),
            }

        # 5. 发送完成事件
        yield {
            "event": "done",
            "data": json.dumps({
                "conversation_id": conversation_id,
                "agent_id": result.get("agent_id"),
                "intent": result.get("intent"),
                "message_count": 1,
            }),
        }

    except Exception as e:
        logger.error(f"SSE 生成失败: {e}")
        yield {
            "event": "error",
            "data": json.dumps({
                "error": str(e),
                "conversation_id": conversation_id,
            }),
        }


@router.post("/chat/stream")
async def chat_stream(
    request: ChatRequest,
    agent_id: str = "hr-agent",
    token: str = Depends(security),
):
    """
    SSE 流式对话接口

    支持：
    - 指定智能体
    - 工具执行可视化
    - 流式输出
    """
    # 解析用户信息（实际应从 token 解析）
    user_info = {"user_id": "test_user", "role": "employee"}

    return EventSourceResponse(
        chat_event_generator(request, agent_id, user_info),
        media_type="text/event-stream",
    )


@router.post("/chat", response_model=ChatResponse)
async def chat(
    request: ChatRequest,
    agent_id: str = "hr-agent",
    token: str = Depends(security),
):
    """
    普通对话接口（非流式）

    适用于简单的问答场景
    """
    import uuid

    conversation_id = request.conversation_id or str(uuid.uuid4())

    context = {
        "user_id": "test_user",
        "role": "employee",
        "conversation_id": conversation_id,
        **(request.context or {}),
    }

    result = await call_agent_core(agent_id, request.message, context)

    return ChatResponse(
        conversation_id=conversation_id,
        message=result.get("message", ""),
        agent_id=result.get("agent_id"),
        tool_calls=[],
    )


@router.post("/chat/{conversation_id}/confirm")
async def confirm_action(
    conversation_id: str,
    action_id: str,
    confirmed: bool,
    token: str = Depends(security),
):
    """
    确认危险操作

    用于用户确认 AI 生成的敏感操作（如提交审批、发送通知等）
    """
    try:
        agent_core = get_agent_core()
        return agent_core.safety_middleware.handle_confirmation(
            action_id=action_id,
            confirmed=confirmed,
            conversation_id=conversation_id,
        )
    except Exception as e:
        return {
            "status": "error",
            "error": str(e),
            "action_id": action_id,
            "conversation_id": conversation_id,
        }


# 健康检查端点
@router.get("/chat/health")
async def chat_health():
    """检查 Agent Core 健康状态"""
    try:
        agent_core = get_agent_core()
        return agent_core.health_check()
    except Exception as e:
        return {
            "status": "unhealthy",
            "error": str(e)
        }
