# -*- coding: utf-8 -*-
"""
工作流管理 API - 连接真实 YAML 配置
"""

from typing import List, Optional, Dict, Any
from pydantic import BaseModel
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer

from gateway.core.config_manager import config_manager

router = APIRouter()
security = HTTPBearer(auto_error=False)


class WorkflowCreate(BaseModel):
    """创建工作流"""
    name: str
    description: str
    trigger_keywords: List[str] = []
    agents: List[str] = []
    steps: List[Dict[str, Any]] = []
    timeout: int = 300


class WorkflowUpdate(BaseModel):
    """更新工作流"""
    name: Optional[str] = None
    description: Optional[str] = None
    trigger_keywords: Optional[List[str]] = None
    agents: Optional[List[str]] = None
    steps: Optional[List[Dict[str, Any]]] = None
    timeout: Optional[int] = None
    enabled: Optional[bool] = None


@router.get("/workflows")
async def list_workflows(
    enabled: Optional[bool] = None,
    token: str = Depends(security),
):
    """获取工作流列表"""
    workflows = config_manager.get_workflows()
    
    # 转换为列表
    workflow_list = []
    for workflow_id, workflow_config in workflows.items():
        workflow_data = {"id": workflow_id, **workflow_config}
        
        # 提取所有涉及的 agents
        agents = []
        steps = workflow_config.get("steps", [])
        for step in steps:
            if "agent" in step and step["agent"] not in agents:
                agents.append(step["agent"])
        
        # 添加 agents 字段（前端需要）
        workflow_data["agents"] = agents
        
        # 添加默认 enabled 字段
        if "enabled" not in workflow_data:
            workflow_data["enabled"] = True
        
        # 过滤
        if enabled is not None and workflow_data.get("enabled", True) != enabled:
            continue
        
        workflow_list.append(workflow_data)
    
    return {"total": len(workflow_list), "workflows": workflow_list}


@router.get("/workflows/{workflow_id}")
async def get_workflow(workflow_id: str, token: str = Depends(security)):
    """获取工作流详情"""
    workflow = config_manager.get_workflow(workflow_id)
    if not workflow:
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    return {"id": workflow_id, **workflow}


@router.post("/workflows")
async def create_workflow(data: WorkflowCreate, token: str = Depends(security)):
    """创建工作流"""
    workflow_id = data.name.lower().replace(" ", "_")
    
    # 检查是否已存在
    if config_manager.get_workflow(workflow_id):
        raise HTTPException(status_code=400, detail="工作流 ID 已存在")
    
    # 准备数据
    workflow_data = {
        "name": data.name,
        "description": data.description,
        "trigger_keywords": data.trigger_keywords,
        "agents": data.agents,
        "steps": data.steps,
        "timeout": data.timeout,
        "enabled": True
    }
    
    # 保存
    if not config_manager.create_workflow(workflow_id, workflow_data):
        raise HTTPException(status_code=500, detail="创建工作流失败")
    
    return {"id": workflow_id, **workflow_data}


@router.put("/workflows/{workflow_id}")
async def update_workflow(
    workflow_id: str,
    data: WorkflowUpdate,
    token: str = Depends(security),
):
    """更新工作流"""
    # 检查是否存在
    if not config_manager.get_workflow(workflow_id):
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    # 准备更新数据
    update_data = data.model_dump(exclude_unset=True)
    
    # 更新
    if not config_manager.update_workflow(workflow_id, update_data):
        raise HTTPException(status_code=500, detail="更新工作流失败")
    
    # 返回更新后的数据
    workflow = config_manager.get_workflow(workflow_id)
    return {"id": workflow_id, **workflow}


@router.delete("/workflows/{workflow_id}")
async def delete_workflow(workflow_id: str, token: str = Depends(security)):
    """删除工作流"""
    if not config_manager.get_workflow(workflow_id):
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    if not config_manager.delete_workflow(workflow_id):
        raise HTTPException(status_code=500, detail="删除工作流失败")
    
    return {"status": "deleted", "workflow_id": workflow_id}


@router.get("/workflows/{workflow_id}/executions")
async def get_workflow_executions(
    workflow_id: str,
    limit: int = 20,
    token: str = Depends(security),
):
    """获取工作流执行记录"""
    # 检查工作流是否存在
    if not config_manager.get_workflow(workflow_id):
        raise HTTPException(status_code=404, detail="工作流不存在")
    
    # 模拟执行记录（后续可以接入真实的执行记录）
    return {
        "workflow_id": workflow_id,
        "executions": [
            {
                "id": "exec_001",
                "workflow_id": workflow_id,
                "status": "completed",
                "started_at": "2026-04-04T10:00:00Z",
                "completed_at": "2026-04-04T10:02:30Z",
                "duration_seconds": 150,
                "user_id": "user_001",
            },
            {
                "id": "exec_002",
                "workflow_id": workflow_id,
                "status": "failed",
                "started_at": "2026-04-04T09:30:00Z",
                "completed_at": "2026-04-04T09:31:00Z",
                "duration_seconds": 60,
                "user_id": "user_002",
                "error": "执行超时",
            },
        ]
    }