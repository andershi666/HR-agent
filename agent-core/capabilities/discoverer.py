# ============================================
# 动态能力发现服务 (Capabilities Discoverer)
# 根据用户角色返回可用的智能体列表
# ============================================

import logging
from pathlib import Path
from typing import Optional

import yaml

from .models import AgentCapability, CapabilityResponse

logger = logging.getLogger(__name__)


class CapabilitiesDiscoverer:
    """
    能力发现服务

    - 启动时加载 agents.yaml + roles.yaml
    - 根据用户角色合并计算可用智能体
    - 返回结构化 JSON 供前端渲染
    """

    def __init__(
        self,
        agents_config_path: str = "agent-core/config/agents.yaml",
        roles_config_path: str = "agent-core/config/roles.yaml",
    ):
        self.agents_config_path = agents_config_path
        self.roles_config_path = roles_config_path
        self._agents_config: dict = {}
        self._roles_config: dict = {}

    async def load(self):
        """加载配置文件"""
        # 加载智能体配置
        agents_path = Path(self.agents_config_path)
        if agents_path.exists():
            with open(agents_path, "r", encoding="utf-8") as f:
                self._agents_config = yaml.safe_load(f) or {}
            logger.info("Loaded agents config")

        # 加载角色配置
        roles_path = Path(self.roles_config_path)
        if roles_path.exists():
            with open(roles_path, "r", encoding="utf-8") as f:
                self._roles_config = yaml.safe_load(f) or {}
            logger.info("Loaded roles config")

    async def discover(self, role: str = "employee") -> CapabilityResponse:
        """
        发现当前角色的可用能力

        Args:
            role: 用户角色 (employee/hr/manager/candidate)

        Returns:
            CapabilityResponse 包含可用智能体列表
        """
        role_config = self._roles_config.get("roles", {}).get(role, {})
        ai_capabilities = role_config.get("ai_capabilities", {})
        allowed_caps = ai_capabilities.get("allowed", [])
        required_roles_for_agent = role_config.get("data_access", {}).get("allowed_systems", [])

        agents = self._agents_config.get("agents", {})
        capabilities = []

        for agent_id, agent_config in agents.items():
            # 检查智能体是否启用
            if not agent_config.get("enabled", True):
                continue

            # 检查角色是否允许使用
            agent_roles = agent_config.get("required_roles", [])
            if agent_roles and role not in agent_roles:
                continue

            # 构建能力对象
            tools = agent_config.get("tools", [])
            tool_names = [t["name"] for t in tools] if isinstance(tools, list) else tools

            capability = AgentCapability(
                agent_id=agent_id,
                name=agent_config.get("name", agent_id),
                description=agent_config.get("role", ""),
                icon=self._get_icon(agent_id),
                enabled=True,
                example_queries=agent_config.get("example_queries", []),
                available_tools=tool_names,
                required_roles=agent_roles,
                category=self._get_category(agent_id),
            )
            capabilities.append(capability)

        return CapabilityResponse(
            agents=capabilities,
            total=len(capabilities),
            role=role,
        )

    async def discover_all(self) -> CapabilityResponse:
        """发现所有智能体（管理员用）"""
        agents = self._agents_config.get("agents", {})
        capabilities = []

        for agent_id, agent_config in agents.items():
            tools = agent_config.get("tools", [])
            tool_names = [t["name"] for t in tools] if isinstance(tools, list) else tools

            capability = AgentCapability(
                agent_id=agent_id,
                name=agent_config.get("name", agent_id),
                description=agent_config.get("role", ""),
                icon=self._get_icon(agent_id),
                enabled=agent_config.get("enabled", True),
                example_queries=agent_config.get("example_queries", []),
                available_tools=tool_names,
                required_roles=agent_config.get("required_roles", []),
                category=self._get_category(agent_id),
            )
            capabilities.append(capability)

        return CapabilityResponse(
            agents=capabilities,
            total=len(capabilities),
            role="admin",
        )

    @staticmethod
    def _get_icon(agent_id: str) -> str:
        """根据智能体 ID 返回图标"""
        icons = {
            "recruitment": "UserFilled",
            "interviewer": "ChatDotSquare",
            "background_check": "Search",
            "onboarding": "CirclePlus",
            "training": "Reading",
            "performance": "TrendCharts",
            "compensation": "Money",
            "employee_relations": "Connection",
            "offboarding": "Remove",
            "general_assistant": "Promotion",
        }
        return icons.get(agent_id, "Monitor")

    @staticmethod
    def _get_category(agent_id: str) -> str:
        """根据智能体 ID 返回分类"""
        categories = {
            "recruitment": "招聘",
            "interviewer": "面试",
            "background_check": "背调",
            "onboarding": "入职",
            "training": "培训",
            "performance": "绩效",
            "compensation": "薪酬",
            "employee_relations": "员工关系",
            "offboarding": "离职",
            "general_assistant": "通用",
        }
        return categories.get(agent_id, "其他")
