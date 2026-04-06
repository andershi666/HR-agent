import { request } from '../index'

export const getAdaptersList = () => request.get('/admin/api/v1/adapters')

export const getAdapterDetail = (id: string) => request.get(`/admin/api/v1/adapters/${id}`)

export const healthCheckAdapter = (id: string) => request.post(`/admin/api/v1/adapters/${id}/health-check`)

export const getSyncLogs = (id: string, params?: { limit?: number }) =>
  request.get(`/admin/api/v1/adapters/${id}/sync-logs`, params)
