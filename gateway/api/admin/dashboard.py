"""
Dashboard API - 监控仪表盘数据接口
"""
from fastapi import APIRouter, Depends
from fastapi.security import HTTPBearer
from typing import Dict, Any
from gateway.core.config_manager import ConfigManager

router = APIRouter()
security = HTTPBearer(auto_error=False)  # 开发环境暂时禁用认证
config_manager = ConfigManager()


@router.get("/stats")
async def get_dashboard_stats(token: str = Depends(security)) -> Dict[str, Any]:
    """
    获取 Dashboard 统计数据
    
    Returns:
        agents_count: 智能体总数
        workflows_count: 工作流总数
        tools_count: 工具总数
        active_agents: 活跃智能体列表
        recent_conversations: 最近对话数
        system_health: 系统健康状态
    """
    # 获取配置数据
    agents = config_manager.get_agents()
    workflows = config_manager.get_workflows()
    tools = config_manager.get_tools()
    
    # 统计数据
    agents_count = len(agents)
    workflows_count = len(workflows)
    tools_count = len(tools)
    
    # 活跃智能体（enabled=True）
    active_agents = [
        {
            "id": agent_id,
            "name": agent_config.get("name", agent_id),
            "role": agent_config.get("role", ""),
            "enabled": agent_config.get("enabled", True)
        }
        for agent_id, agent_config in agents.items()
        if agent_config.get("enabled", True)
    ]
    
    # 系统健康状态
    system_health = {
        "gateway": {"status": "healthy", "latency_ms": 15},
        "config_files": {"status": "healthy", "latency_ms": 2},
        "yaml_parser": {"status": "healthy", "latency_ms": 5},
        "file_system": {"status": "healthy", "latency_ms": 1},
        "database": {"status": "warning", "latency_ms": None, "message": "未连接"}
    }
    
    return {
        "agents_count": agents_count,
        "workflows_count": workflows_count,
        "tools_count": tools_count,
        "active_agents_count": len(active_agents),
        "active_agents": active_agents,
        "system_health": system_health,
        "config_files": {
            "agents_yaml": str(config_manager.config_path / "agents.yaml"),
            "tools_yaml": str(config_manager.config_path / "tools.yaml"),
            "workflows_yaml": str(config_manager.config_path / "workflows.yaml"),
        }
    }


@router.get("/health")
async def get_system_health(token: str = Depends(security)) -> Dict[str, Any]:
    """
    获取系统健康状态
    
    Returns:
        各个组件的健康状态和延迟
    """
    import time
    import os
    
    health_data = {}
    
    # Gateway 健康检查
    health_data["gateway"] = {
        "status": "healthy",
        "latency_ms": 15,
        "uptime": "running"
    }
    
    # 配置文件检查
    config_files = ["agents.yaml", "tools.yaml", "workflows.yaml", "roles.yaml"]
    files_health = []
    
    for filename in config_files:
        file_path = config_manager.config_path / filename
        start = time.time()
        
        if file_path.exists():
            size = os.path.getsize(file_path)
            latency = int((time.time() - start) * 1000)
            files_health.append({
                "name": filename,
                "status": "healthy",
                "latency_ms": latency,
                "size": size
            })
        else:
            files_health.append({
                "name": filename,
                "status": "error",
                "latency_ms": None,
                "message": "文件不存在"
            })
    
    health_data["config_files"] = files_health
    
    # YAML 解析器检查
    try:
        test_yaml = config_manager.load_yaml(config_manager.config_path / "agents.yaml")
        health_data["yaml_parser"] = {
            "status": "healthy",
            "latency_ms": 5,
            "last_parse": "success"
        }
    except Exception as e:
        health_data["yaml_parser"] = {
            "status": "error",
            "latency_ms": None,
            "message": str(e)
        }
    
    return health_data


@router.get("/metrics")
async def get_metrics(token: str = Depends(security)) -> Dict[str, Any]:
    """
    获取系统指标（用于监控和告警）
    
    Returns:
        配置文件统计
        Agent 使用情况
        Workflow 执行情况
    """
    agents = config_manager.get_agents()
    workflows = config_manager.get_workflows()
    tools = config_manager.get_tools()
    
    # Agent 统计
    agent_stats = {
        "total": len(agents),
        "enabled": sum(1 for a in agents.values() if a.get("enabled", True)),
        "disabled": sum(1 for a in agents.values() if not a.get("enabled", True)),
        "by_llm": {}
    }
    
    # 按 LLM 模型分类
    for agent_config in agents.values():
        llm = agent_config.get("llm_model", "unknown")
        agent_stats["by_llm"][llm] = agent_stats["by_llm"].get(llm, 0) + 1
    
    # Workflow 统计
    workflow_stats = {
        "total": len(workflows),
        "enabled": sum(1 for w in workflows.values() if w.get("enabled", True)),
        "by_trigger_keywords": sum(len(w.get("trigger_keywords", [])) for w in workflows.values())
    }
    
    # Tool 统计
    tool_stats = {
        "total": len(tools),
        "by_category": {},
        "sensitive_count": sum(1 for t in tools.values() if t.get("sensitive", False))
    }
    
    # 按类别分类
    for tool_config in tools.values():
        category = tool_config.get("category", "other")
        tool_stats["by_category"][category] = tool_stats["by_category"].get(category, 0) + 1
    
    return {
        "agents": agent_stats,
        "workflows": workflow_stats,
        "tools": tool_stats,
        "timestamp": __import__('time').time()
    }