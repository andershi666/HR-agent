import request from '../index'
import type { ApiResponse } from '../index'

// Dashboard 统计数据
export interface DashboardStats {
  agents_count: number
  workflows_count: number
  tools_count: number
  active_agents_count: number
  active_agents: Array<{
    id: string
    name: string
    role: string
    enabled: boolean
  }>
  system_health: Record<string, any>
  config_files: {
    agents_yaml: string
    tools_yaml: string
    workflows_yaml: string
  }
}

// 系统健康状态
export interface SystemHealth {
  gateway: {
    status: string
    latency_ms: number
    uptime: string
  }
  config_files: Array<{
    name: string
    status: string
    latency_ms: number | null
    size?: number
    message?: string
  }>
  yaml_parser: {
    status: string
    latency_ms: number | null
    last_parse?: string
    message?: string
  }
}

// 系统指标
export interface Metrics {
  agents: {
    total: number
    enabled: number
    disabled: number
    by_llm: Record<string, number>
  }
  workflows: {
    total: number
    enabled: number
    by_trigger_keywords: number
  }
  tools: {
    total: number
    by_category: Record<string, number>
    sensitive_count: number
  }
  timestamp: number
}

// Dashboard API
export default {
  /**
   * 获取 Dashboard 统计数据
   */
  getStats() {
    return request.get<ApiResponse<DashboardStats>>('/admin/api/v1/stats')
  },

  /**
   * 获取系统健康状态
   */
  getHealth() {
    return request.get<ApiResponse<SystemHealth>>('/admin/api/v1/health')
  },

  /**
   * 获取系统指标
   */
  getMetrics() {
    return request.get<ApiResponse<Metrics>>('/admin/api/v1/metrics')
  }
}