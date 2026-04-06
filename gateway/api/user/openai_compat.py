# -*- coding: utf-8 -*-
"""
OpenAI 兼容接口 - 供 LobeChat 等第三方客户端连接
实现 /v1/chat/completions (SSE 流式) 和 /v1/models
支持调用真实的 CrewAI Agent Core
"""

import json
import time
import asyncio
import uuid
import logging
from typing import List, Optional
from pydantic import BaseModel

from fastapi import APIRouter, Request
from fastapi.responses import StreamingResponse

router = APIRouter()
logger = logging.getLogger(__name__)

# Agent Core 延迟导入
_agent_core = None


def get_agent_core():
    """获取 Agent Core 实例（延迟初始化）"""
    global _agent_core
    if _agent_core is None:
        try:
            from agent_core.main import get_agent_core as _get_core
            _agent_core = _get_core()
            logger.info("OpenAI 兼容接口: Agent Core 初始化成功")
        except Exception as e:
            logger.error(f"OpenAI 兼容接口: Agent Core 初始化失败: {e}")
            # 返回 None，让调用方处理
    return _agent_core


# ========== OpenAI 兼容数据模型 ==========

class ChatMessage(BaseModel):
    role: str
    content: str


class OpenAIChatRequest(BaseModel):
    model: str = "hr-agent"
    messages: List[ChatMessage]
    stream: bool = True
    temperature: float = 0.7
    max_tokens: int = 2048


class OpenAIModel(BaseModel):
    id: str
    object: str = "model"
    created: int = 0
    owned_by: str = "hr-ai"


# ========== 模型列表 ==========

@router.get("/v1/models")
async def list_models():
    """返回可用模型列表（对应智能体）"""
    models = [
        {"id": "hr-agent", "name": "HR 智能助手（通用）"},
        {"id": "leave-assistant", "name": "请假助手"},
        {"id": "attendance-checker", "name": "考勤查询"},
        {"id": "recruitment", "name": "招聘专员"},
        {"id": "interviewer", "name": "面试官"},
        {"id": "onboarding", "name": "入职助手"},
        {"id": "training", "name": "培训助手"},
        {"id": "performance", "name": "绩效查询"},
        {"id": "compensation", "name": "薪酬查询"},
        {"id": "employee_relations", "name": "员工关系"},
        {"id": "offboarding", "name": "离职助手"},
        {"id": "general_assistant", "name": "通用助手"},
    ]
    return {
        "object": "list",
        "data": [
            OpenAIModel(
                id=m["id"],
                created=int(time.time()),
                owned_by="hr-ai",
            ).model_dump()
            for m in models
        ],
    }


# ========== 核心对话处理 ==========

async def call_agent_for_response(agent_id: str, user_message: str) -> str:
    """
    调用 Agent Core 获取响应
    
    Args:
        agent_id: 智能体 ID
        user_message: 用户消息
    
    Returns:
        AI 响应文本
    """
    try:
        agent_core = get_agent_core()
        
        if agent_core is None:
            logger.warning("Agent Core 不可用，返回模拟响应")
            return _get_fallback_response(user_message)
        
        # 获取智能体
        agent = agent_core.get_agent(agent_id)
        
        if agent is None:
            # 尝试通用助手
            agent = agent_core.get_agent("general_assistant") or agent_core.get_agent("hr-agent")
            if agent is None:
                return _get_fallback_response(user_message)
            agent_id = "general_assistant"
        
        # 创建任务并执行
        from crewai import Task
        
        task = Task(
            description=user_message,
            agent=agent,
            expected_output="简洁、自然的回复"
        )
        
        crew = agent_core.create_crew(
            crew_id=f"openai_{uuid.uuid4().hex[:8]}",
            agents=[agent],
            tasks=[task],
        )
        
        # 在线程池中执行（因为 CrewAI 是同步的）
        loop = asyncio.get_event_loop()
        result = await loop.run_in_executor(
            None,
            lambda: crew.kickoff(inputs={"user_input": user_message})
        )
        
        return str(result) if result else "抱歉，无法处理您的请求。"
        
    except Exception as e:
        logger.error(f"Agent 调用失败: {e}")
        return _get_fallback_response(user_message, error=str(e))


