<template>
  <div class="audit-logs">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>审计日志</span>
          <el-button size="small" @click="handleExport">
            <el-icon><Download /></el-icon>
            导出
          </el-button>
        </div>
      </template>

      <div class="filters">
        <el-date-picker
          v-model="filters.dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
        />
        <el-select v-model="filters.eventType" placeholder="事件类型" clearable style="width: 150px">
          <el-option label="全部" value="" />
          <el-option label="数据读取" value="DATA_READ" />
          <el-option label="AI操作" value="AI_DRAFT_APPROVAL" />
          <el-option label="登录" value="SYSTEM_LOGIN" />
          <el-option label="权限变更" value="PERMISSION_CHANGE" />
        </el-select>
        <el-input v-model="filters.user_id" placeholder="用户ID" clearable style="width: 120px" />
      </div>

      <el-table :data="tableData" v-loading="loading" stripe>
        <el-table-column prop="id" label="ID" width="100" show-overflow-tooltip />
        <el-table-column label="事件类型" width="150">
          <template #default="{ row }">
            <el-tag :type="getEventTypeTag(row.event_type)" size="small">
              {{ getEventTypeName(row.event_type) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="user_id" label="用户" width="120" />
        <el-table-column label="角色" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ getRoleName(row.user_role) }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="action" label="操作" min-width="200" show-overflow-tooltip />
        <el-table-column label="时间" width="180">
          <template #default="{ row }">{{ formatDate(row.timestamp) }}</template>
        </el-table-column>
        <el-table-column label="IP" width="130">
          <template #default="{ row }">{{ row.ip_address || '-' }}</template>
        </el-table-column>
      </el-table>

      <!-- 分页 -->
      <div class="pagination">
        <el-pagination
          v-model:current-page="pagination.page"
          v-model:page-size="pagination.size"
          :total="pagination.total"
          :page-sizes="[10, 20, 50, 100]"
          layout="total, sizes, prev, pager, next"
        />
      </div>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { getAuditLogs } from '@/api/modules/audit'

const loading = ref(false)
const tableData = ref<any[]>([])
const filters = reactive({
  dateRange: [] as string[],
  eventType: '',
  user_id: '',
})
const pagination = reactive({
  page: 1,
  size: 10,
  total: 0,
})

const getEventTypeName = (type: string) => {
  const map: Record<string, string> = {
    'DATA_READ': '数据读取',
    'AI_DRAFT_APPROVAL': 'AI操作',
    'SYSTEM_LOGIN': '登录',
    'PERMISSION_CHANGE': '权限变更',
  }
  return map[type] || type
}

const getEventTypeTag = (type: string) => {
  const map: Record<string, string> = {
    'DATA_READ': 'info',
    'AI_DRAFT_APPROVAL': 'warning',
    'SYSTEM_LOGIN': 'success',
    'PERMISSION_CHANGE': 'danger',
  }
  return map[type] || 'info'
}

const getRoleName = (role: string) => {
  const map: Record<string, string> = {
    'employee': '员工',
    'hr': 'HR',
    'manager': '管理者',
    'admin': '管理员',
  }
  return map[role] || role
}

const formatDate = (dateStr: string) => {
  if (!dateStr) return '-'
  return new Date(dateStr).toLocaleString('zh-CN')
}

const loadData = async () => {
  loading.value = true
  try {
    const params: any = {
      limit: pagination.size,
      offset: (pagination.page - 1) * pagination.size,
    }
    
    if (filters.eventType) params.event_type = filters.eventType
    if (filters.user_id) params.user_id = filters.user_id
    if (filters.dateRange && filters.dateRange.length === 2) {
      params.start_date = filters.dateRange[0]
      params.end_date = filters.dateRange[1]
    }

    const res: any = await getAuditLogs(params)
    tableData.value = res.logs || []
    pagination.total = res.total || 0
  } catch (error) {
    ElMessage.error('加载失败')
    // 模拟数据
    tableData.value = [
      { id: 'audit_001', event_type: 'DATA_READ', user_id: 'user_001', user_role: 'employee', action: '查看员工个人信息', ip_address: '192.168.1.100', timestamp: '2026-04-06T10:30:00Z' },
      { id: 'audit_002', event_type: 'AI_DRAFT_APPROVAL', user_id: 'user_002', user_role: 'employee', action: 'AI生成请假审批草稿', ip_address: '192.168.1.101', timestamp: '2026-04-06T10:25:00Z' },
      { id: 'audit_003', event_type: 'SYSTEM_LOGIN', user_id: 'user_003', user_role: 'hr', action: '用户登录', ip_address: '192.168.1.102', timestamp: '2026-04-06T09:00:00Z' },
    ]
    pagination.total = 3
  } finally {
    loading.value = false
  }
}

const handleExport = () => {
  ElMessage.info('导出功能开发中...')
}

watch([() => pagination.page, () => pagination.size], () => {
  loadData()
})

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.audit-logs {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .filters {
    margin-bottom: 16px;
    display: flex;
    gap: 12px;
    flex-wrap: wrap;
  }

  .pagination {
    margin-top: 16px;
    display: flex;
    justify-content: flex-end;
  }
}
</style>