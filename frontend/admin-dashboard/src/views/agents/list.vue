<template>
  <div class="agents-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>智能体列表</span>
          <el-button type="primary" @click="$router.push('/agents/create')">
            <el-icon><Plus /></el-icon>
            创建智能体
          </el-button>
        </div>
      </template>

      <!-- 筛选 -->
      <div class="filters">
        <el-select v-model="filters.enabled" placeholder="状态" clearable style="width: 120px">
          <el-option label="全部" :value="undefined" />
          <el-option label="启用" :value="true" />
          <el-option label="禁用" :value="false" />
        </el-select>
        <el-select v-model="filters.role" placeholder="角色" clearable style="width: 150px">
          <el-option label="全部" value="" />
          <el-option label="员工" value="employee" />
          <el-option label="HR" value="hr" />
          <el-option label="管理者" value="manager" />
        </el-select>
      </div>

      <!-- 表格 -->
      <el-table :data="tableData" v-loading="loading" stripe>
        <el-table-column prop="name" label="名称" min-width="120" />
        <el-table-column prop="role" label="角色" min-width="150" />
        <el-table-column prop="goal" label="目标" min-width="200" show-overflow-tooltip />
        <el-table-column label="工具" min-width="150">
          <template #default="{ row }">
            <el-tag v-for="tool in row.tools.slice(0, 3)" :key="tool" size="small" style="margin-right: 4px">
              {{ tool }}
            </el-tag>
            <el-tag v-if="row.tools.length > 3" size="small">+{{ row.tools.length - 3 }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.enabled ? 'success' : 'info'" size="small">
              {{ row.enabled ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="200" fixed="right">
          <template #default="{ row }">
            <el-button link type="primary" @click="handleEdit(row)">编辑</el-button>
            <el-button link type="primary" @click="handleToggle(row)">
              {{ row.enabled ? '禁用' : '启用' }}
            </el-button>
            <el-button link type="primary" @click="handleTest(row)">测试</el-button>
            <el-button link type="danger" @click="handleDelete(row)">删除</el-button>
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

    <!-- 测试对话框 -->
    <el-dialog v-model="testDialogVisible" title="测试智能体" width="600px">
      <div class="test-form">
        <el-input v-model="testInput" type="textarea" :rows="3" placeholder="输入测试内容..." />
        <div v-if="testResult" class="test-result">
          <div class="result-label">执行结果:</div>
          <div class="result-content">{{ testResult }}</div>
        </div>
      </div>
      <template #footer>
        <el-button @click="testDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="executeTest" :loading="testLoading">执行测试</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { ElMessage, ElMessageBox } from 'element-plus'
import { getAgentsList, toggleAgent, testAgent } from '@/api/modules/agents'

const router = useRouter()

const loading = ref(false)
const tableData = ref<any[]>([])
const filters = reactive({
  enabled: undefined as boolean | undefined,
  role: '',
})
const pagination = reactive({
  page: 1,
  size: 10,
  total: 0,
})

// 测试相关
const testDialogVisible = ref(false)
const testLoading = ref(false)
const testInput = ref('')
const testResult = ref('')
const currentTestId = ref('')

// 加载数据
const loadData = async () => {
  loading.value = true
  try {
    const res: any = await getAgentsList({
      enabled: filters.enabled,
      role: filters.role || undefined,
    })
    tableData.value = res.agents || []
    pagination.total = res.total || 0
  } catch (error) {
    ElMessage.error('加载失败')
  } finally {
    loading.value = false
  }
}

// 编辑
const handleEdit = (row: any) => {
  router.push(`/agents/edit/${row.id}`)
}

// 切换状态
const handleToggle = async (row: any) => {
  try {
    await toggleAgent(row.id)
    ElMessage.success(row.enabled ? '已禁用' : '已启用')
    loadData()
  } catch (error) {
    ElMessage.error('操作失败')
  }
}

// 测试
const handleTest = (row: any) => {
  currentTestId.value = row.id
  testInput.value = '你好，请介绍一下你自己'
  testResult.value = ''
  testDialogVisible.value = true
}

const executeTest = async () => {
  testLoading.value = true
  try {
    const res: any = await testAgent(currentTestId.value, testInput.value)
    testResult.value = res.test_output || res.result || '测试成功'
  } catch (error) {
    testResult.value = '测试失败: ' + (error as Error).message
  } finally {
    testLoading.value = false
  }
}

// 删除
const handleDelete = (row: any) => {
  ElMessageBox.confirm(`确定要删除智能体「${row.name}」吗？`, '提示', {
    confirmButtonText: '确定',
    cancelButtonText: '取消',
    type: 'warning',
  }).then(async () => {
    ElMessage.success('删除成功')
    loadData()
  }).catch(() => {})
}

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.agents-list {
  .card-header {
    display: flex;
    justify-content: space-between;
    align-items: center;
  }

  .filters {
    margin-bottom: 16px;
    display: flex;
    gap: 12px;
  }

  .pagination {
    margin-top: 16px;
    display: flex;
    justify-content: flex-end;
  }

  .test-form {
    .test-result {
      margin-top: 16px;
      padding: 12px;
      background: #f5f7fa;
      border-radius: 4px;

      .result-label {
        font-weight: 500;
        margin-bottom: 8px;
      }

      .result-content {
        white-space: pre-wrap;
      }
    }
  }
}
</style>
