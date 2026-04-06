<template>
  <div class="tools-list">
    <el-card>
      <template #header>
        <div class="card-header">
          <span>工具管理</span>
        </div>
      </template>

      <!-- 筛选 -->
      <div class="filters">
        <el-select v-model="filters.category" placeholder="类别" clearable style="width: 150px">
          <el-option label="全部" value="" />
          <el-option label="考勤" value="attendance" />
          <el-option label="员工" value="employee" />
          <el-option label="招聘" value="recruitment" />
          <el-option label="培训" value="training" />
          <el-option label="薪酬" value="salary" />
          <el-option label="绩效" value="performance" />
        </el-select>
        <el-select v-model="filters.enabled" placeholder="状态" clearable style="width: 120px">
          <el-option label="全部" :value="undefined" />
          <el-option label="启用" :value="true" />
          <el-option label="禁用" :value="false" />
        </el-select>
      </div>

      <!-- 表格 -->
      <el-table :data="tableData" v-loading="loading" stripe>
        <el-table-column prop="name" label="名称" min-width="150" />
        <el-table-column prop="description" label="描述" min-width="200" show-overflow-tooltip />
        <el-table-column label="类别" width="100">
          <template #default="{ row }">
            <el-tag size="small">{{ row.category || 'other' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="需确认" width="80">
          <template #default="{ row }">
            <el-tag :type="row.requires_confirmation ? 'warning' : 'success'" size="small">
              {{ row.requires_confirmation ? '是' : '否' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="审计级别" width="100">
          <template #default="{ row }">
            <el-tag :type="getAuditLevelType(getAuditLevel(row))" size="small">
              {{ getAuditLevel(row) }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.enabled ? 'success' : 'info'" size="small">
              {{ row.enabled ? '启用' : '禁用' }}
            </el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="100">
          <template #default="{ row }">
            <el-button link type="primary" size="small" @click="handleTest(row)">测试</el-button>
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
    <el-dialog v-model="testDialogVisible" title="测试工具" width="600px">
      <el-form label-width="100px">
        <el-form-item label="工具名称">
          <el-input :value="currentTool?.name" disabled />
        </el-form-item>
        <el-form-item label="测试参数">
          <el-input
            v-model="testParameters"
            type="textarea"
            :rows="5"
            placeholder='输入 JSON 格式的参数，如: {"employee_id": "emp_001"}'
          />
        </el-form-item>
        <el-form-item v-if="testResult" label="执行结果">
          <pre class="test-result">{{ testResult }}</pre>
        </el-form-item>
      </el-form>
      <template #footer>
        <el-button @click="testDialogVisible = false">关闭</el-button>
        <el-button type="primary" @click="executeTest" :loading="testLoading">执行测试</el-button>
      </template>
    </el-dialog>
  </div>
</template>

<script setup lang="ts">
import { ref, reactive, onMounted, watch } from 'vue'
import { ElMessage } from 'element-plus'
import { getToolsList, testTool } from '@/api/modules/tools'

const loading = ref(false)
const tableData = ref<any[]>([])
const filters = reactive({
  category: '',
  enabled: undefined as boolean | undefined,
})
const pagination = reactive({
  page: 1,
  size: 10,
  total: 0,
})

const testDialogVisible = ref(false)
const testLoading = ref(false)
const testParameters = ref('{\n  \n}')
const testResult = ref('')
const currentTool = ref<any>(null)

const getAuditLevelType = (level: string) => {
  switch (level) {
    case 'high': return 'danger'
    case 'basic': return 'success'
    case 'none': return 'info'
    default: return 'success'
  }
}

// 获取 audit level
const getAuditLevel = (row: any) => {
  return row.audit?.level || 'basic'
}

const loadData = async () => {
  loading.value = true
  try {
    const res = await getToolsList({
      category: filters.category || undefined,
      enabled: filters.enabled,
    }) as any
    
    console.log('Tools API response:', res)
    
    tableData.value = res.tools || []
    pagination.total = res.total || 0
  } catch (error) {
    console.error('加载工具列表失败:', error)
    ElMessage.error('加载失败')
    // 模拟数据
    tableData.value = [
      { id: 'query_employee_info', name: '查询员工信息', description: '查询员工的基本信息', category: 'employee', requires_confirmation: false, audit: { level: 'basic' }, enabled: true },
      { id: 'check_leave_balance', name: '检查假期余额', description: '检查员工的假期余额', category: 'attendance', requires_confirmation: false, audit: { level: 'basic' }, enabled: true },
      { id: 'submit_leave_request', name: '提交请假申请', description: '提交请假申请到审批系统', category: 'attendance', requires_confirmation: true, audit: { level: 'high' }, enabled: true },
    ]
    pagination.total = 3
  } finally {
    loading.value = false
  }
}

const handleTest = (row: any) => {
  currentTool.value = row
  testParameters.value = '{\n  \n}'
  testResult.value = ''
  testDialogVisible.value = true
}

const executeTest = async () => {
  testLoading.value = true
  try {
    let params = {}
    if (testParameters.value.trim()) {
      params = JSON.parse(testParameters.value)
    }
    const res: any = await testTool(currentTool.value.id, params)
    testResult.value = JSON.stringify(res, null, 2)
    ElMessage.success('测试成功')
  } catch (error: any) {
    testResult.value = '测试失败: ' + (error.message || '未知错误')
    ElMessage.error('测试失败')
  } finally {
    testLoading.value = false
  }
}

watch([() => pagination.page, () => pagination.size], () => {
  loadData()
})

onMounted(() => {
  loadData()
})
</script>

<style lang="scss" scoped>
.tools-list {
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

  .test-result {
    background: #f5f7fa;
    padding: 12px;
    border-radius: 4px;
    overflow-x: auto;
    font-size: 12px;
  }
}
</style>