# -*- coding: utf-8 -*-
"""
知识库管理 API
"""

from typing import List, Optional
from pydantic import BaseModel
from fastapi import APIRouter, Depends, UploadFile, File
from fastapi.security import HTTPBearer

router = APIRouter()
security = HTTPBearer(auto_error=False)  # 开发环境暂时禁用认证


class Document(BaseModel):
    """文档"""
    id: str
    name: str
    type: str  # pdf, docx, txt, md
    size: int  # bytes
    category: str
    indexed: bool
    index_status: str  # pending, indexing, completed, failed
    created_at: str
    updated_at: str


_mock_documents = {
    "doc_001": Document(
        id="doc_001",
        name="员工手册2026.pdf",
        type="pdf",
        size=1024000,
        category="policies",
        indexed=True,
        index_status="completed",
        created_at="2026-01-01T00:00:00Z",
        updated_at="2026-01-01T12:00:00Z",
    ),
    "doc_002": Document(
        id="doc_002",
        name="请假制度.docx",
        type="docx",
        size=512000,
        category="policies",
        indexed=True,
        index_status="completed",
        created_at="2026-02-01T00:00:00Z",
        updated_at="2026-02-01T12:00:00Z",
    ),
}


@router.get("/documents")
async def list_documents(
    category: Optional[str] = None,
    indexed: Optional[bool] = None,
    token: str = Depends(security),
):
    """获取文档列表"""
    docs = list(_mock_documents.values())
    if category:
        docs = [d for d in docs if d.category == category]
    if indexed is not None:
        docs = [d for d in docs if d.indexed == indexed]
    return {"total": len(docs), "documents": docs}


@router.post("/documents/upload")
async def upload_document(
    file: UploadFile = File(...),
    category: str = "general",
    token: str = Depends(security),
):
    """上传文档"""
    import uuid

    doc_id = f"doc_{uuid.uuid4().hex[:8]}"
    return {
        "id": doc_id,
        "name": file.filename,
        "status": "uploaded",
        "message": "文档上传成功，正在后台处理索引",
    }


@router.delete("/documents/{doc_id}")
async def delete_document(doc_id: str, token: str = Depends(security)):
    """删除文档"""
    if doc_id in _mock_documents:
        del _mock_documents[doc_id]
    return {"status": "deleted"}


@router.post("/documents/{doc_id}/reindex")
async def reindex_document(doc_id: str, token: str = Depends(security)):
    """重新索引文档"""
    if doc_id not in _mock_documents:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="文档不存在")

    return {
        "id": doc_id,
        "status": "indexing",
        "message": "文档已加入重建索引队列",
    }


@router.post("/knowledge-base/rebuild")
async def rebuild_knowledge_base(token: str = Depends(security)):
    """重建整个知识库索引"""
    return {
        "status": "rebuilding",
        "total_documents": 25,
        "estimated_time_minutes": 30,
    }


@router.post("/rag/test")
async def test_rag(
    query: str,
    token: str = Depends(security),
):
    """测试 RAG 检索"""
    return {
        "query": query,
        "retrieved_chunks": [
            {
                "content": "根据公司制度，员工每年享有带薪年假...",
                "source": "员工手册2026.pdf",
                "score": 0.95,
            },
            {
                "content": "年假申请需提前3个工作日提交...",
                "source": "请假制度.docx",
                "score": 0.87,
            },
        ],
        "generated_answer": "根据公司制度，员工每年享有带薪年假，具体天数根据司龄确定。年假申请需提前3个工作日提交审批。",
    }
