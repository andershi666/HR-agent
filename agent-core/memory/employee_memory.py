# ============================================
# 员工档案记忆 (Employee Memory)
# 存储: MySQL
# 用途: 跨会话的员工偏好、未完成任务、事件提醒
# 生命周期: 持久化，与员工在职状态同步
# ============================================

import json
import logging
from datetime import datetime
from typing import Any, Optional

from sqlalchemy import select, update, delete, text
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker

from .base import BaseMemory, MemoryType, MemoryEntry, MemoryQuery

logger = logging.getLogger(__name__)


class EmployeeMemory(BaseMemory):
    """
    员工档案记忆层

    - 存储员工的查询偏好（常用查询类型）
    - 未完成任务（未完成的审批、未回复的消息）
    - 重要事件提醒（合同到期、试用期结束、培训截止）
    - 跨会话持久化，按 employee_id 索引
    """

    def __init__(self, database_url: str = "mysql+aiomysql://root:password@localhost:3306/hr_ai"):
        super().__init__(MemoryType.EMPLOYEE)
        self.database_url = database_url
        self._engine = None
        self._session_factory = None

    async def _get_engine(self):
        if self._engine is None:
            self._engine = create_async_engine(
                self.database_url,
                echo=False,
                pool_size=10,
                max_overflow=20,
            )
            await self._ensure_tables()
        return self._engine

    async def _get_session(self) -> AsyncSession:
        engine = await self._get_engine()
        if self._session_factory is None:
            self._session_factory = async_sessionmaker(
                engine, class_=AsyncSession, expire_on_commit=False
            )
        return self._session_factory()

    async def _ensure_tables(self):
        """确保数据库表存在"""
        async with self._engine.begin() as conn:
            await conn.execute(text("""
                CREATE TABLE IF NOT EXISTS employee_memory (
                    id BIGINT AUTO_INCREMENT PRIMARY KEY,
                    employee_id VARCHAR(64) NOT NULL,
                    memory_type VARCHAR(32) NOT NULL COMMENT 'preference/task/reminder',
                    content TEXT NOT NULL,
                    metadata JSON DEFAULT NULL,
                    status VARCHAR(16) DEFAULT 'active' COMMENT 'active/completed/expired',
                    created_at DATETIME DEFAULT CURRENT_TIMESTAMP,
                    updated_at DATETIME DEFAULT CURRENT_TIMESTAMP ON UPDATE CURRENT_TIMESTAMP,
                    expires_at DATETIME DEFAULT NULL,
                    INDEX idx_employee_type (employee_id, memory_type),
                    INDEX idx_status (status),
                    INDEX idx_expires (expires_at)
                ) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COMMENT='员工档案记忆表'
            """))

    async def store(self, entry: MemoryEntry) -> str:
        """存储一条员工记忆"""
        async with await self._get_session() as session:
            employee_id = entry.metadata.get("employee_id")
            if not employee_id:
                raise ValueError("employee_id is required for EmployeeMemory")

            memory_type = entry.metadata.get("memory_type", "preference")
            expires_at = entry.metadata.get("expires_at")

            result = await session.execute(text("""
                INSERT INTO employee_memory (employee_id, memory_type, content, metadata, expires_at)
                VALUES (:employee_id, :memory_type, :content, :metadata, :expires_at)
            """), {
                "employee_id": employee_id,
                "memory_type": memory_type,
                "content": entry.content,
                "metadata": json.dumps(entry.metadata, ensure_ascii=False, default=str),
                "expires_at": expires_at,
            })
            await session.commit()
            return str(result.lastrowid)

    async def retrieve(self, query: MemoryQuery) -> list[MemoryEntry]:
        """检索员工记忆"""
        async with await self._get_session() as session:
            conditions = []
            params: dict[str, Any] = {}

            if "employee_id" in query.filters:
                conditions.append("employee_id = :employee_id")
                params["employee_id"] = query.filters["employee_id"]
            if "memory_type" in query.filters:
                conditions.append("memory_type = :memory_type")
                params["memory_type"] = query.filters["memory_type"]
            if "status" in query.filters:
                conditions.append("status = :status")
                params["status"] = query.filters["status"]
            else:
                conditions.append("status = 'active'")

            where_clause = " AND ".join(conditions) if conditions else "1=1"

            sql = f"""
                SELECT id, employee_id, memory_type, content, metadata,
                       status, created_at, updated_at
                FROM employee_memory
                WHERE {where_clause}
                ORDER BY created_at DESC
                LIMIT :limit
            """
            params["limit"] = query.top_k

            result = await session.execute(text(sql), params)
            rows = result.fetchall()

            entries = []
            for row in rows:
                metadata = json.loads(row[5]) if row[5] else {}
                entries.append(MemoryEntry(
                    content=row[3],
                    metadata={
                        "id": row[0],
                        "employee_id": row[1],
                        "memory_type": row[2],
                        "status": row[4],
                        **metadata,
                    },
                    created_at=row[6],
                    updated_at=row[7],
                ))
            return entries

    async def update(self, memory_id: str, content: str, metadata: dict | None = None) -> bool:
        """更新员工记忆"""
        async with await self._get_session() as session:
            params: dict[str, Any] = {"id": int(memory_id), "content": content}
            if metadata:
                params["metadata"] = json.dumps(metadata, ensure_ascii=False, default=str)
                await session.execute(text("""
                    UPDATE employee_memory
                    SET content = :content, metadata = :metadata, updated_at = NOW()
                    WHERE id = :id
                """), params)
            else:
                await session.execute(text("""
                    UPDATE employee_memory
                    SET content = :content, updated_at = NOW()
                    WHERE id = :id
                """), params)
            await session.commit()
            return True

    async def delete(self, memory_id: str) -> bool:
        """删除员工记忆（软删除）"""
        async with await self._get_session() as session:
            await session.execute(text("""
                UPDATE employee_memory SET status = 'deleted', updated_at = NOW()
                WHERE id = :id
            """), {"id": int(memory_id)})
            await session.commit()
            return True

    async def clear(self, filters: dict[str, Any] | None = None) -> int:
        """批量清除员工记忆"""
        async with await self._get_session() as session:
            conditions = []
            params: dict[str, Any] = {}

            if filters and "employee_id" in filters:
                conditions.append("employee_id = :employee_id")
                params["employee_id"] = filters["employee_id"]
            if filters and "memory_type" in filters:
                conditions.append("memory_type = :memory_type")
                params["memory_type"] = filters["memory_type"]

            where = " AND ".join(conditions) if conditions else "1=1"
            result = await session.execute(text(
                f"UPDATE employee_memory SET status = 'deleted' WHERE {where}"
            ), params)
            await session.commit()
            return result.rowcount

    async def health_check(self) -> bool:
        try:
            async with await self._get_session() as session:
                await session.execute(text("SELECT 1"))
            return True
        except Exception:
            return False

    # ============================================
    # 专用方法
    # ============================================

    async def store_preference(
        self, employee_id: str, preference_type: str, value: str
    ) -> str:
        """存储员工偏好"""
        return await self.store(MemoryEntry(
            content=value,
            metadata={
                "employee_id": employee_id,
                "memory_type": "preference",
                "preference_type": preference_type,
            },
        ))

    async def store_task(
        self, employee_id: str, task_description: str, expires_at: datetime | None = None
    ) -> str:
        """存储未完成任务"""
        return await self.store(MemoryEntry(
            content=task_description,
            metadata={
                "employee_id": employee_id,
                "memory_type": "task",
                "expires_at": expires_at.isoformat() if expires_at else None,
            },
        ))

    async def store_reminder(
        self, employee_id: str, reminder_text: str, reminder_at: datetime
    ) -> str:
        """存储事件提醒"""
        return await self.store(MemoryEntry(
            content=reminder_text,
            metadata={
                "employee_id": employee_id,
                "memory_type": "reminder",
                "reminder_at": reminder_at.isoformat(),
                "expires_at": reminder_at.isoformat(),
            },
        ))

    async def complete_task(self, memory_id: str) -> bool:
        """标记任务完成"""
        async with await self._get_session() as session:
            await session.execute(text("""
                UPDATE employee_memory
                SET status = 'completed', updated_at = NOW()
                WHERE id = :id AND memory_type = 'task'
            """), {"id": int(memory_id)})
            await session.commit()
            return True

    async def get_pending_tasks(self, employee_id: str, limit: int = 10) -> list[MemoryEntry]:
        """获取员工未完成的任务"""
        return await self.retrieve(MemoryQuery(
            query="",
            top_k=limit,
            filters={
                "employee_id": employee_id,
                "memory_type": "task",
                "status": "active",
            },
        ))

    async def get_active_reminders(self, employee_id: str) -> list[MemoryEntry]:
        """获取员工待处理的提醒"""
        return await self.retrieve(MemoryQuery(
            query="",
            top_k=20,
            filters={
                "employee_id": employee_id,
                "memory_type": "reminder",
                "status": "active",
            },
        ))

    async def cleanup_expired(self) -> int:
        """清理过期记忆"""
        async with await self._get_session() as session:
            result = await session.execute(text("""
                UPDATE employee_memory
                SET status = 'expired', updated_at = NOW()
                WHERE expires_at IS NOT NULL
                  AND expires_at < NOW()
                  AND status = 'active'
            """))
            await session.commit()
            return result.rowcount

    async def close(self):
        if self._engine:
            await self._engine.dispose()
