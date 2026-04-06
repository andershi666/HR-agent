import { request } from '../index'

export const getRolesList = () => request.get('/admin/api/v1/permissions/roles')

export const getRoleDetail = (id: string) => request.get(`/admin/api/v1/permissions/roles/${id}`)

export const getAIBoundary = () => request.get('/admin/api/v1/permissions/ai-boundary')

export const updateAIBoundary = (data: any) => request.put('/admin/api/v1/permissions/ai-boundary', data)
