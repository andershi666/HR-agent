# -*- coding: utf-8 -*-
"""
记忆模块单元测试
"""

import pytest
from datetime import datetime

from agent_core.memory.base import MemoryType, MemoryEntry


class TestMemoryEntry:
    """记忆条目测试"""

    def test_memory_entry_creation(self):
        """测试创建记忆条目"""
        entry = MemoryEntry(
            content="测试内容",
            metadata={"role": "user", "session_id": "test_001"},
        )
        assert entry.content == "测试内容"
        assert entry.metadata["role"] == "user"
        assert entry.created_at is not None

    def test_memory_entry_timestamp(self):
        """测试时间戳"""
        entry = MemoryEntry(
            content="测试",
        )
        assert entry.created_at is not None
        assert entry.updated_at is not None

    def test_memory_entry_to_dict(self):
        """测试转换为字典"""
        entry = MemoryEntry(
            content="测试内容",
            metadata={"key": "value"},
        )
        data = entry.to_dict()
        assert data["content"] == "测试内容"
        assert data["metadata"]["key"] == "value"
        assert "created_at" in data


class TestMemoryTypes:
    """记忆类型测试"""

    def test_memory_types_exist(self):
        """测试记忆类型存在"""
        assert MemoryType.CONVERSATION.value == "conversation"
        assert MemoryType.EMPLOYEE.value == "employee"
        assert MemoryType.ORGANIZATION.value == "organization"
