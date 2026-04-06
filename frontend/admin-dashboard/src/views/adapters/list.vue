<template>
  <div class="adapters-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>适配器管理</span>
          <el-button size="small" @click="loadData">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <!-- 表格 -->
      <el-table :data="tableData" v-loading="loading" stripe>
        <el-table-column prop="name" label="适配器名称" min-width="150" />
        <el-table-column prop="system_name" label="系统名称" min-width="150" />
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="getStatusType(row.status)" size="small">
              {{ row.status === 'healthy' ? '正常' : row.status === 'warning' ? '警告' : '异常' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="延迟" width="100">
          <template #default="{ row }">
            <span v-if="row.latency_ms">{{ row.latency_ms }}ms</span>
            <span v-else>-</span>
          </template>
        </el-table-column>
        <el-table-column label="最后同步" width="180">
          <template #default="{ row }">
            {{ formatDate(row.last_sync) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="180">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleHealthCheck(row)">
              健康检查
            </el-button>
            <el-button link type="primary" size="small" @click="handleSyncLogs(row)">
              同步日志
            </el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>

    <!-- 同步日志对话框 -->
    <el-dialog v-model="syncLogDialogVisible" title="数据同步日志" width="900px">
      <el-table :data="syncLogs" v-loading="syncLogLoading" max-height="400">
        <el-table-column prop="id" label="日志ID" width="100" />
        <el-table-column label="操作" min-width="150">
          <template #default="{ row }">{{ row.operation || '-' }}</template>
        </el-table-column>
        <el-table-column label="状态" width="100">
          <template #default="{ row }">
            <el-tag :type="row.status === 'success' ? 'success' : 'danger'" size="small">
              {{ row.status === 'success' ? '成功' : '失败' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="时间" width="180">
          <template #default="{ row }">{{ formatDate(row.timestamp) }}</template>
        </el-table-column>
      </el-table>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { ElMessage } from 'element-plus'
import { getAdaptersList, healthCheckAdapter, getSyncLogs } from '@/api/modules/adapters'

const loading = ref(false)
const tableData = ref<any[]>([])

const syncLogDialogVisible = ref(false)
const syncLogLoading = ref(false)
const syncLogs = ref<any[]>([])
const currentAdapter = ref<any>(null)

const getStatusType = (status: string) => {
  switch (status) {
    case 'healthy': return 'success'
    case 'warning': return 'warning'
    case 'error': return 'danger'
    default: return 'info'
  }
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

const loadData = async () => {
  loading.value = true
  try {
    const res: any = await getAdaptersList()
    tableData.value = res.adapters || []
  } catch (error) {
    ElMessage.error('加载失败')
    // 模拟数据
    tableData.value = [
      { id: 'attendance', name: '考勤系统适配器', system_name: '考勤系统', status: 'healthy', latency_ms: 45, last_sync: '2026-04-06T10:00:00Z' },
      { id: 'payroll', name: '薪酬系统适配器', system_name: '薪酬系统', status: 'warning', latency_ms: 230, last_sync: '2026-04-06T09:30:00Z' },
      { id: 'performance', name: '绩效系统适配器', system_name: '绩效系统', status: 'healthy', latency_ms: 89, last_sync: '2026-04-06T09:00:00Z' },
      { id: 'recruitment', name: '招聘系统适配器', system_name: '招聘系统', status: 'error', latency_ms: null, last_sync: '2026-04-05T18:00:00Z' },
    ]
  } finally {
    loading.value = false
  }
}

const handleHealthCheck = async (row: any) => {
  try {
    const res: any = await healthCheckAdapter(row.id)
    ElMessage.success(`健康检查完成: ${res.status || '正常'}`)
    loadData() // 刷新列表
  } catch (error) {
    ElMessage.error('健康检查失败')
  }
}

const handleSyncLogs = async (row: any) => {
  currentAdapter.value = row
  syncLogDialogVisible.value = true
  syncLogLoading.value = true
  
  try {
    const res: any = await getSyncLogs(row.id, { limit: 50 })
    syncLogs.value = res.logs || []
  } catch (error) {
    // 模拟数据
    syncLogs.value = [
      { id: 'sync_001', operation: '同步员工数据', status: 'success', timestamp: '2026-04-06T10:00:00Z' },
      { id: 'sync_002', operation: '同步考勤记录', status: 'success', timestamp: '2026-04-06T09:00:00Z' },
      { id: 'sync_003', operation: '同步请假申请', status: 'failed', timestamp: '2026-04-05T18:00:00Z' },
    ]
  } finally {
    syncLogLoading.value = false
  }
}

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.adapters-list {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }
}
</style>