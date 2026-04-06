# -*- coding: utf-8 -*-
"""
系统设置 API
"""

from typing import Dict, Any
from pydantic import BaseModel
from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer

router = APIRouter()
security = HTTPBearer(auto_error=False)  # 开发环境暂时禁用认证


class LLMConfig(BaseModel):
    """LLM 配置"""
    provider: str
    model: str
    api_base: str
    api_key_masked: str
    temperature: float
    max_tokens: int
    timeout: int


class SecurityPolicy(BaseModel):
    """安全策略"""
    data_masking_enabled: bool
    confirmation_required_actions: list
    ai_forbidden_actions: list
    audit_level: str
    session_timeout_minutes: int


class SystemInfo(BaseModel):
    """系统信息"""
    version: str
    python_version: str
    crewai_version: str
    langchain_version: str
    uptime_seconds: int


@router.get("/llm-config")
async def get_llm_config(token: str = Depends(security)):
    """获取 LLM 配置"""
    return LLMConfig(
        provider="kimi",
        model="moonshot-v1-8k",
        api_base="https://api.moonshot.cn/v1",
        api_key_masked="sk-****************************",
        temperature=0.7,
        max_tokens=2000,
        timeout=30,
    )


@router.put("/llm-config")
async def update_llm_config(
    config: Dict[str, Any],
    token: str = Depends(security),
):
    """更新 LLM 配置"""
    return {"status": "updated", "config": config}


@router.get("/security-policy")
async def get_security_policy(token: str = Depends(security)):
    """获取安全策略"""
    return SecurityPolicy(
        data_masking_enabled=True,
        confirmation_required_actions=["submit_approval", "export_data", "send_notification"],
        ai_forbidden_actions=["delete_employee", "adjust_salary", "bulk_operations"],
        audit_level="high",
        session_timeout_minutes=30,
    )


@router.put("/security-policy")
async def update_security_policy(
    policy: Dict[str, Any],
    token: str = Depends(security),
):
    """更新安全策略"""
    return {"status": "updated", "policy": policy}


@router.get("/system-info")
async def get_system_info(token: str = Depends(security)):
    """获取系统信息"""
    return SystemInfo(
        version="1.0.0",
        python_version="3.11.0",
        crewai_version="0.80.0",
        langchain_version="0.3.0",
        uptime_seconds=86400,
    )


@router.get("/environment")
async def get_environment(token: str = Depends(security)):
    """获取环境变量配置（脱敏后）"""
    return {
        "LLM_PROVIDER": "kimi",
        "REDIS_HOST": "localhost",
        "MYSQL_HOST": "localhost",
        "MILVUS_HOST": "localhost",
        "SSO_ENABLED": "true",
        "FEISHU_ENABLED": "true",
    }