def _get_fallback_response(message: str, error: str = None) -> str:
    """降级响应（当 Agent Core 不可用时）"""
    if error:
        return f"抱歉，服务暂时不可用。\n\n错误信息: {error[:100]}"
    
    # 简单的意图识别
    if "请假" in message or "假期" in message:
        return "好的，我来帮您处理请假申请。请告诉我：请假的开始日期、结束日期和请假原因。"
    elif "考勤" in message or "打卡" in message:
        return "正在查询您的考勤记录...\n\n上月考勤汇总：\n- 正常出勤：22 天\n- 请假：2 天\n- 迟到：0 次\n\n如需查看详细记录，请告诉我具体日期范围。"
    elif "招聘" in message or "简历" in message:
        return "我是您的招聘助手，可以帮您：\n1. 搜索候选人\n2. 查看简历\n3. 安排面试\n\n请问您需要哪项服务？"
    elif "工资" in message or "薪酬" in message:
        return "我可以帮您查询薪酬信息。请问您想了解：\n1. 本月工资明细\n2. 历史工资记录\n3. 社保公积金缴纳情况"
    else:
        return f"收到您的消息：{message}\n\n作为 HR 智能助手，我可以帮您处理：\n- 请假申请\n- 考勤查询\n- 招聘信息\n- 绩效查询\n- 薪酬查询\n\n请问有什么可以帮您？"


# ========== 对话接口 ==========

@router.post("/v1/chat/completions")
async def chat_completions(request: OpenAIChatRequest):
    """
    OpenAI 兼容的对话接口
    LobeChat 会调用此接口
    """
    # 提取最后一条用户消息
    user_message = ""
    for msg in reversed(request.messages):
        if msg.role == "user":
            user_message = msg.content
            break

    if not user_message:
        return {
            "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
            "object": "chat.completion",
            "model": request.model,
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": "请问有什么可以帮您？"},
                "finish_reason": "stop",
            }],
        }

    if request.stream:
        return StreamingResponse(
            _stream_response(request.model, user_message),
            media_type="text/event-stream",
            headers={
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
                "X-Accel-Buffering": "no",
            },
        )
    else:
        # 非流式
        result = await call_agent_for_response(request.model, user_message)
        return {
            "id": f"chatcmpl-{uuid.uuid4().hex[:12]}",
            "object": "chat.completion",
            "model": request.model,
            "choices": [{
                "index": 0,
                "message": {"role": "assistant", "content": result},
                "finish_reason": "stop",
            }],
            "usage": {
                "prompt_tokens": len(user_message),
                "completion_tokens": len(result),
                "total_tokens": len(user_message) + len(result),
            },
        }


async def _stream_response(model: str, user_message: str):
    """SSE 流式输出，格式兼容 OpenAI"""
    result = await call_agent_for_response(model, user_message)
    chat_id = f"chatcmpl-{uuid.uuid4().hex[:12]}"

    # 逐字/逐块发送
    chunk_size = 4
    for i in range(0, len(result), chunk_size):
        chunk = result[i:i + chunk_size]
        data = {
            "id": chat_id,
            "object": "chat.completion.chunk",
            "model": model,
            "choices": [{
                "index": 0,
                "delta": {"content": chunk},
                "finish_reason": None,
            }],
        }
        yield f"data: {json.dumps(data, ensure_ascii=False)}\n\n"
        await asyncio.sleep(0.03)

    # 发送结束标记
    done_data = {
        "id": chat_id,
        "object": "chat.completion.chunk",
        "model": model,
        "choices": [{
            "index": 0,
            "delta": {},
            "finish_reason": "stop",
        }],
    }
    yield f"data: {json.dumps(done_data)}\n\n"
    yield "data: [DONE]\n\n"
