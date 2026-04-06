<template>
  <div class="permissions-boundary">
    <el-card>
      <template #header>
        <span>AI 操作边界配置</span>
      </template>

      <el-tabs v-model="activeTab">
        <el-tab-pane label="禁止操作" name="forbidden">
          <el-table :data="forbiddenList" border stripe>
            <el-table-column prop="action" label="操作" width="200" />
            <el-table-column prop="description" label="描述" min-width="200" />
            <el-table-column label="适用角色" min-width="200">
              <template #default="{ row }">
                <el-tag v-for="role in row.roles" :key="role" size="small" style="margin-right: 4px">
                  {{ role === 'employee' ? '员工' : role === 'hr' ? 'HR' : '管理者' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="100">
              <template #default>
                <el-button link type="primary" size="small">编辑</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>

        <el-tab-pane label="需确认操作" name="confirmation">
          <el-table :data="confirmationList" border stripe>
            <el-table-column prop="action" label="操作" width="200" />
            <el-table-column prop="description" label="描述" min-width="200" />
            <el-table-column label="适用角色" min-width="200">
              <template #default="{ row }">
                <el-tag v-for="role in row.roles" :key="role" size="small" style="margin-right: 4px">
                  {{ role === 'employee' ? '员工' : role === 'hr' ? 'HR' : '管理者' }}
                </el-tag>
              </template>
            </el-table-column>
            <el-table-column label="确认提示模板" min-width="300">
              <template #default="{ row }">
                <span class="prompt-template">{{ row.prompt_template }}</span>
              </template>
            </el-table-column>
            <el-table-column label="操作" width="100">
              <template #default>
                <el-button link type="primary" size="small">编辑</el-button>
              </template>
            </el-table-column>
          </el-table>
        </el-tab-pane>
      </el-tabs>
    </el-card>
  </div>
</template>

<script setup lang="ts">
import { ref } from 'vue'

const activeTab = ref('forbidden')

const forbiddenList = ref([
  { action: 'delete_employee', description: '删除员工信息', roles: ['employee', 'hr'] },
  { action: 'adjust_salary', description: '直接调整薪资', roles: ['employee'] },
  { action: 'bulk_operations', description: '批量操作', roles: ['employee'] },
  { action: 'override_approval', description: '越权审批', roles: ['employee', 'hr'] },
])

const confirmationList = ref([
  { action: 'submit_approval', description: '提交审批', roles: ['employee', 'hr'], prompt_template: '确认提交{type}申请？' },
  { action: 'export_data', description: '导出数据', roles: ['employee', 'hr'], prompt_template: '确认导出{count}条数据？' },
  { action: 'send_notification', description: '发送通知', roles: ['hr'], prompt_template: '确认发送通知给{recipient}？' },
])
</script>

<style lang="scss" scoped>
.permissions-boundary {
  .prompt-template {
    font-family: monospace;
    font-size: 12px;
    background: #f5f7fa;
    padding: 4px 8px;
    border-radius: 4px;
  }
}
</style>
