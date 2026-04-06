<template>
  <div class="workflows-list">
    <el-card>
      <template #header>
        <span>工作流列表</span>
      </template>
      <el-table :data="tableData" stripe>
        <el-table-column prop="name" label="名称" width="150" />
        <el-table-column prop="description" label="描述" min-width="200" />
        <el-table-column label="触发词" min-width="200">
          <template #default="{ row }">
            <el-tag v-for="kw in row.trigger_keywords.slice(0, 3)" :key="kw" size="small" style="margin-right: 4px">{{ kw }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="智能体" min-width="150">
          <template #default="{ row }">
            <el-tag v-for="agent in row.agents.slice(0, 2)" :key="agent" size="small" style="margin-right: 4px">{{ agent }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="版本" width="100">{{ 'v1.0.0' }}</el-table-column>
        <el-table-column label="状态" width="80">
          <template #default="{ row }">
            <el-tag :type="row.enabled ? 'success' : 'info'" size="small">{{ row.enabled ? '启用' : '禁用' }}</el-tag>
          </template>
        </el-table-column>
        <el-table-column label="操作" width="150">
          <template #default>
            <el-button link type="primary" size="small">编辑</el-button>
            <el-button link type="primary" size="small">执行日志</el-button>
          </template>
        </el-table-column>
      </el-table>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { getWorkflowsList } from '@/api/modules/workflows'

const tableData = ref<any[]>([])

onMounted(async () => {
  try {
    const res: any = await getWorkflowsList()
    tableData.value = res.workflows || []
  } catch (error) {
    tableData.value = [
      { id: 'leave_approval', name: '请假审批流程', description: '员工请假申请全流程', trigger_keywords: ['请假', '请年假'], agents: ['leave_assistant'], enabled: true },
      { id: 'employee_onboarding', name: '员工入职流程', description: '新员工入职全流程', trigger_keywords: ['新员工', '入职'], agents: ['hr_assistant'], enabled: true },
    ]
  }
})
</script>
