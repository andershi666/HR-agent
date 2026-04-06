# ============================================
# 记忆基类
# 定义所有记忆层的统一接口
# ============================================

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from enum import Enum
from typing import Any, Optional
from datetime import datetime


class MemoryType(Enum):
    """记忆类型枚举"""
    CONVERSATION = "conversation"     # 对话记忆
    EMPLOYEE = "employee"             # 员工档案记忆
    ORGANIZATION = "organization"     # 组织知识记忆


@dataclass
class MemoryEntry:
    """记忆条目"""
    content: str
    metadata: dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.now)
    updated_at: datetime = field(default_factory=datetime.now)
    embedding: list[float] = field(default_factory=list)
    score: float = 0.0                # 检索相关度分数

    def to_dict(self) -> dict[str, Any]:
        return {
            "content": self.content,
            "metadata": self.metadata,
            "created_at": self.created_at.isoformat(),
            "updated_at": self.updated_at.isoformat(),
            "score": self.score,
        }


@dataclass
class MemoryQuery:
    """记忆查询参数"""
    query: str
    top_k: int = 5
    filters: dict[str, Any] = field(default_factory=dict)
    min_score: float = 0.0
    memory_type: Optional[MemoryType] = None


class BaseMemory(ABC):
    """
    记忆基类，定义统一接口
    所有记忆层（对话/员工/组织）必须实现此接口
    """

    def __init__(self, memory_type: MemoryType):
        self.memory_type = memory_type

    @abstractmethod
    async def store(self, entry: MemoryEntry) -> str:
        """存储一条记忆，返回记忆ID"""
        ...

    @abstractmethod
    async def retrieve(self, query: MemoryQuery) -> list[MemoryEntry]:
        """检索记忆"""
        ...

    @abstractmethod
    async def update(self, memory_id: str, content: str, metadata: dict | None = None) -> bool:
        """更新记忆"""
        ...

    @abstractmethod
    async def delete(self, memory_id: str) -> bool:
        """删除记忆"""
        ...

    @abstractmethod
    async def clear(self, filters: dict[str, Any] | None = None) -> int:
        """清除记忆，返回删除数量"""
        ...

    @abstractmethod
    async def health_check(self) -> bool:
        """健康检查"""
        ...

    async def store_batch(self, entries: list[MemoryEntry]) -> list[str]:
        """批量存储记忆"""
        ids = []
        for entry in entries:
            memory_id = await self.store(entry)
            ids.append(memory_id)
        return ids
