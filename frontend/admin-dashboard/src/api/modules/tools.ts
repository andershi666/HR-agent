import { request } from '../index'
import type { ApiResponse } from '../index'

// 工具数据类型
export interface Tool {
  id: string
  name: string
  description: string
  category: string
  system: string
  parameters: Array<{
    name: string
    type: string
    required: boolean
    description: string
  }>
  desensitization?: Array<{
    field: string
    rule: string
  }>
  audit?: {
    level: string
    log_fields: string[]
  }
  requires_confirmation?: boolean
  enabled?: boolean
}

// 工具列表响应
export interface ToolsListResponse {
  total: number
  tools: Tool[]
}

// 工具列表
export const getToolsList = (params?: { enabled?: boolean; category?: string }) =>
  request.get<ApiResponse<ToolsListResponse>>('/admin/api/v1/tools', params)

// 获取工具详情
export const getToolDetail = (name: string) =>
  request.get<ApiResponse<Tool>>(`/admin/api/v1/tools/${name}`)

// 测试工具
export const testTool = (name: string, parameters?: any) =>
  request.post<ApiResponse<any>>(`/admin/api/v1/tools/${name}/test`, { parameters })

export default {
  getList: getToolsList,
  getDetail: getToolDetail,
  test: testTool
}