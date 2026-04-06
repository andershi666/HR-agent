# ============================================
# 记忆统一管理器 (Memory Manager)
# 统一管理三层记忆的加载、存储和检索
# ============================================

import json
import logging
from typing import Any, Optional

from .base import MemoryType, MemoryEntry, MemoryQuery
from .conversation_memory import ConversationMemory
from .employee_memory import EmployeeMemory
from .organization_memory import OrganizationMemory

logger = logging.getLogger(__name__)


class MemoryManager:
    """
    记忆统一管理器

    - 统一管理对话/员工/组织三层记忆
    - 提供上下文组装能力（供 LLM 使用）
    - 会话结束时自动迁移记忆（对话→员工）
    - 定期清理过期记忆
    """

    def __init__(
        self,
        conversation_memory: ConversationMemory,
        employee_memory: EmployeeMemory,
        organization_memory: OrganizationMemory,
    ):
        self.conversation = conversation_memory
        self.employee = employee_memory
        self.organization = organization_memory

    # ============================================
    # 上下文组装（供 LLM 使用）
    # ============================================

    async def build_context(
        self,
        session_id: str,
        employee_id: str | None = None,
        query: str = "",
        max_context_tokens: int = 4000,
    ) -> str:
        """
        为 LLM 组装完整的上下文信息

        Args:
            session_id: 会话 ID
            employee_id: 员工 ID（可选）
            query: 当前用户查询（用于 RAG 检索）
            max_context_tokens: 最大上下文 token 数

        Returns:
            格式化的上下文字符串
        """
        context_parts = []

        # 1. 对话记忆（最近对话历史）
        conv_entries = await self.conversation.retrieve(MemoryQuery(
            query="",
            top_k=20,
            filters={"session_id": session_id},
        ))
        if conv_entries:
            conv_text = self._format_conversation(conv_entries)
            context_parts.append(("对话历史", conv_text))

        # 2. 员工记忆（如果提供了 employee_id）
        if employee_id:
            emp_tasks = await self.employee.get_pending_tasks(employee_id, limit=5)
            if emp_tasks:
                tasks_text = "\n".join(
                    f"- {t.content}" for t in emp_tasks
                )
                context_parts.append(("未完成任务", tasks_text))

            emp_reminders = await self.employee.get_active_reminders(employee_id)
            if emp_reminders:
                reminder_text = "\n".join(
                    f"- {r.content}" for r in emp_reminders
                )
                context_parts.append(("待处理提醒", reminder_text))

        # 3. 组织知识（RAG 检索）
        if query:
            org_entries = await self.organization.search_faq(query, top_k=3)
            if org_entries:
                knowledge_text = "\n".join(
                    f"- {e.content}" for e in org_entries
                )
                context_parts.append(("相关知识", knowledge_text))

        # 组装最终上下文
        return self._assemble_context(context_parts, max_context_tokens)

    async def build_system_prompt(
        self,
        employee_id: str | None = None,
        role: str = "employee",
    ) -> str:
        """
        构建系统提示词（包含员工信息和组织知识摘要）
        """
        parts = [
            "你是 HR 智能助手，可以回答员工关于 HR 政策和流程的问题。",
            f"当前用户角色: {role}",
        ]

        if employee_id:
            parts.append(f"员工ID: {employee_id}")

        return "\n".join(parts)

    # ============================================
    # 会话生命周期管理
    # ============================================

    async def on_session_start(self, session_id: str, employee_id: str | None = None):
        """会话开始时的处理"""
        logger.info(f"Session started: {session_id}, employee: {employee_id}")

        # 如果有 employee_id，加载待处理提醒
        if employee_id:
            reminders = await self.employee.get_active_reminders(employee_id)
            if reminders:
                logger.info(f"Loaded {len(reminders)} reminders for {employee_id}")

    async def on_session_end(
        self, session_id: str, employee_id: str | None = None, llm_client: Any = None
    ):
        """
        会话结束时的处理

        1. 生成对话摘要
        2. 提取待迁移的员工记忆
        3. 更新组织知识（如发现新 FAQ）
        """
        logger.info(f"Session ending: {session_id}")

        # 1. 生成对话摘要
        summary = await self.conversation.generate_summary(session_id, llm_client)
        if summary:
            logger.info(f"Session {session_id} summary: {summary[:100]}...")

        # 2. 如果有 employee_id，检查是否需要迁移记忆
        if employee_id and summary:
            await self._maybe_migrate_to_employee(employee_id, session_id, summary)

    async def _maybe_migrate_to_employee(
        self, employee_id: str, session_id: str, summary: str
    ):
        """检查并迁移对话中的有价值信息到员工记忆"""
        # 检查摘要中是否包含未完成的任务
        task_keywords = ["未完成", "待处理", "还需要", "稍后"]
        has_pending = any(kw in summary for kw in task_keywords)

        if has_pending:
            await self.employee.store_task(
                employee_id=employee_id,
                task_description=f"[来自会话 {session_id}] {summary}",
            )
            logger.info(f"Migrated pending task to employee memory for {employee_id}")

    # ============================================
    # 健康检查和清理
    # ============================================

    async def health_check(self) -> dict[str, bool]:
        """检查所有记忆层健康状态"""
        return {
            "conversation": await self.conversation.health_check(),
            "employee": await self.employee.health_check(),
            "organization": await self.organization.health_check(),
        }

    async def cleanup(self):
        """清理过期记忆"""
        # 清理员工记忆中的过期条目
        expired = await self.employee.cleanup_expired()
        if expired > 0:
            logger.info(f"Cleaned up {expired} expired employee memories")

    async def close(self):
        """关闭所有连接"""
        await self.conversation.close()
        await self.employee.close()
        await self.organization.close()

    # ============================================
    # 内部方法
    # ============================================

    @staticmethod
    def _format_conversation(entries: list[MemoryEntry]) -> str:
        """格式化对话历史"""
        lines = []
        for entry in entries:
            role = entry.metadata.get("role", "user")
            role_label = {"user": "用户", "assistant": "AI"}.get(role, role)
            lines.append(f"{role_label}: {entry.content}")
        return "\n".join(lines)

    @staticmethod
    def _assemble_context(
        parts: list[tuple[str, str]], max_tokens: int
    ) -> str:
        """组装上下文，控制总 token 数"""
        sections = []
        total_tokens = 0

        for title, content in parts:
            estimated_tokens = int(len(content) / 1.5)
            if total_tokens + estimated_tokens > max_tokens:
                # 截断以适应限制
                remaining = max_tokens - total_tokens
                if remaining > 100:
                    truncated = content[:int(remaining * 1.5)]
                    sections.append(f"## {title}\n{truncated}...")
                break
            sections.append(f"## {title}\n{content}")
            total_tokens += estimated_tokens

        return "\n\n".join(sections)
