# -*- coding: utf-8 -*-
"""
工具管理 API - 连接真实 YAML 配置
"""

from typing import List, Optional
from fastapi import APIRouter, HTTPException, Depends
from fastapi.security import HTTPBearer

from gateway.core.config_manager import config_manager

router = APIRouter()
security = HTTPBearer(auto_error=False)


@router.get("/tools")
async def list_tools(
    enabled: Optional[bool] = None,
    category: Optional[str] = None,
    token: str = Depends(security),
):
    """获取工具列表"""
    tools = config_manager.get_tools()
    
    # 转换为列表
    tool_list = []
    for tool_name, tool_config in tools.items():
        tool_data = {"id": tool_name, "name": tool_name, **tool_config}
        
        # 过滤
        if enabled is not None and tool_data.get("enabled", True) != enabled:
            continue
        if category and tool_data.get("category") != category:
            continue
        
        tool_list.append(tool_data)
    
    return {"total": len(tool_list), "tools": tool_list}


@router.get("/tools/{tool_name}")
async def get_tool(tool_name: str, token: str = Depends(security)):
    """获取工具详情"""
    tool = config_manager.get_tool(tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail="工具不存在")
    
    return {"id": tool_name, "name": tool_name, **tool}


@router.post("/tools/{tool_name}/test")
async def test_tool(
    tool_name: str,
    parameters: dict,
    token: str = Depends(security),
):
    """测试工具"""
    tool = config_manager.get_tool(tool_name)
    if not tool:
        raise HTTPException(status_code=404, detail="工具不存在")
    
    # 模拟测试（后续可以接入真实的工具测试）
    return {
        "tool_id": tool_name,
        "tool_name": tool.get("name", tool_name),
        "parameters": parameters,
        "result": f"[模拟] 工具 {tool_name} 执行成功",
        "execution_time_ms": 234,
        "status": "success",
    }