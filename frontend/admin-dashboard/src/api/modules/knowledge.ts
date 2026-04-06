import { request } from '../index'

// 文档列表
export const getDocumentsList = (params?: { category?: string }) =>
  request.get('/admin/api/v1/knowledge/documents', params)

// 上传文档
export const uploadDocument = (formData: FormData) =>
  request.post('/admin/api/v1/knowledge/upload', formData, {
    headers: { 'Content-Type': 'multipart/form-data' }
  })

// 删除文档
export const deleteDocument = (id: string) =>
  request.delete(`/admin/api/v1/knowledge/documents/${id}`)

// 重建索引
export const reindexDocument = (id: string) =>
  request.post(`/admin/api/v1/knowledge/documents/${id}/reindex`)

// RAG 测试
export const ragTest = (query: string) =>
  request.post('/admin/api/v1/knowledge/rag-test', { query })