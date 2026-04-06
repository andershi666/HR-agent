import { request } from '../index'

// 对话列表
export const getConversationsList = (params?: {
  user_id?: string
  agent_id?: string
  start_date?: string
  end_date?: string
  limit?: number
  offset?: number
}) => request.get('/admin/api/v1/conversations', params)

// 对话详情
export const getConversationDetail = (id: string) =>
  request.get(`/admin/api/v1/conversations/${id}`)

// 对话统计分析
export const getConversationsAnalytics = (params?: {
  start_date?: string
  end_date?: string
}) => request.get('/admin/api/v1/conversations/analytics', params)

// 删除对话
export const deleteConversation = (id: string) =>
  request.delete(`/admin/api/v1/conversations/${id}`)