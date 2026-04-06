# -*- coding: utf-8 -*-
"""
智能体管理 API - 连接真实 YAML 配置
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer

from gateway.core.config_manager import config_manager

router = APIRouter()
security = HTTPBearer(auto_error=False)


class AgentCreate(BaseModel):
    """创建智能体"""
    name: str
    role: str
    goal: str
    backstory: Optional[str] = ""
    tools: List[str] = []
    max_iterations: int = 5
    llm_model: str = "kimi"
    temperature: float = 0.7
    allow_delegation: bool = False
    verbose: bool = True


class AgentUpdate(BaseModel):
    """更新智能体"""
    name: Optional[str] = None
    role: Optional[str] = None
    goal: Optional[str] = None
    backstory: Optional[str] = None
    tools: Optional[List[str]] = None
    max_iterations: Optional[int] = None
    llm_model: Optional[str] = None
    temperature: Optional[float] = None
    enabled: Optional[bool] = None
    allow_delegation: Optional[bool] = None
    verbose: Optional[bool] = None


@router.get("/agents")
async def list_agents(
    enabled: Optional[bool] = None,
    role: Optional[str] = None,
    token: str = Depends(security),
):
    """获取智能体列表"""
    agents = config_manager.get_agents()
    
    # 转换为列表
    agent_list = []
    for agent_id, agent_config in agents.items():
        agent_data = {"id": agent_id, **agent_config}
        
        # 过滤
        if enabled is not None and agent_data.get("enabled", True) != enabled:
            continue
        if role and role not in agent_data.get("required_roles", []):
            continue
        
        agent_list.append(agent_data)
    
    return {"total": len(agent_list), "agents": agent_list}


@router.get("/agents/{agent_id}")
async def get_agent(agent_id: str, token: str = Depends(security)):
    """获取智能体详情"""
    agent = config_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="智能体不存在")
    
    return {"id": agent_id, **agent}


@router.post("/agents")
async def create_agent(data: AgentCreate, token: str = Depends(security)):
    """创建智能体"""
    agent_id = data.name.lower().replace(" ", "_")
    
    # 检查是否已存在
    if config_manager.get_agent(agent_id):
        raise HTTPException(status_code=400, detail="智能体 ID 已存在")
    
    # 准备数据
    agent_data = {
        "name": data.name,
        "role": data.role,
        "goal": data.goal,
        "backstory": data.backstory or "",
        "tools": data.tools,
        "max_iterations": data.max_iterations,
        "llm": data.llm_model,  # YAML 中使用 llm 字段
        "temperature": data.temperature,
        "allow_delegation": data.allow_delegation,
        "verbose": data.verbose,
        "enabled": True,
        "required_roles": [],
        "audit_level": "basic"
    }
    
    # 保存
    if not config_manager.create_agent(agent_id, agent_data):
        raise HTTPException(status_code=500, detail="创建智能体失败")
    
    return {"id": agent_id, **agent_data}


@router.put("/agents/{agent_id}")
async def update_agent(
    agent_id: str,
    data: AgentUpdate,
    token: str = Depends(security),
):
    """更新智能体"""
    # 检查是否存在
    if not config_manager.get_agent(agent_id):
        raise HTTPException(status_code=404, detail="智能体不存在")
    
    # 准备更新数据
    update_data = data.model_dump(exclude_unset=True)
    
    # 处理字段映射
    if "llm_model" in update_data:
        update_data["llm"] = update_data.pop("llm_model")
    
    # 更新
    if not config_manager.update_agent(agent_id, update_data):
        raise HTTPException(status_code=500, detail="更新智能体失败")
    
    # 返回更新后的数据
    agent = config_manager.get_agent(agent_id)
    return {"id": agent_id, **agent}


@router.delete("/agents/{agent_id}")
async def delete_agent(agent_id: str, token: str = Depends(security)):
    """删除智能体"""
    if not config_manager.get_agent(agent_id):
        raise HTTPException(status_code=404, detail="智能体不存在")
    
    if not config_manager.delete_agent(agent_id):
        raise HTTPException(status_code=500, detail="删除智能体失败")
    
    return {"status": "deleted", "agent_id": agent_id}


@router.post("/agents/{agent_id}/toggle")
async def toggle_agent(agent_id: str, token: str = Depends(security)):
    """启用/禁用智能体"""
    agent = config_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="智能体不存在")
    
    # 切换状态
    new_status = not agent.get("enabled", True)
    
    if not config_manager.update_agent(agent_id, {"enabled": new_status}):
        raise HTTPException(status_code=500, detail="切换状态失败")
    
    return {"id": agent_id, "enabled": new_status}


@router.post("/agents/{agent_id}/test")
async def test_agent(
    agent_id: str,
    test_input: str = "你好",
    token: str = Depends(security)
):
    """测试智能体"""
    agent = config_manager.get_agent(agent_id)
    if not agent:
        raise HTTPException(status_code=404, detail="智能体不存在")
    
    # 模拟测试（后续可以接入真实的 Agent 测试）
    return {
        "agent_id": agent_id,
        "agent_name": agent.get("name", ""),
        "test_input": test_input,
        "test_output": f"[模拟响应] 收到输入: '{test_input}'，来自 {agent.get('name', agent_id)}",
        "execution_time_ms": 1234,
        "status": "success",
    }