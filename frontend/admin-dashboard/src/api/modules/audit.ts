import { request } from '../index'
import type { ApiResponse } from '../index'

// 审计日志数据类型
export interface AuditLog {
  id: string
  event_type: string
  user_id: string
  user_role: string
  action: string
  resource?: string
  details?: Record<string, any>
  ip_address?: string
  timestamp: string
}

// 审计日志列表响应
export interface AuditLogsResponse {
  total: number
  logs: AuditLog[]
}

// 获取审计日志列表
export const getAuditLogs = (params?: {
  limit?: number
  offset?: number
  event_type?: string
  user_id?: string
  start_date?: string
  end_date?: string
}) => request.get<ApiResponse<AuditLogsResponse>>('/admin/api/v1/logs', params)

// 获取审计日志详情
export const getAuditLogDetail = (logId: string) =>
  request.get<ApiResponse<AuditLog>>(`/admin/api/v1/logs/${logId}`)

export default {
  getList: getAuditLogs,
  getDetail: getAuditLogDetail
}