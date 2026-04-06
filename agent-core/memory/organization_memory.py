# ============================================
# 组织知识记忆 (Organization Memory)
# 存储: 向量数据库 (Milvus / pgvector)
# 用途: 公司政策文档、HR 规章制度、FAQ、系统接口文档
# 检索方式: RAG (Retrieval-Augmented Generation)
# ============================================

import json
import logging
from typing import Any, Optional

from .base import BaseMemory, MemoryType, MemoryEntry, MemoryQuery

logger = logging.getLogger(__name__)


class OrganizationMemory(BaseMemory):
    """
    组织知识记忆层

    - 存储公司政策文档（制度、规定、流程）
    - HR 规章制度和操作手册
    - 常见问答库 (FAQ)
    - HR 系统接口文档
    - 使用向量数据库 + 文本存储
    - RAG 检索增强生成
    """

    def __init__(
        self,
        # pgvector 配置
        database_url: str = "postgresql+asyncpg://user:pass@localhost:5432/hr_knowledge",
        # 或 Milvus 配置
        milvus_uri: str = "http://localhost:19530",
        collection_name: str = "hr_knowledge",
        embedding_model: str = "text-embedding-3-small",
        embedding_dim: int = 1536,
    ):
        super().__init__(MemoryType.ORGANIZATION)
        self.database_url = database_url
        self.milvus_uri = milvus_uri
        self.collection_name = collection_name
        self.embedding_model = embedding_model
        self.embedding_dim = embedding_dim
        self._pg_engine = None
        self._session_factory = None
        self._milvus_client = None

    # ============================================
    # BaseMemory 接口实现
    # ============================================

    async def store(self, entry: MemoryEntry) -> str:
        """存储知识条目（含向量化）"""
        # 1. 生成嵌入向量
        embedding = await self._generate_embedding(entry.content)

        # 2. 存储到数据库
        knowledge_id = await self._store_to_db(entry, embedding)

        # 3. 存储向量索引
        if embedding:
            await self._store_vector(knowledge_id, embedding, entry.metadata)

        return str(knowledge_id)

    async def retrieve(self, query: MemoryQuery) -> list[MemoryEntry]:
        """RAG 检索：向量相似度 + 关键词匹配混合检索"""
        # 1. 生成查询向量
        query_embedding = await self._generate_embedding(query.query)

        # 2. 向量检索
        vector_results = await self._vector_search(
            query_embedding, top_k=query.top_k * 2
        )

        # 3. 从数据库获取完整内容
        entries = []
        for doc_id, score in vector_results:
            entry = await self._get_from_db(doc_id)
            if entry and score >= query.min_score:
                entry.score = score
                entries.append(entry)

        # 4. 按相关度排序
        entries.sort(key=lambda e: e.score, reverse=True)
        return entries[:query.top_k]

    async def update(self, memory_id: str, content: str, metadata: dict | None = None) -> bool:
        """更新知识条目"""
        # 1. 更新数据库内容
        await self._update_db(memory_id, content, metadata)

        # 2. 重新生成向量
        embedding = await self._generate_embedding(content)

        # 3. 更新向量索引
        if embedding:
            await self._update_vector(memory_id, embedding)

        return True

    async def delete(self, memory_id: str) -> bool:
        """删除知识条目（软删除）"""
        await self._soft_delete_db(memory_id)
        return True

    async def clear(self, filters: dict[str, Any] | None = None) -> int:
        """批量清除知识"""
        category = filters.get("category") if filters else None
        return await self._batch_delete(category)

    async def health_check(self) -> bool:
        """检查数据库和向量服务健康状态"""
        db_ok = await self._check_db_health()
        vector_ok = await self._check_vector_health()
        return db_ok and vector_ok

    # ============================================
    # 专用方法
    # ============================================

    async def search_faq(
        self, question: str, top_k: int = 3, min_score: float = 0.6
    ) -> list[MemoryEntry]:
        """搜索 FAQ"""
        return await self.retrieve(MemoryQuery(
            query=question,
            top_k=top_k,
            min_score=min_score,
            filters={"category": "faq"},
        ))

    async def search_policy(
        self, query: str, category: str | None = None, top_k: int = 5
    ) -> list[MemoryEntry]:
        """搜索公司政策"""
        filters: dict[str, Any] = {"category": "policy"}
        if category:
            filters["policy_category"] = category
        return await self.retrieve(MemoryQuery(
            query=query, top_k=top_k, filters=filters
        ))

    async def ingest_document(
        self,
        title: str,
        content: str,
        category: str = "policy",
        metadata: dict | None = None,
        chunk_size: int = 500,
        chunk_overlap: int = 50,
    ) -> int:
        """
        导入文档（自动分块 + 向量化）

        Args:
            title: 文档标题
            content: 文档内容
            category: 分类 (policy/faq/manual/interface)
            metadata: 额外元数据
            chunk_size: 分块大小（字符数）
            chunk_overlap: 分块重叠（字符数）

        Returns:
            导入的块数量
        """
        chunks = self._split_text(content, chunk_size, chunk_overlap)
        count = 0

        for i, chunk in enumerate(chunks):
            meta = {
                "title": title,
                "category": category,
                "chunk_index": i,
                "total_chunks": len(chunks),
                **(metadata or {}),
            }
            entry = MemoryEntry(content=chunk, metadata=meta)
            await self.store(entry)
            count += 1

        logger.info(f"Ingested document '{title}': {count} chunks")
        return count

    async def rebuild_index(self, category: str | None = None) -> int:
        """重建向量索引"""
        # 获取所有文档
        docs = await self._get_all_documents(category)
        count = 0

        for doc_id, content, metadata in docs:
            embedding = await self._generate_embedding(content)
            if embedding:
                await self._store_vector(str(doc_id), embedding, metadata)
                count += 1

        logger.info(f"Rebuilt vector index: {count} documents")
        return count

    # ============================================
    # 文本分块
    # ============================================

    @staticmethod
    def _split_text(
        text: str, chunk_size: int = 500, chunk_overlap: int = 50
    ) -> list[str]:
        """按段落分块，保持语义完整性"""
        paragraphs = text.split("\n")
        chunks = []
        current_chunk = ""
        current_length = 0

        for para in paragraphs:
            para = para.strip()
            if not para:
                continue

            if current_length + len(para) > chunk_size and current_chunk:
                chunks.append(current_chunk.strip())
                # 保留重叠部分
                overlap_text = current_chunk[-chunk_overlap:] if chunk_overlap else ""
                current_chunk = overlap_text + para + "\n"
                current_length = len(current_chunk)
            else:
                current_chunk += para + "\n"
                current_length = len(current_chunk)

        if current_chunk.strip():
            chunks.append(current_chunk.strip())

        return chunks

    # ============================================
    # 向量生成 (接口方法，实际接入具体 Embedding 服务)
    # ============================================

    async def _generate_embedding(self, text: str) -> list[float]:
        """生成文本嵌入向量"""
        # TODO: 接入具体 Embedding 服务
        # - 开发环境: OpenAI text-embedding-3-small
        # - 生产环境: 内网 Embedding 模型
        # 返回示例
        logger.debug(f"Generating embedding for text (len={len(text)})")
        return [0.0] * self.embedding_dim

    # ============================================
    # 数据库操作 (需根据实际存储实现)
    # ============================================

    async def _store_to_db(self, entry: MemoryEntry, embedding: list[float]) -> int:
        """存储到数据库"""
        # TODO: 根据 database_url 实现具体的数据库存储
        logger.debug(f"Storing knowledge entry: {entry.content[:50]}...")
        return hash(entry.content) % (10**9)

    async def _get_from_db(self, doc_id: int | str) -> MemoryEntry | None:
        """从数据库获取"""
        # TODO: 实现具体查询
        return None

    async def _update_db(self, memory_id: str, content: str, metadata: dict | None):
        """更新数据库"""
        # TODO: 实现具体更新
        pass

    async def _soft_delete_db(self, memory_id: str):
        """软删除"""
        # TODO: 实现具体删除
        pass

    async def _batch_delete(self, category: str | None) -> int:
        """批量删除"""
        # TODO: 实现具体批量删除
        return 0

    async def _get_all_documents(self, category: str | None) -> list[tuple]:
        """获取所有文档"""
        # TODO: 实现具体查询
        return []

    async def _check_db_health(self) -> bool:
        """检查数据库健康"""
        try:
            # TODO: 实现具体检查
            return True
        except Exception:
            return False

    # ============================================
    # 向量数据库操作 (需根据实际向量数据库实现)
    # ============================================

    async def _store_vector(
        self, doc_id: str, embedding: list[float], metadata: dict
    ):
        """存储向量"""
        # TODO: 接入 Milvus 或 pgvector
        logger.debug(f"Storing vector for doc_id={doc_id}")

    async def _vector_search(
        self, query_embedding: list[float], top_k: int = 10
    ) -> list[tuple[str, float]]:
        """向量相似度搜索"""
        # TODO: 接入 Milvus 或 pgvector
        return []

    async def _update_vector(self, doc_id: str, embedding: list[float]):
        """更新向量"""
        # TODO: 实现
        pass

    async def _check_vector_health(self) -> bool:
        """检查向量服务健康"""
        try:
            # TODO: 实现具体检查
            return True
        except Exception:
            return False

    async def close(self):
        """关闭连接"""
        if self._pg_engine:
            await self._pg_engine.dispose()
        # Milvus client cleanup if needed
