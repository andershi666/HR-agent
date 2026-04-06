import { request } from '../index'

// LLM 配置
export const getLLMConfig = () =>
  request.get('/admin/api/v1/settings/llm')

export const updateLLMConfig = (data: any) =>
  request.put('/admin/api/v1/settings/llm', data)

// 安全策略
export const getSecurityPolicy = () =>
  request.get('/admin/api/v1/settings/security')

export const updateSecurityPolicy = (data: any) =>
  request.put('/admin/api/v1/settings/security', data)

// 系统信息
export const getSystemInfo = () =>
  request.get('/admin/api/v1/settings/system-info')