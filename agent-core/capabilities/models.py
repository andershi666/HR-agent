# ============================================
# 能力数据模型
# ============================================

from dataclasses import dataclass, field
from typing import Any


@dataclass
class AgentCapability:
    """智能体能力"""
    agent_id: str
    name: str
    description: str
    icon: str = "robot"
    enabled: bool = True
    example_queries: list[str] = field(default_factory=list)
    available_tools: list[str] = field(default_factory=list)
    required_roles: list[str] = field(default_factory=list)
    category: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "id": self.agent_id,
            "name": self.name,
            "description": self.description,
            "icon": self.icon,
            "enabled": self.enabled,
            "example_queries": self.example_queries,
            "available_tools": self.available_tools,
            "required_roles": self.required_roles,
            "category": self.category,
        }


@dataclass
class CapabilityResponse:
    """能力发现 API 响应"""
    agents: list[AgentCapability] = field(default_factory=list)
    total: int = 0
    role: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "agents": [a.to_dict() for a in self.agents],
            "total": self.total,
            "role": self.role,
        }
