# ============================================
# 对话记忆 (Conversation Memory)
# 存储: Redis
# 用途: 当前会话的对话历史和摘要
# TTL: 24小时
# ============================================

import json
import logging
from typing import Any, Optional

import redis.asyncio as aioredis

from .base import BaseMemory, MemoryType, MemoryEntry, MemoryQuery

logger = logging.getLogger(__name__)


class ConversationMemory(BaseMemory):
    """
    对话记忆层

    - 存储当前会话的对话历史
    - 第 N 轮自动触发摘要压缩
    - 会话结束时生成最终摘要
    - 使用 Redis 存储，支持 TTL 过期
    """

    DEFAULT_TTL = 86400              # 24小时
    SUMMARY_TRIGGER_RATIO = 0.75    # 上下文占用 75% 时触发摘要
    MAX_TOKENS = 8000               # 最大上下文 token
    SUMMARY_MAX_TOKENS = 500        # 摘要最大 token
    KEEP_RECENT_TURNS = 3           # 压缩时保留最近 3 轮

    def __init__(
        self,
        redis_url: str = "redis://localhost:6379/0",
        ttl: int = DEFAULT_TTL,
        max_tokens: int = MAX_TOKENS,
        summary_trigger_ratio: float = SUMMARY_TRIGGER_RATIO,
    ):
        super().__init__(MemoryType.CONVERSATION)
        self.redis_url = redis_url
        self.ttl = ttl
        self.max_tokens = max_tokens
        self.summary_trigger_ratio = summary_trigger_ratio
        self._redis: Optional[aioredis.Redis] = None

    async def _get_redis(self) -> aioredis.Redis:
        if self._redis is None:
            self._redis = aioredis.from_url(
                self.redis_url,
                encoding="utf-8",
                decode_responses=True,
            )
        return self._redis

    def _session_key(self, session_id: str) -> str:
        return f"conv:session:{session_id}"

    def _summary_key(self, session_id: str) -> str:
        return f"conv:summary:{session_id}"

    def _turn_counter_key(self, session_id: str) -> str:
        return f"conv:counter:{session_id}"

    async def store(self, entry: MemoryEntry) -> str:
        """存储一条对话消息"""
        redis = await self._get_redis()
        session_id = entry.metadata.get("session_id", "default")
        key = self._session_key(session_id)

        # 序列化消息
        message = {
            "role": entry.metadata.get("role", "user"),
            "content": entry.content,
            "timestamp": entry.created_at.isoformat(),
            "token_count": self._estimate_tokens(entry.content),
        }

        # 追加到列表
        await redis.rpush(key, json.dumps(message, ensure_ascii=False))
        await redis.expire(key, self.ttl)

        # 增加轮次计数
        counter_key = self._turn_counter_key(session_id)
        await redis.incr(counter_key)
        await redis.expire(counter_key, self.ttl)

        # 检查是否需要摘要压缩
        turn_count = int(await redis.get(counter_key) or 0)
        if turn_count % 5 == 0:
            await self._maybe_compress(session_id)

        return f"{session_id}:{turn_count}"

    async def retrieve(self, query: MemoryQuery) -> list[MemoryEntry]:
        """检索对话历史"""
        redis = await self._get_redis()
        session_id = query.filters.get("session_id", "default")
        key = self._session_key(session_id)

        # 获取摘要
        summary_key = self._summary_key(session_id)
        summary = await redis.get(summary_key)

        # 获取最近对话
        raw_messages = await redis.lrange(key, 0, -1)

        entries = []

        # 如果有摘要，先添加摘要
        if summary:
            entries.append(MemoryEntry(
                content=f"[对话摘要] {summary}",
                metadata={"type": "summary", "session_id": session_id},
            ))

        # 添加对话消息
        for raw in raw_messages:
            msg = json.loads(raw)
            entries.append(MemoryEntry(
                content=msg["content"],
                metadata={
                    "role": msg["role"],
                    "session_id": session_id,
                    "timestamp": msg.get("timestamp"),
                },
            ))

        # 限制返回数量
        return entries[-query.top_k:]

    async def update(self, memory_id: str, content: str, metadata: dict | None = None) -> bool:
        """对话记忆通常不更新，标记为不支持"""
        logger.warning("ConversationMemory does not support update. Use store instead.")
        return False

    async def delete(self, memory_id: str) -> bool:
        """删除整个会话"""
        redis = await self._get_redis()
        session_id = memory_id.split(":")[0]

        keys_to_delete = [
            self._session_key(session_id),
            self._summary_key(session_id),
            self._turn_counter_key(session_id),
        ]
        result = await redis.delete(*keys_to_delete)
        return result > 0

    async def clear(self, filters: dict[str, Any] | None = None) -> int:
        """按模式清除会话"""
        redis = await self._get_redis()
        pattern = filters.get("pattern", "conv:session:*")
        keys = []
        async for key in redis.scan_iter(pattern):
            keys.append(key)
        if keys:
            return await redis.delete(*keys)
        return 0

    async def health_check(self) -> bool:
        try:
            redis = await self._get_redis()
            return await redis.ping()
        except Exception:
            return False

    # ============================================
    # 专用方法
    # ============================================

    async def get_turn_count(self, session_id: str) -> int:
        """获取当前会话轮次"""
        redis = await self._get_redis()
        count = await redis.get(self._turn_counter_key(session_id))
        return int(count or 0)

    async def get_session_messages(
        self, session_id: str, max_messages: int = 20
    ) -> list[dict]:
        """获取会话消息列表（供 LLM 使用）"""
        entries = await self.retrieve(MemoryQuery(
            query="",
            top_k=max_messages,
            filters={"session_id": session_id},
        ))
        return [
            {"role": e.metadata.get("role", "user"), "content": e.content}
            for e in entries
        ]

    async def generate_summary(self, session_id: str, llm_client: Any = None) -> str:
        """生成会话摘要（会话结束时调用）"""
        redis = await self._get_redis()
        messages = await self.get_session_messages(session_id, max_messages=50)

        if not messages:
            return ""

        if llm_client is not None:
            summary = await llm_client.generate(
                system_prompt="请用简洁的中文总结以下对话的关键信息，不超过200字。",
                messages=messages,
            )
        else:
            # 简单的规则摘要（无 LLM 时使用）
            summary = f"共{len(messages)}轮对话，涉及{self._extract_topics(messages)}。"

        # 存储摘要
        await redis.set(
            self._summary_key(session_id),
            summary,
            ex=self.ttl * 2,  # 摘要保留更久
        )
        return summary

    async def _maybe_compress(self, session_id: str):
        """检查是否需要压缩上下文"""
        redis = await self._get_redis()
        key = self._session_key(session_id)

        # 估算当前 token 数
        total_tokens = 0
        raw_messages = await redis.lrange(key, 0, -1)
        for raw in raw_messages:
            msg = json.loads(raw)
            total_tokens += msg.get("token_count", 0)

        if total_tokens > self.max_tokens * self.summary_trigger_ratio:
            await self._compress_context(session_id, raw_messages, total_tokens)

    async def _compress_context(
        self, session_id: str, messages: list[str], total_tokens: int
    ):
        """压缩上下文：保留最近 N 轮，其余标记为摘要"""
        redis = await self._get_redis()
        keep_count = self.KEEP_RECENT_TURNS * 2  # 每轮包含 user + assistant

        if len(messages) <= keep_count:
            return

        # 保留最近的消息
        messages_to_keep = messages[-keep_count:]
        messages_to_summarize = messages[:-keep_count]

        # 裁剪列表
        await redis.ltrim(self._session_key(session_id), -keep_count, -1)

        # 生成简单摘要
        summarized_content = f"[已压缩{len(messages_to_summarize)}条历史消息]"
        existing_summary = await redis.get(self._summary_key(session_id))
        if existing_summary:
            summarized_content = f"{existing_summary}\n{summarized_content}"

        await redis.set(
            self._summary_key(session_id),
            summarized_content,
            ex=self.ttl,
        )

        logger.info(
            f"Compressed conversation {session_id}: "
            f"{len(messages)} -> {keep_count} messages"
        )

    @staticmethod
    def _estimate_tokens(text: str) -> int:
        """粗略估算 token 数（中文约 1.5 字/token）"""
        return int(len(text) / 1.5)

    @staticmethod
    def _extract_topics(messages: list[dict]) -> str:
        """从消息中提取主题关键词（简单规则）"""
        topics = set()
        keywords = ["请假", "薪资", "考勤", "招聘", "入职", "离职", "绩效", "培训", "假期"]
        for msg in messages:
            content = msg.get("content", "")
            for kw in keywords:
                if kw in content:
                    topics.add(kw)
        return "、".join(topics) if topics else "HR事务"

    async def close(self):
        """关闭 Redis 连接"""
        if self._redis:
            await self._redis.close()
