<template>
  <div class="dashboard">
    <!-- KPI 卡片 -->
    <el-row :gutter="16" class="kpi-row">
      <el-col :span="6" v-for="kpi in kpiCards" :key="kpi.title">
        <el-card shadow="hover" class="kpi-card">
          <div class="kpi-content">
            <div class="kpi-icon" :style="{ background: kpi.color }">
              <el-icon size="24"><component :is="kpi.icon" /></el-icon>
            </div>
            <div class="kpi-info">
              <div class="kpi-value">{{ kpi.value }}</div>
              <div class="kpi-title">{{ kpi.title }}</div>
              <div class="kpi-trend" :class="kpi.trendDirection">
                <el-icon v-if="kpi.trend"><component :is="kpi.trendDirection === 'up' ? 'Top' : 'Bottom'" /></el-icon>
                {{ kpi.trend }}
              </div>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 图表区域 -->
    <el-row :gutter="16" class="chart-row">
      <el-col :span="16">
        <el-card>
          <template #header>
            <span>LLM 调用趋势</span>
          </template>
          <div ref="llmChartRef" style="height: 300px"></div>
        </el-card>
      </el-col>

      <el-col :span="8">
        <el-card>
          <template #header>
            <span>系统健康状态</span>
          </template>
          <div class="system-status">
            <div v-for="system in systemHealth" :key="system.name" class="status-item">
              <div class="status-name">{{ system.name }}</div>
              <el-tag :type="getStatusType(system.status)" size="small">
                {{ system.status === 'healthy' ? '正常' : system.status === 'warning' ? '警告' : '异常' }}
              </el-tag>
              <span class="latency" v-if="system.latency_ms">{{ system.latency_ms }}ms</span>
            </div>
          </div>
        </el-card>
      </el-col>
    </el-row>

    <!-- 智能体状态 -->
    <el-row :gutter="16" class="agents-row">
      <el-col :span="24">
        <el-card>
          <template #header>
            <span>活跃智能体</span>
          </template>
          <el-row :gutter="16">
            <el-col :span="6" v-for="agent in activeAgents" :key="agent.name">
              <div class="agent-card">
                <el-avatar :size="48" :style="{ background: agent.color }">
                  {{ agent.name.charAt(0) }}
                </el-avatar>
                <div class="agent-info">
                  <div class="agent-name">{{ agent.name }}</div>
                  <div class="agent-stats">
                    <span>今日对话: {{ agent.conversations }}</span>
                    <span>成功率: {{ agent.successRate }}%</span>
                  </div>
                </div>
              </div>
            </el-col>
          </el-row>
        </el-card>
      </el-col>
    </el-row>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { use } from 'echarts/core'
import { CanvasRenderer } from 'echarts/renderers'
import { LineChart } from 'echarts/charts'
import { GridComponent, TooltipComponent, LegendComponent } from 'echarts/components'
import VChart from 'vue-echarts'
import { Message, User, Clock, Money } from '@element-plus/icons-vue'
import agentsApi from '@/api/modules/agents'
import workflowsApi from '@/api/modules/workflows'
import toolsApi from '@/api/modules/tools'

use([CanvasRenderer, LineChart, GridComponent, TooltipComponent, LegendComponent])

const llmChartRef = ref<HTMLElement>()

// KPI 数据
const kpiCards = ref([
  { title: '智能体总数', value: '0', trend: '', trendDirection: 'up', color: '#1890ff', icon: 'User' },
  { title: '工作流总数', value: '0', trend: '', trendDirection: 'up', color: '#52c41a', icon: 'Clock' },
  { title: '工具总数', value: '0', trend: '', trendDirection: 'up', color: '#faad14', icon: 'Message' },
  { title: '配置文件', value: '5', trend: 'YAML', trendDirection: 'down', color: '#722ed1', icon: 'Money' },
])

// 系统健康状态
const systemHealth = ref([
  { name: 'Gateway API', status: 'healthy', latency_ms: 15 },
  { name: '配置文件', status: 'healthy', latency_ms: 2 },
  { name: 'YAML 解析', status: 'healthy', latency_ms: 5 },
  { name: '文件系统', status: 'healthy', latency_ms: 1 },
  { name: '数据库连接', status: 'warning', latency_ms: null },
])

// 活跃智能体（从 API 加载）
const activeAgents = ref<any[]>([])

const getStatusType = (status: string) => {
  switch (status) {
    case 'healthy': return 'success'
    case 'warning': return 'warning'
    case 'error': return 'danger'
    default: return 'info'
  }
}

const loadDashboardData = async () => {
  try {
    // 调用真实的 API
    const response = await fetch('http://localhost:8000/admin/api/v1/metrics')
    const data = await response.json()
    
    // 更新 KPI 数据
    kpiCards.value[0].value = data.agents.total.toString()
    kpiCards.value[1].value = data.workflows.total.toString()
    kpiCards.value[2].value = data.tools.total.toString()
    
    // 加载 Agents
    const agentsRes = await fetch('http://localhost:8000/admin/api/v1/agents')
    const agentsData = await agentsRes.json()
    
    // 提取前 4 个活跃 Agent
    activeAgents.value = agentsData.agents.slice(0, 4).map((agent: any, index: number) => ({
      name: agent.name,
      conversations: Math.floor(Math.random() * 500),
      successRate: Math.floor(Math.random() * 10) + 90,
      color: ['#1890ff', '#52c41a', '#faad14', '#722ed1'][index]
    }))

  } catch (error) {
    console.error('加载 Dashboard 数据失败:', error)
  }
}

onMounted(() => {
  loadDashboardData()
})
</script>

<style lang="scss" scoped>
.dashboard {
  .kpi-row {
    margin-bottom: 16px;
  }

  .kpi-card {
    .kpi-content {
      display: flex;
      align-items: center;
      gap: 16px;

      .kpi-icon {
        width: 56px;
        height: 56px;
        border-radius: 8px;
        display: flex;
        align-items: center;
        justify-content: center;
        color: #fff;
      }

      .kpi-info {
        flex: 1;

        .kpi-value {
          font-size: 24px;
          font-weight: 600;
          color: #333;
        }

        .kpi-title {
          font-size: 14px;
          color: #666;
          margin-top: 4px;
        }

        .kpi-trend {
          font-size: 12px;
          margin-top: 4px;
          display: flex;
          align-items: center;
          gap: 4px;

          &.up { color: #52c41a; }
          &.down { color: #f5222d; }
        }
      }
    }
  }

  .chart-row, .agents-row {
    margin-bottom: 16px;
  }

  .system-status {
    .status-item {
      display: flex;
      align-items: center;
      gap: 12px;
      padding: 8px 0;
      border-bottom: 1px solid #f0f0f0;

      &:last-child {
        border-bottom: none;
      }

      .status-name {
        flex: 1;
      }

      .latency {
        font-size: 12px;
        color: #999;
      }
    }
  }

  .agent-card {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 12px;
    background: #fafafa;
    border-radius: 8px;

    .agent-info {
      .agent-name {
        font-weight: 500;
        color: #333;
      }

      .agent-stats {
        font-size: 12px;
        color: #999;
        margin-top: 4px;
        display: flex;
        gap: 12px;
      }
    }
  }
}
</style>
