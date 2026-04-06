<template>
  <div class="conversations-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>对话历史</span>
          <el-button size="small" @click="loadData">
            <el-icon><Refresh /></el-icon>
            刷新
          </el-button>
        </div>
      </template>

      <!-- 筛选 -->
      <div class="filters">
        <el-input v-model="filters.user_id" placeholder="用户ID" clearable style="width: 150px" />
        <el-input v-model="filters.agent_id" placeholder="智能体ID" clearable style="width: 150px" />
        <el-date-picker
          v-model="filters.dateRange"
          type="daterange"
          range-separator="至"
          start-placeholder="开始日期"
          end-placeholder="结束日期"
          format="YYYY-MM-DD"
          value-format="YYYY-MM-DD"
        />
      </div>

      <!-- 表格 -->
      <el-table :data="tableData" v-loading="loading" stripe>
        <el-table-column prop="id" label="会话ID" width="120" show-overflow-tooltip />
        <el-table-column prop="title" label="标题" min-width="200" show-overflow-tooltip />
        <el-table-column prop="user_id" label="用户" width="100" />
        <el-table-column label="智能体" width="120">
          <template #default="{ row }">
            <el-tag size="small">{{ row.agent_id || '-' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column prop="message_count" label="消息数" width="80" />
        <el-table-column label="创建时间" width="180">
          <template #default="{ row }">
            {{ formatDate(row.created_at) }}
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleDetail(row)">详情</el-button>
            <el-button link type="danger" size="small" @click="handleDelete(row)">删除</el-button>
          </template>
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

    <!-- 详情对话框 -->
    <el-dialog v-model="detailDialogVisible" title="对话详情" width="800px">
      <div v-if="currentConversation" class="conversation-detail">
        <el-descriptions :column="2" border>
          <el-descriptions-item label="会话ID">{{ currentConversation.id }}</el-descriptions-item>
          <el-descriptions-item label="用户">{{ currentConversation.user_id }}</el-descriptions-item>
          <el-descriptions-item label="智能体">{{ currentConversation.agent_id }}</el-descriptions-item>
          <el-descriptions-item label="消息数">{{ currentConversation.message_count }}</el-descriptions-item>
          <el-descriptions-item label="创建时间" :span="2">{{ formatDate(currentConversation.created_at) }}</el-descriptions-item>
        </el-descriptions>
        <div class="messages-section" v-if="currentConversation.messages">
          <h4>对话内容</h4>
          <div class="message-list">
            <div v-for="(msg, index) in currentConversation.messages" :key="index" class="message-item">
              <div class="message-role">{{ msg.role }}</div>
              <div class="message-content">{{ msg.content }}</div>
            </div>
          </div>
        </div>
      </div>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getConversationsList, getConversationDetail, deleteConversation } from '@/api/modules/conversations'

const loading = ref(false)
const tableData = ref<any[]>([])
const filters = reactive({
  user_id: '',
  agent_id: '',
  dateRange: [] as string[],
})
const pagination = reactive({
  page: 1,
  size: 10,
  total: 0,
})

const detailDialogVisible = ref(false)
const currentConversation = ref<any>(null)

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
    
    if (filters.user_id) params.user_id = filters.user_id
    if (filters.agent_id) params.agent_id = filters.agent_id
    if (filters.dateRange && filters.dateRange.length === 2) {
      params.start_date = filters.dateRange[0]
      params.end_date = filters.dateRange[1]
    }

    const res: any = await getConversationsList(params)
    tableData.value = res.conversations || []
    pagination.total = res.total || 0
  } catch (error) {
    ElMessage.error('加载失败')
    // 模拟数据
    tableData.value = [
      { id: 'conv_001', title: '请假申请咨询', user_id: 'user_001', agent_id: 'leave_assistant', message_count: 12, created_at: '2026-04-06T10:00:00Z' },
      { id: 'conv_002', title: '员工信息查询', user_id: 'user_002', agent_id: 'recruitment', message_count: 8, created_at: '2026-04-06T09:30:00Z' },
    ]
  } finally {
    loading.value = false
  }
}

const handleDetail = async (row: any) => {
  try {
    const res: any = await getConversationDetail(row.id)
    currentConversation.value = res
  } catch (error) {
    // 如果失败，使用基础数据
    currentConversation.value = { ...row, messages: [] }
  }
  detailDialogVisible.value = true
}

const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定要删除对话「${row.title}」吗？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    try {
      await deleteConversation(row.id)
      ElMessage.success('删除成功')
      loadData()
    } catch (error) {
      ElMessage.error('删除失败')
    }
  }).catch(() => {})
}

watch([() => pagination.page, () => pagination.size], () => {
  loadData()
})

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.conversations-list {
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

  .conversation-detail {
    .messages-section {
      margin-top: 20px;

      h4 {
        margin-bottom: 12px;
      }

      .message-list {
        max-height: 400px;
        overflow-y: auto;

        .message-item {
          padding: 12px;
          border: 1px solid #ebeef5;
          border-radius: 4px;
   margin-bottom: 8px;

          .message-role {
            font-weight: 500;
            color: #409eff;
            margin-bottom: 4px;
          }

          .message-content {
            color: #606266;
            white-space: pre-wrap;
          }
        }
      }
    }
  }
}
</style>