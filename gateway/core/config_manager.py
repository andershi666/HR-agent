# -*- coding: utf-8 -*-
"""
配置管理器 - YAML 配置文件读写
"""

import os
import yaml
from pathlib import Path
from typing import Dict, Any, Optional
from threading import Lock
from datetime import datetime

# 配置文件路径
PROJECT_ROOT = Path(__file__).parent.parent.parent
AGENT_CORE_PATH = PROJECT_ROOT / "agent-core"
CONFIG_PATH = AGENT_CORE_PATH / "config"

class ConfigManager:
    """配置管理器 - 单例模式"""
    
    _instance = None
    _lock = Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
        
        self.config_path = CONFIG_PATH
        self._file_locks = {}
        self._initialized = True
    
    def _get_file_lock(self, file_path: Path) -> Lock:
        """获取文件锁"""
        if str(file_path) not in self._file_locks:
            self._file_locks[str(file_path)] = Lock()
        return self._file_locks[str(file_path)]
    
    def load_yaml(self, filename: str) -> Optional[Dict[str, Any]]:
        """加载 YAML 配置文件"""
        file_path = self.config_path / filename
        lock = self._get_file_lock(file_path)
        
        with lock:
            try:
                if not file_path.exists():
                    return None
                
                with open(file_path, 'r', encoding='utf-8') as f:
                    return yaml.safe_load(f) or {}
            except Exception as e:
                print(f"加载配置文件失败 {filename}: {str(e)}")
                return None
    
    def save_yaml(self, filename: str, config: Dict[str, Any]) -> bool:
        """保存 YAML 配置文件"""
        file_path = self.config_path / filename
        lock = self._get_file_lock(file_path)
        
        with lock:
            try:
                # 备份原文件
                backup_path = file_path.with_suffix('.yaml.bak')
                if file_path.exists():
                    import shutil
                    shutil.copy2(str(file_path), str(backup_path))
                
                # 写入新配置
                with open(file_path, 'w', encoding='utf-8') as f:
                    yaml.dump(config, f, allow_unicode=True, default_flow_style=False, sort_keys=False)
                
                return True
            except Exception as e:
                print(f"保存配置文件失败 {filename}: {str(e)}")
                return False
    
    # ==================== Agents 管理 ====================
    
    def get_agents(self) -> Dict[str, Any]:
        """获取所有 Agent 配置"""
        config = self.load_yaml("agents.yaml")
        if not config:
            return {}
        return config.get("agents", {})
    
    def get_agent(self, agent_id: str) -> Optional[Dict[str, Any]]:
        """获取单个 Agent 配置"""
        agents = self.get_agents()
        return agents.get(agent_id)
    
    def create_agent(self, agent_id: str, agent_data: Dict[str, Any]) -> bool:
        """创建 Agent"""
        config = self.load_yaml("agents.yaml") or {"agents": {}}
        
        if agent_id in config.get("agents", {}):
            return False
        
        # 添加时间戳
        now = datetime.now().isoformat()
        agent_data["created_at"] = now
        agent_data["updated_at"] = now
        
        config["agents"][agent_id] = agent_data
        return self.save_yaml("agents.yaml", config)
    
    def update_agent(self, agent_id: str, agent_data: Dict[str, Any]) -> bool:
        """更新 Agent"""
        config = self.load_yaml("agents.yaml")
        if not config or agent_id not in config.get("agents", {}):
            return False
        
        # 更新时间戳
        agent_data["updated_at"] = datetime.now().isoformat()
        
        # 合并更新
        config["agents"][agent_id].update(agent_data)
        return self.save_yaml("agents.yaml", config)
    
    def delete_agent(self, agent_id: str) -> bool:
        """删除 Agent"""
        config = self.load_yaml("agents.yaml")
        if not config or agent_id not in config.get("agents", {}):
            return False
        
        del config["agents"][agent_id]
        return self.save_yaml("agents.yaml", config)
    
    # ==================== Tools 管理 ====================
    
    def get_tools(self) -> Dict[str, Any]:
        """获取所有工具配置"""
        config = self.load_yaml("tools.yaml")
        if not config:
            return {}
        return config.get("tools", {})
    
    def get_tool(self, tool_name: str) -> Optional[Dict[str, Any]]:
        """获取单个工具配置"""
        tools = self.get_tools()
        return tools.get(tool_name)
    
    # ==================== Workflows 管理 ====================
    
    def get_workflows(self) -> Dict[str, Any]:
        """获取所有工作流配置"""
        config = self.load_yaml("workflows.yaml")
        if not config:
            return {}
        return config.get("workflows", {})
    
    def get_workflow(self, workflow_id: str) -> Optional[Dict[str, Any]]:
        """获取单个工作流配置"""
        workflows = self.get_workflows()
        return workflows.get(workflow_id)
    
    def create_workflow(self, workflow_id: str, workflow_data: Dict[str, Any]) -> bool:
        """创建工作流"""
        config = self.load_yaml("workflows.yaml") or {"workflows": {}}
        
        if workflow_id in config.get("workflows", {}):
            return False
        
        now = datetime.now().isoformat()
        workflow_data["created_at"] = now
        workflow_data["updated_at"] = now
        
        config["workflows"][workflow_id] = workflow_data
        return self.save_yaml("workflows.yaml", config)
    
    def update_workflow(self, workflow_id: str, workflow_data: Dict[str, Any]) -> bool:
        """更新工作流"""
        config = self.load_yaml("workflows.yaml")
        if not config or workflow_id not in config.get("workflows", {}):
            return False
        
        workflow_data["updated_at"] = datetime.now().isoformat()
        config["workflows"][workflow_id].update(workflow_data)
        return self.save_yaml("workflows.yaml", config)
    
    def delete_workflow(self, workflow_id: str) -> bool:
        """删除工作流"""
        config = self.load_yaml("workflows.yaml")
        if not config or workflow_id not in config.get("workflows", {}):
            return False
        
        del config["workflows"][workflow_id]
        return self.save_yaml("workflows.yaml", config)

# 全局单例
config_manager = ConfigManager()