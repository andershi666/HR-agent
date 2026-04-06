import { request } from '../index'

export const getWorkflowsList = (params?: { enabled?: boolean }) =>
  request.get('/admin/api/v1/workflows', params)

export const getWorkflowDetail = (id: string) => request.get(`/admin/api/v1/workflows/${id}`)

export const getWorkflowExecutions = (id: string, params?: { limit?: number }) =>
  request.get(`/admin/api/v1/workflows/${id}/executions`, params)
