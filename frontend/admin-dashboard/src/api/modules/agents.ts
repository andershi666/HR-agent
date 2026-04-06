import { request } from '../index'

// 智能体列表
export const getAgentsList = (params?: { enabled?: boolean; role?: string }) =>
  request.get('/admin/api/v1/agents', params)

// 获取智能体详情
export const getAgentDetail = (id: string) => request.get(`/admin/api/v1/agents/${id}`)

// 创建智能体
export const createAgent = (data: any) => request.post('/admin/api/v1/agents', data)

// 更新智能体
export const updateAgent = (id: string, data: any) => request.put(`/admin/api/v1/agents/${id}`, data)

// 删除智能体
export const deleteAgent = (id: string) => request.delete(`/admin/api/v1/agents/${id}`)

// 启用/禁用智能体
export const toggleAgent = (id: string) => request.post(`/admin/api/v1/agents/${id}/toggle`)

// 测试智能体
export const testAgent = (id: string, testInput?: string) =>
  request.post(`/admin/api/v1/agents/${id}/test`, { test_input: testInput || '你好' })
